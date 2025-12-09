"""
Sonus AI - Bot Core
Single-call async bot with Groq LLM, Deepgram STT, and Edge TTS
Target: <500ms round-trip latency
"""

import asyncio
import audioop
import logging
import numpy as np
from scipy.signal import resample_poly
from math import gcd
import json
import time
import wave
import io
from typing import Optional, Callable, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path

# LLM
from groq import AsyncGroq

# STT
from deepgram import (
    DeepgramClient,
    DeepgramClientOptions,
    LiveTranscriptionEvents,
    LiveOptions,
)

# TTS - Edge TTS
import edge_tts

log = logging.getLogger(__name__)


class BotState(Enum):
    """Bot conversation states"""

    IDLE = "idle"
    DIALING = "dialing"
    CONNECTED = "connected"
    SPEAKING = "speaking"
    LISTENING = "listening"
    ENDED = "ended"


@dataclass
class ConversationTurn:
    """Single conversation turn record"""

    timestamp: datetime
    speaker: str  # 'human' or 'bot'
    text: str
    duration_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CallMetrics:
    """Performance metrics for the call"""

    call_started: Optional[datetime] = None
    call_ended: Optional[datetime] = None
    total_turns: int = 0
    avg_stt_latency_ms: float = 0.0
    avg_llm_latency_ms: float = 0.0
    avg_tts_latency_ms: float = 0.0
    avg_roundtrip_ms: float = 0.0
    interruptions: int = 0

    def update_avg(self, current_avg: float, new_value: float, count: int) -> float:
        """Update running average"""
        if count <= 0:
            return new_value
        return (current_avg * (count - 1) + new_value) / count


class Bot:
    """
    Production-grade AI phone bot handling single conversation

    Features:
    - Groq LLM (llama-3.3-70b-versatile) for natural conversation
    - Deepgram Nova-2 streaming STT
    - Edge TTS for high-quality speech synthesis
    - State machine with interrupt handling
    - Auto-disposition via LLM at call end
    - <500ms total round-trip latency target
    """

    def __init__(
        self,
        bot_id: str,
        groq_api_key: str,
        deepgram_api_key: str,
        system_prompt: str = None,
        on_state_change: Optional[Callable[[BotState], None]] = None,
        on_audio_output: Optional[Callable[[bytes], None]] = None,
        temperature: float = 0.7,
    ):
        """
        Initialize bot instance

        Args:
            bot_id: Unique identifier for this bot
            groq_api_key: Groq API key
            deepgram_api_key: Deepgram API key
            system_prompt: Custom system prompt for LLM
            on_state_change: Callback when bot state changes
            on_audio_output: Callback to send audio to SIP (bytes, 8kHz PCM)
            temperature: LLM temperature for response generation
        """
        self.bot_id = bot_id
        self.state = BotState.IDLE
        self.temperature = temperature
        self.agent_settings = {}  # Store agent settings for later use

        # Callbacks
        self.on_state_change = on_state_change
        self.on_audio_output = on_audio_output

        # API clients
        self.groq = AsyncGroq(api_key=groq_api_key)
        self.deepgram = DeepgramClient(
            deepgram_api_key,
            config=DeepgramClientOptions(options={"keepalive": "true"}),
        )

        # TTS setup - Edge TTS
        self.edge_voice = "en-US-AvaNeural"  # Default Edge voice
        self.edge_rate = "+0%"
        self.edge_pitch = "+0Hz"

        # Conversation state
        self.system_prompt = system_prompt or self._default_system_prompt()
        self.conversation_history: List[ConversationTurn] = []
        self.current_context: List[Dict[str, str]] = []

        # Audio streaming
        self.deepgram_connection = None
        self.audio_buffer = asyncio.Queue()
        self.is_speaking = False
        self.speech_interrupted = False
        self.speaking_start_time: float = (
            0.0  # When bot started speaking (for interrupt grace period)
        )
        self.interrupt_grace_period: float = 0.3  # Seconds to ignore interrupts after bot starts speaking (echo protection)

        # Deepgram reconnection state
        self._deepgram_is_connected = False
        self._deepgram_is_reconnecting = False
        self._deepgram_reconnect_attempts = 0
        self._deepgram_should_stay_connected = False
        self._deepgram_reconnect_lock = asyncio.Lock()

        # Call type - "human" or "voicemail" - controls if SMS can be sent
        # Set by media_stream.py based on AMD detection result
        self.call_type: str = (
            "human"  # Default to human, voicemails never reach bot anyway
        )

        # Caller phone number for SMS - set by media_stream.py
        self.caller_phone_number: Optional[str] = None

        # Metrics
        self.metrics = CallMetrics()

        # Tasks
        self.stt_task: Optional[asyncio.Task] = None
        self.processing_task: Optional[asyncio.Task] = None

        # Event loop reference for thread-safe callbacks
        self._loop: Optional[asyncio.AbstractEventLoop] = None

        # Configuration
        self.sample_rate = (
            8000  # Output sample rate for SignalWire (SIP/telephony standard)
        )
        self.input_sample_rate = (
            16000  # Input sample rate from resampled 8kHz→16kHz for better STT quality
        )
        self.vad_silence_ms = (
            600  # Voice activity detection silence threshold (faster endpointing)
        )
        self.interrupt_threshold_ms = 300  # Interrupt detection threshold

        log.info(f"Bot {bot_id} initialized")

    def _default_system_prompt(self) -> str:
        """Default system prompt for sales/support bot"""
        return """You are a professional AI assistant conducting a phone conversation.
You should be friendly, concise, and natural in your responses. Keep your responses
brief (1-3 sentences) as this is a phone call. Listen carefully and ask clarifying
questions when needed. Your goal is to help the caller efficiently."""

    def _set_state(self, new_state: BotState):
        """Update bot state and trigger callback"""
        old_state = self.state
        self.state = new_state
        log.info(f"Bot {self.bot_id}: {old_state.value} -> {new_state.value}")

        if self.on_state_change:
            try:
                self.on_state_change(new_state)
            except Exception as e:
                log.error(f"State change callback error: {e}")

    async def start_call(self, phone_number: str, metadata: Dict[str, Any] = None):
        """
        Start outbound call (hook for SIPManager integration)

        Args:
            phone_number: Number to dial
            metadata: Additional call metadata (campaign, lead info, etc.)
        """
        self._set_state(BotState.DIALING)
        self.metrics.call_started = datetime.now()

        if metadata:
            self.conversation_history.append(
                ConversationTurn(
                    timestamp=datetime.now(),
                    speaker="system",
                    text="Call metadata",
                    metadata=metadata,
                )
            )

        log.info(f"Bot {self.bot_id} dialing {phone_number}")
        # SIPManager.originate() would be called here by external orchestrator

    async def on_call_connected(self):
        """
        Called when call is answered (hook from SIPManager)
        Start STT streaming and greet the caller
        """
        self._set_state(BotState.CONNECTED)

        # Start STT streaming
        await self._start_stt_stream()

        # Initial greeting
        greeting = await self._generate_greeting()
        await self.speak(greeting)

    async def _start_stt_stream(self):
        """Initialize Deepgram streaming STT using async websocket API with reconnection support."""
        self._deepgram_should_stay_connected = True
        await self._do_connect_deepgram()

    async def _do_connect_deepgram(self) -> bool:
        """Internal method to connect to Deepgram with error handling."""
        try:
            # Store event loop reference for thread-safe callbacks
            self._loop = asyncio.get_running_loop()

            # Simplified options that match working standalone test
            options = LiveOptions(
                model="nova-2",
                language="en-US",
                encoding="linear16",
                sample_rate=self.input_sample_rate,  # 16kHz
                channels=1,
                interim_results=True,
                endpointing=self.vad_silence_ms,  # 600ms
                punctuate=True,
            )

            log.info(f"Bot {self.bot_id} starting Deepgram with options: {options}")

            # Use asyncwebsocket for async context (SDK v3.4.0+)
            self.deepgram_connection = self.deepgram.listen.asyncwebsocket.v("1")

            # Set up event handlers
            self.deepgram_connection.on(
                LiveTranscriptionEvents.Transcript, self._on_deepgram_transcript_async
            )
            self.deepgram_connection.on(
                LiveTranscriptionEvents.SpeechStarted, self._on_speech_started_async
            )
            self.deepgram_connection.on(
                LiveTranscriptionEvents.Error, self._on_deepgram_error_with_reconnect
            )
            self.deepgram_connection.on(
                LiveTranscriptionEvents.Close, self._on_deepgram_close_with_reconnect
            )

            # Start connection (async method)
            if not await self.deepgram_connection.start(options):
                raise Exception("Failed to start Deepgram connection")

            self._deepgram_is_connected = True
            self._deepgram_reconnect_attempts = 0  # Reset on successful connect

            # Start audio streaming task (only if not already running)
            if self.stt_task is None or self.stt_task.done():
                self.stt_task = asyncio.create_task(self._stream_audio_to_stt())

            log.info(f"Bot {self.bot_id} STT streaming started")
            return True

        except Exception as e:
            log.error(f"Failed to start STT: {e}")
            self._deepgram_is_connected = False
            raise

    async def _stream_audio_to_stt(self):
        """Stream audio from buffer to Deepgram with reconnection handling.

        Wraps WebSocket send() calls in try/except to catch disconnects
        and trigger automatic reconnection.
        """
        try:
            while self.state not in [BotState.ENDED, BotState.IDLE]:
                try:
                    audio_chunk = await asyncio.wait_for(
                        self.audio_buffer.get(), timeout=0.1
                    )

                    # Skip sending if we're reconnecting
                    if (
                        self._deepgram_is_reconnecting
                        or not self._deepgram_is_connected
                    ):
                        # Trigger reconnect if not already in progress
                        if (
                            not self._deepgram_is_reconnecting
                            and self._deepgram_should_stay_connected
                        ):
                            asyncio.create_task(self._handle_deepgram_disconnect())
                        continue

                    if self.deepgram_connection:
                        try:
                            await self.deepgram_connection.send(audio_chunk)
                        except Exception as send_error:
                            # WebSocket send failed - likely disconnected
                            log.warning(
                                f"Bot {self.bot_id}: Deepgram send failed: {send_error}"
                            )
                            self._deepgram_is_connected = False
                            if (
                                not self._deepgram_is_reconnecting
                                and self._deepgram_should_stay_connected
                            ):
                                asyncio.create_task(self._handle_deepgram_disconnect())

                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    log.error(f"Audio streaming error: {e}")
                    # Don't break immediately - try to reconnect
                    if self._deepgram_should_stay_connected:
                        self._deepgram_is_connected = False
                        if not self._deepgram_is_reconnecting:
                            asyncio.create_task(self._handle_deepgram_disconnect())
                    else:
                        break
        except Exception as e:
            log.error(f"STT streaming task failed: {e}")

    async def _on_speech_started_async(self, *args, **kwargs):
        """Async handler for speech start event (interrupt detection)"""
        if self.is_speaking:
            # Check if we're still in the grace period (echo protection)
            time_since_speaking_started = time.time() - self.speaking_start_time
            if time_since_speaking_started < self.interrupt_grace_period:
                log.debug(
                    f"Bot {self.bot_id} ignoring potential echo (grace period: {time_since_speaking_started:.2f}s < {self.interrupt_grace_period}s)"
                )
                return

            # Human started speaking while bot is talking - interrupt!
            self.speech_interrupted = True
            self.metrics.interruptions += 1
            log.info(f"Bot {self.bot_id} interrupted by human speech")
            await self._handle_interrupt()

    async def _on_deepgram_transcript_async(self, *args, **kwargs):
        """Async handler for Deepgram transcript events"""
        try:
            result = kwargs.get("result")
            if not result:
                return

            # Check for final transcript
            is_final = result.is_final
            transcript = result.channel.alternatives[0].transcript

            if not transcript.strip():
                return

            if is_final:
                confidence = result.channel.alternatives[0].confidence

                log.info(f"STT (final, conf={confidence:.2f}): {transcript}")

                # Record turn
                turn = ConversationTurn(
                    timestamp=datetime.now(),
                    speaker="human",
                    text=transcript,
                    metadata={"confidence": confidence},
                )
                self.conversation_history.append(turn)

                # Update metrics
                self.metrics.total_turns += 1

                # Process the transcript directly (we're already in async context)
                await self._process_human_input(transcript)
            else:
                # Interim result - could be used for faster interrupt detection
                log.debug(f"STT (interim): {transcript}")

        except Exception as e:
            log.error(f"Transcript handler error: {e}")

    def _on_speech_started(self, *args, **kwargs):
        """Handle speech start event (interrupt detection) - sync version for backwards compat"""
        if self.is_speaking:
            # Check if we're still in the grace period (echo protection)
            time_since_speaking_started = time.time() - self.speaking_start_time
            if time_since_speaking_started < self.interrupt_grace_period:
                log.debug(
                    f"Bot {self.bot_id} ignoring potential echo (grace period: {time_since_speaking_started:.2f}s < {self.interrupt_grace_period}s)"
                )
                return

            # Human started speaking while bot is talking - interrupt!
            self.speech_interrupted = True
            self.metrics.interruptions += 1
            log.info(f"Bot {self.bot_id} interrupted by human speech")
            # Use thread-safe async call (Deepgram callbacks run in different thread)
            if self._loop:
                asyncio.run_coroutine_threadsafe(self._handle_interrupt(), self._loop)

    async def _handle_interrupt(self):
        """Handle speech interruption"""
        # Stop current TTS immediately
        self.is_speaking = False
        # Transition to listening
        self._set_state(BotState.LISTENING)

    def _on_deepgram_transcript(self, *args, **kwargs):
        """Handle Deepgram transcript events"""
        try:
            result = kwargs.get("result")
            if not result:
                return

            # Check for final transcript
            is_final = result.is_final
            transcript = result.channel.alternatives[0].transcript

            if not transcript.strip():
                return

            if is_final:
                stt_start = time.time()
                confidence = result.channel.alternatives[0].confidence

                log.info(f"STT (final, conf={confidence:.2f}): {transcript}")

                # Record turn
                turn = ConversationTurn(
                    timestamp=datetime.now(),
                    speaker="human",
                    text=transcript,
                    metadata={"confidence": confidence},
                )
                self.conversation_history.append(turn)

                # Update metrics
                self.metrics.total_turns += 1

                # Process the transcript asynchronously (thread-safe)
                # Deepgram callbacks run in a different thread, so use run_coroutine_threadsafe
                if self._loop:
                    asyncio.run_coroutine_threadsafe(
                        self._process_human_input(transcript), self._loop
                    )
            else:
                # Interim result - could be used for faster interrupt detection
                log.debug(f"STT (interim): {transcript}")

        except Exception as e:
            log.error(f"Transcript handler error: {e}")

    def _on_deepgram_error(self, *args, **kwargs):
        """Handle Deepgram errors (legacy, no reconnect)"""
        error = kwargs.get("error")
        log.error(f"Deepgram error: {error}")

    async def _on_deepgram_error_with_reconnect(self, *args, **kwargs):
        """Handle Deepgram WebSocket errors with automatic reconnection."""
        error = args[1] if len(args) > 1 else kwargs.get("error", "Unknown error")
        log.error(f"Deepgram WebSocket error: {error}")
        self._deepgram_is_connected = False

        # Trigger reconnection if we should stay connected
        if self._deepgram_should_stay_connected and not self._deepgram_is_reconnecting:
            log.info(
                f"Bot {self.bot_id}: Initiating Deepgram reconnection due to WebSocket error"
            )
            asyncio.create_task(self._handle_deepgram_disconnect())

    async def _on_deepgram_close_with_reconnect(self, *args, **kwargs):
        """Handle Deepgram WebSocket close with automatic reconnection."""
        close_info = args[1] if len(args) > 1 else kwargs.get("close", {})
        log.warning(f"Deepgram WebSocket closed: {close_info}")
        self._deepgram_is_connected = False

        # Trigger reconnection if we should stay connected
        if self._deepgram_should_stay_connected and not self._deepgram_is_reconnecting:
            log.info(
                f"Bot {self.bot_id}: Initiating Deepgram reconnection due to WebSocket close"
            )
            asyncio.create_task(self._handle_deepgram_disconnect())

    async def _handle_deepgram_disconnect(self) -> bool:
        """Handle Deepgram WebSocket disconnect with reconnection.

        Implements exponential backoff: 1s, 2s, 4s (max 3 attempts).

        Returns:
            True if reconnection succeeded, False otherwise.
        """
        MAX_RETRIES = 3

        async with self._deepgram_reconnect_lock:
            if self._deepgram_is_reconnecting or self._deepgram_is_connected:
                return self._deepgram_is_connected

            self._deepgram_is_reconnecting = True

        try:
            for attempt in range(MAX_RETRIES):
                if not self._deepgram_should_stay_connected:
                    break

                self._deepgram_reconnect_attempts += 1
                backoff = 2**attempt  # 1s, 2s, 4s

                log.warning(
                    f"Deepgram disconnected, reconnecting in {backoff}s "
                    f"(attempt {attempt + 1}/{MAX_RETRIES})"
                )

                await asyncio.sleep(backoff)

                if not self._deepgram_should_stay_connected:
                    break

                # Clean up old connection before reconnecting
                await self._cleanup_old_deepgram_connection()

                try:
                    await self._do_connect_deepgram()
                    log.info(f"Bot {self.bot_id}: Deepgram reconnected successfully")
                    return True
                except Exception as e:
                    log.error(f"Deepgram reconnect failed: {e}")

            log.error(f"Bot {self.bot_id}: Deepgram reconnect failed after max retries")
            return False

        finally:
            self._deepgram_is_reconnecting = False

    async def _cleanup_old_deepgram_connection(self):
        """Clean up old Deepgram WebSocket connection before reconnecting."""
        if self.deepgram_connection:
            try:
                log.debug(f"Bot {self.bot_id}: Cleaning up old Deepgram connection")
                await self.deepgram_connection.finish()
            except Exception as e:
                log.debug(f"Error cleaning up old Deepgram connection: {e}")
            finally:
                self.deepgram_connection = None

    async def _generate_greeting(self) -> str:
        """Generate initial greeting using LLM"""
        try:
            messages = [
                {"role": "system", "content": self.system_prompt},
                {
                    "role": "user",
                    "content": "Generate a brief, friendly greeting to start the call. Keep it under 2 sentences.",
                },
            ]

            response = await self.groq.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                temperature=self.temperature,
                max_tokens=100,
            )

            greeting = response.choices[0].message.content.strip()
            return greeting

        except Exception as e:
            log.error(f"Greeting generation failed: {e}")
            return "Hello! How can I help you today?"

    async def _process_human_input(self, transcript: str):
        """
        Process human speech and generate response
        Target: <300ms LLM response time
        """
        if self.state == BotState.ENDED:
            return

        self._set_state(BotState.LISTENING)

        try:
            llm_start = time.time()

            # Build conversation context
            messages = [{"role": "system", "content": self.system_prompt}]

            # Add recent conversation history (last 10 turns for context)
            recent_history = self.conversation_history[-10:]
            for turn in recent_history:
                if turn.speaker == "human":
                    messages.append({"role": "user", "content": turn.text})
                elif turn.speaker == "bot":
                    messages.append({"role": "assistant", "content": turn.text})

            # Generate response
            response = await self.groq.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                temperature=self.temperature,
                max_tokens=150,
                top_p=0.9,
            )

            llm_latency = (time.time() - llm_start) * 1000

            response_text = response.choices[0].message.content.strip()

            # Check for function call triggers from LLM
            # Format: <function_call name="send_application_link">...</function_call>
            import re

            function_call_pattern = r'<function_call\s+name="send_application_link"[^>]*>.*?</function_call>'
            if re.search(function_call_pattern, response_text, re.DOTALL):
                # Remove the function call XML from spoken text
                response_text = re.sub(
                    function_call_pattern, "", response_text, flags=re.DOTALL
                ).strip()
                # Send the SMS in background (don't wait)
                asyncio.create_task(self._auto_send_application_link())
                log.info(
                    f"Bot {self.bot_id}: LLM triggered application link send via function_call"
                )
            # Also check legacy [SEND_APPLICATION_LINK] format for backwards compatibility
            elif "[SEND_APPLICATION_LINK]" in response_text:
                response_text = response_text.replace(
                    "[SEND_APPLICATION_LINK]", ""
                ).strip()
                asyncio.create_task(self._auto_send_application_link())
                log.info(f"Bot {self.bot_id}: LLM triggered application link send")

            # Update metrics
            count = sum(1 for t in self.conversation_history if t.speaker == "bot") + 1
            self.metrics.avg_llm_latency_ms = self.metrics.update_avg(
                self.metrics.avg_llm_latency_ms, llm_latency, count
            )

            log.info(f"LLM response ({llm_latency:.0f}ms): {response_text}")

            # Record bot turn
            self.conversation_history.append(
                ConversationTurn(
                    timestamp=datetime.now(),
                    speaker="bot",
                    text=response_text,
                    metadata={"llm_latency_ms": llm_latency},
                )
            )

            # Speak the response
            await self.speak(response_text)

        except Exception as e:
            log.error(f"Processing error: {e}")
            await self.speak("I'm sorry, I didn't quite catch that. Could you repeat?")

    def _split_into_sentences(self, text: str) -> list:
        """Split text into sentences for streaming TTS."""
        import re

        # Split on sentence endings but keep the punctuation
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        # Filter out empty strings
        return [s.strip() for s in sentences if s.strip()]

    async def speak(self, text: str):
        """
        Synthesize speech and send to audio output - SENTENCE BY SENTENCE for fast response.
        Target: <800ms to first audio

        Args:
            text: Text to synthesize
        """
        if self.state == BotState.ENDED:
            return

        self._set_state(BotState.SPEAKING)
        self.is_speaking = True
        self.speech_interrupted = False
        self.speaking_start_time = time.time()

        try:
            # Split into sentences for streaming
            sentences = self._split_into_sentences(text)

            for i, sentence in enumerate(sentences):
                # Check if interrupted or ended
                if self.speech_interrupted or self.state == BotState.ENDED:
                    log.info("Speech interrupted, stopping TTS")
                    break

                tts_start = time.time()
                audio_data = await self._synthesize_speech(sentence)
                tts_latency = (time.time() - tts_start) * 1000

                log.info(
                    f"TTS sentence {i + 1}/{len(sentences)} ({tts_latency:.0f}ms): {sentence[:40]}..."
                )

                # Stream audio to output immediately
                if self.on_audio_output and audio_data:
                    await self._stream_audio_output(audio_data)

                # Tiny pause between sentences (natural pacing)
                if i < len(sentences) - 1 and not self.speech_interrupted:
                    await asyncio.sleep(0.15)  # 150ms pause

            # Update metrics with average
            if sentences:
                count = sum(1 for t in self.conversation_history if t.speaker == "bot")
                self.metrics.avg_tts_latency_ms = self.metrics.update_avg(
                    self.metrics.avg_tts_latency_ms, tts_latency, count
                )

        except Exception as e:
            log.error(f"TTS error: {e}")
        finally:
            self.is_speaking = False
            if self.state != BotState.ENDED:
                self._set_state(BotState.LISTENING)

    async def _synthesize_speech(self, text: str) -> Optional[bytes]:
        """
        Synthesize speech using Edge TTS
        Target: 200-400ms

        Returns:
            Raw PCM audio bytes (8kHz, 16-bit, mono)
        """
        return await self._edge_synthesize(text)

    async def _edge_synthesize(self, text: str) -> Optional[bytes]:
        """
        Synthesize speech using Edge TTS
        Returns PCM audio bytes (8kHz, 16-bit, mono) for phone
        """
        try:
            # Create Edge TTS communicate instance
            communicate = edge_tts.Communicate(
                text, self.edge_voice, rate=self.edge_rate, pitch=self.edge_pitch
            )

            # Collect audio chunks (Edge TTS outputs MP3)
            audio_chunks = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_chunks.append(chunk["data"])

            if not audio_chunks:
                log.warning("Edge TTS produced no audio")
                return None

            mp3_data = b"".join(audio_chunks)

            # Convert MP3 to PCM 8kHz for phone
            pcm_8000 = await self._convert_mp3_to_pcm(mp3_data)
            return pcm_8000

        except Exception as e:
            log.error(f"Edge TTS synthesis error: {e}")
            return None

    async def _convert_mp3_to_pcm(self, mp3_data: bytes) -> bytes:
        """Convert MP3 audio to PCM 8kHz 16-bit mono for phone calls"""
        try:
            from pydub import AudioSegment
            import io

            # Load MP3 from bytes
            audio = AudioSegment.from_mp3(io.BytesIO(mp3_data))

            # Convert to phone format: 8kHz, mono, 16-bit
            audio = audio.set_frame_rate(8000).set_channels(1).set_sample_width(2)

            # Export as raw PCM
            pcm_data = audio.raw_data
            return pcm_data

        except Exception as e:
            log.error(f"MP3 to PCM conversion error: {e}")
            return None

    def _normalize_volume(self, pcm_data: bytes, target_db: float = -3.0) -> bytes:
        """
        Normalize audio volume to consistent level using audioop.

        Uses RMS-based normalization for perceived loudness consistency.
        Target -3dB provides headroom for mulaw encoding.

        Args:
            pcm_data: Raw PCM audio bytes (16-bit signed)
            target_db: Target volume in dB relative to max (default: -3.0)

        Returns:
            Volume-normalized PCM bytes
        """
        import math

        if not pcm_data or len(pcm_data) < 4:
            return pcm_data

        try:
            # Get RMS (root mean square) level - better than peak for perceived loudness
            rms = audioop.rms(pcm_data, 2)

            if rms == 0:
                return pcm_data  # Silent audio, nothing to normalize

            # Convert target dB to linear multiplier (relative to max int16)
            # -3dB = 0.707, -6dB = 0.5, etc.
            max_amplitude = 32767
            target_rms = max_amplitude * (10 ** (target_db / 20))

            # Calculate gain factor needed
            gain = target_rms / rms

            # Limit gain to prevent excessive amplification of quiet audio
            # and to prevent clipping of loud audio
            gain = max(0.5, min(gain, 3.0))  # Keep gain between 0.5x and 3x

            # Apply gain using audioop (efficient C implementation)
            normalized = audioop.mul(pcm_data, 2, gain)

            # Clip any samples that exceeded int16 range after gain
            # (audioop.mul can produce values outside valid range)
            audio_array = np.frombuffer(normalized, dtype=np.int16)
            clipped = np.clip(audio_array, -32767, 32767).astype(np.int16)

            return clipped.tobytes()

        except Exception as e:
            log.warning(f"Volume normalization failed: {e}, returning original audio")
            return pcm_data

    async def _stream_audio_output(self, audio_data: bytes):
        """
        Stream audio to output in 20ms mulaw chunks with proper timing.

        Converts PCM 8kHz to mulaw and sends 160-byte chunks (20ms each)
        with real-time pacing to prevent buffer issues.

        Args:
            audio_data: Raw PCM audio bytes (8kHz, 16-bit, mono)
        """
        if not audio_data:
            return

        # Convert entire PCM to mulaw first
        mulaw_data = audioop.lin2ulaw(audio_data, 2)

        # Send in 20ms chunks (160 bytes mulaw = 20ms at 8kHz)
        chunk_size = 160
        total_chunks = 0

        for i in range(0, len(mulaw_data), chunk_size):
            if self.speech_interrupted or self.state == BotState.ENDED:
                log.info("Audio streaming interrupted")
                break

            chunk = mulaw_data[i : i + chunk_size]

            if self.on_audio_output:
                try:
                    self.on_audio_output(chunk)
                    total_chunks += 1
                except Exception as e:
                    log.error(f"Audio output callback error: {e}")

            # Real-time 20ms pacing (slightly under to account for processing)
            await asyncio.sleep(0.019)

        # Final 100ms silence padding in mulaw (0xFF = mulaw silence)
        if self.on_audio_output and not self.speech_interrupted:
            silence_chunk = b"\xff" * 800  # 100ms of mulaw silence
            self.on_audio_output(silence_chunk)

        log.debug(f"Streamed {total_chunks} mulaw chunks ({len(mulaw_data)} bytes)")

    async def feed_audio(self, audio_chunk: bytes):
        """
        Feed incoming audio to STT pipeline

        Args:
            audio_chunk: Raw PCM audio from SIP (8kHz, 16-bit, mono)
        """
        if self.state in [BotState.CONNECTED, BotState.LISTENING, BotState.SPEAKING]:
            await self.audio_buffer.put(audio_chunk)

    async def end_call(self, reason: str = "normal"):
        """
        End the call and perform cleanup

        Args:
            reason: Reason for ending call
        """
        if self.state == BotState.ENDED:
            return

        self._set_state(BotState.ENDED)
        self.metrics.call_ended = datetime.now()

        log.info(f"Bot {self.bot_id} ending call: {reason}")

        # Stop audio streaming
        self.is_speaking = False

        # Prevent Deepgram auto-reconnection during cleanup
        self._deepgram_should_stay_connected = False
        self._deepgram_is_connected = False

        # Clean up STT
        if self.stt_task and not self.stt_task.done():
            self.stt_task.cancel()

        if self.deepgram_connection:
            try:
                await self.deepgram_connection.finish()
            except Exception as e:
                log.error(f"Deepgram cleanup error: {e}")
            finally:
                self.deepgram_connection = None

        # Generate disposition
        disposition = await self._auto_disposition()

        # Log final metrics
        self._log_metrics()

        return {
            "bot_id": self.bot_id,
            "disposition": disposition,
            "metrics": self._get_metrics_dict(),
            "conversation": [
                {
                    "timestamp": turn.timestamp.isoformat(),
                    "speaker": turn.speaker,
                    "text": turn.text,
                    "metadata": turn.metadata,
                }
                for turn in self.conversation_history
            ],
        }

    async def _auto_disposition(self) -> Dict[str, Any]:
        """
        Use LLM to analyze conversation and generate disposition

        Returns:
            Disposition data (outcome, sentiment, next steps, etc.)
        """
        try:
            # Build conversation transcript
            transcript = "\n".join(
                [
                    f"{turn.speaker.upper()}: {turn.text}"
                    for turn in self.conversation_history
                    if turn.speaker in ["human", "bot"]
                ]
            )

            if not transcript.strip():
                return {
                    "outcome": "no_conversation",
                    "sentiment": "neutral",
                    "summary": "Call ended without conversation",
                }

            # Generate disposition using LLM
            messages = [
                {
                    "role": "system",
                    "content": """Analyze this phone conversation and provide a structured disposition.
Return a JSON object with:
- outcome: (connected|voicemail|no_answer|busy|interested|not_interested|callback|other)
- sentiment: (positive|neutral|negative)
- summary: Brief 1-2 sentence summary
- key_points: List of important points discussed
- next_action: Recommended next step""",
                },
                {
                    "role": "user",
                    "content": f"Conversation transcript:\n\n{transcript}",
                },
            ]

            response = await self.groq.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                temperature=0.3,
                max_tokens=300,
            )

            disposition_text = response.choices[0].message.content.strip()

            # Try to parse JSON
            try:
                # Extract JSON if wrapped in markdown
                if "```json" in disposition_text:
                    disposition_text = (
                        disposition_text.split("```json")[1].split("```")[0].strip()
                    )
                elif "```" in disposition_text:
                    disposition_text = (
                        disposition_text.split("```")[1].split("```")[0].strip()
                    )

                disposition = json.loads(disposition_text)
            except json.JSONDecodeError:
                # Fallback if not valid JSON
                disposition = {
                    "outcome": "completed",
                    "sentiment": "neutral",
                    "summary": disposition_text[:200],
                    "key_points": [],
                    "next_action": "review",
                }

            log.info(
                f"Auto-disposition: {disposition.get('outcome')} / {disposition.get('sentiment')}"
            )
            return disposition

        except Exception as e:
            log.error(f"Auto-disposition failed: {e}")
            return {
                "outcome": "error",
                "sentiment": "neutral",
                "summary": f"Disposition failed: {str(e)}",
                "error": str(e),
            }

    def _log_metrics(self):
        """Log call metrics"""
        if self.metrics.call_started and self.metrics.call_ended:
            duration = (
                self.metrics.call_ended - self.metrics.call_started
            ).total_seconds()
        else:
            duration = 0

        log.info(f"""
Bot {self.bot_id} Call Metrics:
  Duration: {duration:.1f}s
  Total turns: {self.metrics.total_turns}
  Interruptions: {self.metrics.interruptions}
  Avg STT latency: {self.metrics.avg_stt_latency_ms:.0f}ms
  Avg LLM latency: {self.metrics.avg_llm_latency_ms:.0f}ms
  Avg TTS latency: {self.metrics.avg_tts_latency_ms:.0f}ms
  Avg roundtrip: {self.metrics.avg_roundtrip_ms:.0f}ms
""")

    def _get_metrics_dict(self) -> Dict[str, Any]:
        """Get metrics as dictionary"""
        return {
            "call_started": self.metrics.call_started.isoformat()
            if self.metrics.call_started
            else None,
            "call_ended": self.metrics.call_ended.isoformat()
            if self.metrics.call_ended
            else None,
            "duration_seconds": (
                (self.metrics.call_ended - self.metrics.call_started).total_seconds()
                if self.metrics.call_started and self.metrics.call_ended
                else 0
            ),
            "total_turns": self.metrics.total_turns,
            "interruptions": self.metrics.interruptions,
            "avg_stt_latency_ms": round(self.metrics.avg_stt_latency_ms, 2),
            "avg_llm_latency_ms": round(self.metrics.avg_llm_latency_ms, 2),
            "avg_tts_latency_ms": round(self.metrics.avg_tts_latency_ms, 2),
            "avg_roundtrip_ms": round(self.metrics.avg_roundtrip_ms, 2),
        }

    def get_state(self) -> BotState:
        """Get current bot state"""
        return self.state

    def get_conversation_history(self) -> List[ConversationTurn]:
        """Get conversation history"""
        return self.conversation_history.copy()

    async def inject_context(self, context: Dict[str, Any]):
        """
        Inject additional context into the conversation
        Useful for CRM data, lead info, campaign scripts, etc.

        Args:
            context: Dictionary of contextual information
        """
        context_text = "\n".join([f"{k}: {v}" for k, v in context.items()])

        self.conversation_history.append(
            ConversationTurn(
                timestamp=datetime.now(),
                speaker="system",
                text="Context injected",
                metadata=context,
            )
        )

        # Update system prompt with context
        enhanced_prompt = f"""{self.system_prompt}

Additional Context:
{context_text}

Use this context to provide more personalized and relevant responses."""

        self.system_prompt = enhanced_prompt
        log.info(f"Bot {self.bot_id} context injected: {list(context.keys())}")

    async def emergency_stop(self):
        """Emergency stop - immediately halt all operations"""
        log.warning(f"Bot {self.bot_id} emergency stop triggered")
        self.is_speaking = False
        self.speech_interrupted = True
        await self.end_call(reason="emergency_stop")

    def can_send_sms(self) -> bool:
        """
        Check if SMS/application links can be sent on this call.

        Returns True only for live human calls, never for voicemails.
        Use this before sending any SMS messages to prevent spamming voicemails.

        Returns:
            bool: True if this is a human call and SMS is allowed
        """
        return self.call_type == "human"

    async def _auto_send_application_link(self):
        """
        Internal helper for LLM-triggered application link sends.
        Called when LLM response contains [SEND_APPLICATION_LINK].
        """
        try:
            result = await self.send_application_link()
            if result.get("success"):
                log.info(f"Bot {self.bot_id}: Auto-sent application link successfully")
            else:
                log.warning(
                    f"Bot {self.bot_id}: Auto-send failed: {result.get('message')}"
                )
        except Exception as e:
            log.error(f"Bot {self.bot_id}: Auto-send error: {e}")

    async def send_application_link(
        self,
        application_url: str = "https://apply.fundexpress.com",
        custom_message: str = None,
    ) -> Dict[str, Any]:
        """
        Send application link via SMS to the caller.

        Only sends if:
        - This is a live human call (not voicemail)
        - We have a valid phone number
        - Number is verified as mobile

        Args:
            application_url: URL to send (default: Fund Express application)
            custom_message: Optional custom message (default uses standard template)

        Returns:
            Dict with success status and details
        """
        # Check if SMS is allowed on this call type
        if not self.can_send_sms():
            log.info(f"Bot {self.bot_id}: SMS blocked - call_type is {self.call_type}")
            return {
                "success": False,
                "reason": "voicemail_call",
                "message": "SMS not sent - this is a voicemail call",
            }

        # Check if we have a phone number
        if not self.caller_phone_number:
            log.warning(f"Bot {self.bot_id}: No caller phone number available for SMS")
            return {
                "success": False,
                "reason": "no_phone_number",
                "message": "No phone number available",
            }

        try:
            # Import SignalWire manager
            from core.signalwire_manager import get_signalwire_manager

            sw_manager = get_signalwire_manager()

            # Check if it's a mobile number
            if not sw_manager.is_mobile_number(self.caller_phone_number):
                log.info(
                    f"Bot {self.bot_id}: Number {self.caller_phone_number} is not mobile - SMS skipped"
                )
                return {
                    "success": False,
                    "reason": "not_mobile",
                    "message": "Number is not a mobile phone - SMS not sent",
                }

            # Build message
            if custom_message:
                sms_message = custom_message
            else:
                sms_message = (
                    f"Thanks for speaking with Fund Express! "
                    f"Start your application here: {application_url} "
                    f"- Ava, Fund Express"
                )

            # Send SMS
            result = await sw_manager.send_sms(
                to_number=self.caller_phone_number, message=sms_message
            )

            if result.get("success"):
                log.info(
                    f"Bot {self.bot_id}: Application link sent to {self.caller_phone_number}"
                )
                # Record in conversation history
                self.conversation_history.append(
                    ConversationTurn(
                        timestamp=datetime.now(),
                        speaker="system",
                        text=f"SMS sent: {sms_message}",
                        metadata={
                            "sms_sid": result.get("message_sid"),
                            "to": self.caller_phone_number,
                        },
                    )
                )
            else:
                log.error(
                    f"Bot {self.bot_id}: Failed to send SMS - {result.get('error')}"
                )

            return result

        except Exception as e:
            log.error(f"Bot {self.bot_id}: Error sending application link: {e}")
            return {"success": False, "reason": "error", "message": str(e)}


# Example usage and integration helper
async def create_bot(
    bot_id: str,
    groq_api_key: str,
    deepgram_api_key: str,
    campaign_config: Dict[str, Any] = None,
    system_prompt: str = None,
    agent_settings: Dict[str, Any] = None,
) -> Bot:
    """
    Factory function to create and configure a bot

    Args:
        bot_id: Unique bot identifier
        groq_api_key: Groq API key
        deepgram_api_key: Deepgram API key
        campaign_config: Optional campaign configuration
        system_prompt: Optional custom system prompt for the bot
        agent_settings: Optional agent settings (voice_model, speed, pitch, temperature, etc.)

    Returns:
        Configured Bot instance
    """

    def on_state_change(state: BotState):
        """Example state change handler"""
        log.info(f"Bot {bot_id} state changed to: {state.value}")

    def on_audio_output(audio_chunk: bytes):
        """
        Example audio output handler
        This should be replaced with actual SIP audio sending
        """
        # In production: send to SIPManager or RTP stream
        pass

    # Apply agent settings if provided
    temperature = 0.7
    edge_voice = None
    if agent_settings:
        temperature = agent_settings.get("temperature", 0.7)
        edge_voice = agent_settings.get("edge_voice")
        # Log applied settings
        log.info(
            f"Applying agent settings: temp={temperature}, speed={agent_settings.get('speed')}, edge_voice={edge_voice}"
        )

    bot = Bot(
        bot_id=bot_id,
        groq_api_key=groq_api_key,
        deepgram_api_key=deepgram_api_key,
        system_prompt=system_prompt,
        on_state_change=on_state_change,
        on_audio_output=on_audio_output,
        temperature=temperature,
    )

    # Apply Edge TTS voice if specified
    if edge_voice:
        bot.edge_voice = edge_voice
        log.info(f"Bot {bot_id} using Edge TTS voice: {edge_voice}")

    # Apply speed, pitch, and interrupt settings
    if agent_settings:
        # Speed: convert 0.5-2.0 slider to Edge TTS rate string (-50% to +100%)
        speed = agent_settings.get("speed", 1.0)
        rate_percent = int((speed - 1.0) * 100)
        bot.edge_rate = f"+{rate_percent}%" if rate_percent >= 0 else f"{rate_percent}%"
        log.info(f"Bot {bot_id} speech speed: {speed} -> edge_rate: {bot.edge_rate}")

        # Pitch: convert 0.5-2.0 slider to Edge TTS pitch string (-50Hz to +50Hz)
        pitch = agent_settings.get("pitch", 1.0)
        pitch_hz = int((pitch - 1.0) * 50)  # Map 0.5-2.0 to -25Hz to +50Hz
        bot.edge_pitch = f"+{pitch_hz}Hz" if pitch_hz >= 0 else f"{pitch_hz}Hz"
        log.info(f"Bot {bot_id} speech pitch: {pitch} -> edge_pitch: {bot.edge_pitch}")

        # Interrupt sensitivity: convert 0.0-1.0 to grace period (higher sensitivity = shorter grace period)
        # 0.0 sensitivity = 1.0s grace (hard to interrupt), 1.0 sensitivity = 0.2s grace (easy to interrupt)
        interrupt_sensitivity = agent_settings.get("interrupt_sensitivity", 0.5)
        bot.interrupt_grace_period = 1.0 - (interrupt_sensitivity * 0.8)
        log.info(
            f"Bot {bot_id} interrupt sensitivity: {interrupt_sensitivity} -> grace_period: {bot.interrupt_grace_period}s"
        )

        # Also update temperature if it wasn't set in constructor
        if "temperature" in agent_settings:
            bot.temperature = agent_settings["temperature"]

    # Store agent settings on bot for later use
    if agent_settings:
        bot.agent_settings = agent_settings

    # Inject campaign context if provided
    if campaign_config:
        await bot.inject_context(campaign_config)

    return bot
