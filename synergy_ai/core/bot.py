"""
NeuralSync - Bot Core
Single-call async bot with Groq LLM, Deepgram STT, and Piper TTS
Target: <500ms round-trip latency
"""

import asyncio
import logging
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

# TTS - Piper
try:
    from piper.voice import PiperVoice
except ImportError:
    # Fallback for development
    PiperVoice = None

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
        return (current_avg * (count - 1) + new_value) / count


class Bot:
    """
    Production-grade AI phone bot handling single conversation

    Features:
    - Groq LLM (llama-3.1-70b-instant) for natural conversation
    - Deepgram Nova-2 streaming STT
    - Piper TTS with onnxruntime (180-280ms target)
    - State machine with interrupt handling
    - Auto-disposition via LLM at call end
    - <500ms total round-trip latency target
    """

    def __init__(
        self,
        bot_id: str,
        groq_api_key: str,
        deepgram_api_key: str,
        piper_model_path: str = "/usr/share/piper/models/en_US-lessac-medium.onnx",
        system_prompt: str = None,
        on_state_change: Optional[Callable[[BotState], None]] = None,
        on_audio_output: Optional[Callable[[bytes], None]] = None,
    ):
        """
        Initialize bot instance

        Args:
            bot_id: Unique identifier for this bot
            groq_api_key: Groq API key
            deepgram_api_key: Deepgram API key
            piper_model_path: Path to Piper ONNX model
            system_prompt: Custom system prompt for LLM
            on_state_change: Callback when bot state changes
            on_audio_output: Callback to send audio to SIP (bytes, 8kHz PCM)
        """
        self.bot_id = bot_id
        self.state = BotState.IDLE

        # Callbacks
        self.on_state_change = on_state_change
        self.on_audio_output = on_audio_output

        # API clients
        self.groq = AsyncGroq(api_key=groq_api_key)
        self.deepgram = DeepgramClient(
            deepgram_api_key,
            config=DeepgramClientOptions(options={"keepalive": "true"})
        )

        # TTS setup
        self.piper_model_path = Path(piper_model_path)
        self.piper_voice: Optional[PiperVoice] = None
        self._init_piper()

        # Conversation state
        self.system_prompt = system_prompt or self._default_system_prompt()
        self.conversation_history: List[ConversationTurn] = []
        self.current_context: List[Dict[str, str]] = []

        # Audio streaming
        self.deepgram_connection = None
        self.audio_buffer = asyncio.Queue()
        self.is_speaking = False
        self.speech_interrupted = False

        # Metrics
        self.metrics = CallMetrics()

        # Tasks
        self.stt_task: Optional[asyncio.Task] = None
        self.processing_task: Optional[asyncio.Task] = None

        # Configuration
        self.sample_rate = 8000  # SIP/telephony standard
        self.vad_silence_ms = 800  # Voice activity detection silence threshold
        self.interrupt_threshold_ms = 300  # Interrupt detection threshold

        log.info(f"Bot {bot_id} initialized")

    def _default_system_prompt(self) -> str:
        """Default system prompt for sales/support bot"""
        return """You are a professional AI assistant conducting a phone conversation.
You should be friendly, concise, and natural in your responses. Keep your responses
brief (1-3 sentences) as this is a phone call. Listen carefully and ask clarifying
questions when needed. Your goal is to help the caller efficiently."""

    def _init_piper(self):
        """Initialize Piper TTS voice"""
        try:
            if PiperVoice is None:
                log.warning("Piper not available, TTS will be disabled")
                return

            if not self.piper_model_path.exists():
                log.error(f"Piper model not found: {self.piper_model_path}")
                return

            self.piper_voice = PiperVoice.load(
                str(self.piper_model_path),
                use_cuda=False  # Use CPU with onnxruntime for consistency
            )
            log.info(f"Piper TTS loaded: {self.piper_model_path}")
        except Exception as e:
            log.error(f"Failed to initialize Piper: {e}")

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
            self.conversation_history.append(ConversationTurn(
                timestamp=datetime.now(),
                speaker="system",
                text="Call metadata",
                metadata=metadata
            ))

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
        """Initialize Deepgram streaming STT"""
        try:
            options = LiveOptions(
                model="nova-2",
                language="en-US",
                encoding="linear16",
                sample_rate=self.sample_rate,
                channels=1,
                interim_results=True,
                endpointing=self.vad_silence_ms,
                vad_events=True,
                punctuate=True,
                smart_format=True,
            )

            self.deepgram_connection = self.deepgram.listen.live.v("1")

            # Set up event handlers
            self.deepgram_connection.on(
                LiveTranscriptionEvents.Transcript,
                self._on_deepgram_transcript
            )
            self.deepgram_connection.on(
                LiveTranscriptionEvents.SpeechStarted,
                self._on_speech_started
            )
            self.deepgram_connection.on(
                LiveTranscriptionEvents.Error,
                self._on_deepgram_error
            )

            # Start connection
            if not await self.deepgram_connection.start(options):
                raise Exception("Failed to start Deepgram connection")

            # Start audio streaming task
            self.stt_task = asyncio.create_task(self._stream_audio_to_stt())

            log.info(f"Bot {self.bot_id} STT streaming started")

        except Exception as e:
            log.error(f"Failed to start STT: {e}")
            raise

    async def _stream_audio_to_stt(self):
        """Stream audio from buffer to Deepgram"""
        try:
            while self.state not in [BotState.ENDED, BotState.IDLE]:
                try:
                    audio_chunk = await asyncio.wait_for(
                        self.audio_buffer.get(),
                        timeout=0.1
                    )
                    if self.deepgram_connection:
                        self.deepgram_connection.send(audio_chunk)
                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    log.error(f"Audio streaming error: {e}")
                    break
        except Exception as e:
            log.error(f"STT streaming task failed: {e}")

    def _on_speech_started(self, *args, **kwargs):
        """Handle speech start event (interrupt detection)"""
        if self.is_speaking:
            # Human started speaking while bot is talking - interrupt!
            self.speech_interrupted = True
            self.metrics.interruptions += 1
            log.info(f"Bot {self.bot_id} interrupted by human speech")
            asyncio.create_task(self._handle_interrupt())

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
                    metadata={"confidence": confidence}
                )
                self.conversation_history.append(turn)

                # Update metrics
                self.metrics.total_turns += 1

                # Process the transcript asynchronously
                asyncio.create_task(self._process_human_input(transcript))
            else:
                # Interim result - could be used for faster interrupt detection
                log.debug(f"STT (interim): {transcript}")

        except Exception as e:
            log.error(f"Transcript handler error: {e}")

    def _on_deepgram_error(self, *args, **kwargs):
        """Handle Deepgram errors"""
        error = kwargs.get("error")
        log.error(f"Deepgram error: {error}")

    async def _generate_greeting(self) -> str:
        """Generate initial greeting using LLM"""
        try:
            messages = [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": "Generate a brief, friendly greeting to start the call. Keep it under 2 sentences."}
            ]

            response = await self.groq.chat.completions.create(
                model="llama-3.1-70b-instant",
                messages=messages,
                temperature=0.7,
                max_tokens=100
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
                model="llama-3.1-70b-instant",
                messages=messages,
                temperature=0.7,
                max_tokens=150,
                top_p=0.9,
            )

            llm_latency = (time.time() - llm_start) * 1000

            response_text = response.choices[0].message.content.strip()

            # Update metrics
            count = sum(1 for t in self.conversation_history if t.speaker == "bot") + 1
            self.metrics.avg_llm_latency_ms = self.metrics.update_avg(
                self.metrics.avg_llm_latency_ms,
                llm_latency,
                count
            )

            log.info(f"LLM response ({llm_latency:.0f}ms): {response_text}")

            # Record bot turn
            self.conversation_history.append(ConversationTurn(
                timestamp=datetime.now(),
                speaker="bot",
                text=response_text,
                metadata={"llm_latency_ms": llm_latency}
            ))

            # Speak the response
            await self.speak(response_text)

        except Exception as e:
            log.error(f"Processing error: {e}")
            await self.speak("I'm sorry, I didn't quite catch that. Could you repeat?")

    async def speak(self, text: str):
        """
        Synthesize speech and send to audio output
        Target: 180-280ms TTS latency

        Args:
            text: Text to synthesize
        """
        if self.state == BotState.ENDED:
            return

        self._set_state(BotState.SPEAKING)
        self.is_speaking = True
        self.speech_interrupted = False

        tts_start = time.time()

        try:
            audio_data = await self._synthesize_speech(text)

            tts_latency = (time.time() - tts_start) * 1000

            # Update metrics
            count = sum(1 for t in self.conversation_history if t.speaker == "bot")
            self.metrics.avg_tts_latency_ms = self.metrics.update_avg(
                self.metrics.avg_tts_latency_ms,
                tts_latency,
                count
            )

            log.info(f"TTS completed ({tts_latency:.0f}ms) for: {text[:50]}...")

            # Stream audio to output
            if self.on_audio_output and audio_data:
                await self._stream_audio_output(audio_data)

        except Exception as e:
            log.error(f"TTS error: {e}")
        finally:
            self.is_speaking = False
            if self.state != BotState.ENDED:
                self._set_state(BotState.LISTENING)

    async def _synthesize_speech(self, text: str) -> Optional[bytes]:
        """
        Synthesize speech using Piper TTS
        Target: 180-280ms

        Returns:
            Raw PCM audio bytes (8kHz, 16-bit, mono)
        """
        if not self.piper_voice:
            log.warning("Piper not initialized, skipping TTS")
            return None

        try:
            # Run Piper in executor to avoid blocking
            loop = asyncio.get_event_loop()
            audio_bytes = await loop.run_in_executor(
                None,
                self._piper_synthesize,
                text
            )
            return audio_bytes

        except Exception as e:
            log.error(f"Piper synthesis error: {e}")
            return None

    def _piper_synthesize(self, text: str) -> bytes:
        """
        Synchronous Piper synthesis (run in executor)
        """
        audio_stream = io.BytesIO()

        # Synthesize with Piper
        with wave.open(audio_stream, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(self.sample_rate)

            # Piper generates audio chunks
            self.piper_voice.synthesize(text, wav_file)

        # Extract raw PCM (skip WAV header)
        audio_stream.seek(44)  # Skip WAV header (44 bytes)
        return audio_stream.read()

    async def _stream_audio_output(self, audio_data: bytes):
        """
        Stream audio to output in chunks with interrupt handling

        Args:
            audio_data: Raw PCM audio bytes
        """
        chunk_size = 320  # 20ms chunks at 8kHz (160 samples * 2 bytes)

        for i in range(0, len(audio_data), chunk_size):
            if self.speech_interrupted or self.state == BotState.ENDED:
                log.info("Audio streaming interrupted")
                break

            chunk = audio_data[i:i + chunk_size]

            if self.on_audio_output:
                try:
                    self.on_audio_output(chunk)
                except Exception as e:
                    log.error(f"Audio output callback error: {e}")

            # Small delay to maintain real-time streaming
            await asyncio.sleep(0.02)  # 20ms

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

        # Clean up STT
        if self.stt_task and not self.stt_task.done():
            self.stt_task.cancel()

        if self.deepgram_connection:
            try:
                await self.deepgram_connection.finish()
            except Exception as e:
                log.error(f"Deepgram cleanup error: {e}")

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
                    "metadata": turn.metadata
                }
                for turn in self.conversation_history
            ]
        }

    async def _auto_disposition(self) -> Dict[str, Any]:
        """
        Use LLM to analyze conversation and generate disposition

        Returns:
            Disposition data (outcome, sentiment, next steps, etc.)
        """
        try:
            # Build conversation transcript
            transcript = "\n".join([
                f"{turn.speaker.upper()}: {turn.text}"
                for turn in self.conversation_history
                if turn.speaker in ["human", "bot"]
            ])

            if not transcript.strip():
                return {
                    "outcome": "no_conversation",
                    "sentiment": "neutral",
                    "summary": "Call ended without conversation"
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
- next_action: Recommended next step"""
                },
                {
                    "role": "user",
                    "content": f"Conversation transcript:\n\n{transcript}"
                }
            ]

            response = await self.groq.chat.completions.create(
                model="llama-3.1-70b-instant",
                messages=messages,
                temperature=0.3,
                max_tokens=300
            )

            disposition_text = response.choices[0].message.content.strip()

            # Try to parse JSON
            try:
                # Extract JSON if wrapped in markdown
                if "```json" in disposition_text:
                    disposition_text = disposition_text.split("```json")[1].split("```")[0].strip()
                elif "```" in disposition_text:
                    disposition_text = disposition_text.split("```")[1].split("```")[0].strip()

                disposition = json.loads(disposition_text)
            except json.JSONDecodeError:
                # Fallback if not valid JSON
                disposition = {
                    "outcome": "completed",
                    "sentiment": "neutral",
                    "summary": disposition_text[:200],
                    "key_points": [],
                    "next_action": "review"
                }

            log.info(f"Auto-disposition: {disposition.get('outcome')} / {disposition.get('sentiment')}")
            return disposition

        except Exception as e:
            log.error(f"Auto-disposition failed: {e}")
            return {
                "outcome": "error",
                "sentiment": "neutral",
                "summary": f"Disposition failed: {str(e)}",
                "error": str(e)
            }

    def _log_metrics(self):
        """Log call metrics"""
        if self.metrics.call_started and self.metrics.call_ended:
            duration = (self.metrics.call_ended - self.metrics.call_started).total_seconds()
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
            "call_started": self.metrics.call_started.isoformat() if self.metrics.call_started else None,
            "call_ended": self.metrics.call_ended.isoformat() if self.metrics.call_ended else None,
            "duration_seconds": (
                (self.metrics.call_ended - self.metrics.call_started).total_seconds()
                if self.metrics.call_started and self.metrics.call_ended else 0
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

        self.conversation_history.append(ConversationTurn(
            timestamp=datetime.now(),
            speaker="system",
            text="Context injected",
            metadata=context
        ))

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


# Example usage and integration helper
async def create_bot(
    bot_id: str,
    groq_api_key: str,
    deepgram_api_key: str,
    piper_model_path: str = "/usr/share/piper/models/en_US-lessac-medium.onnx",
    campaign_config: Dict[str, Any] = None
) -> Bot:
    """
    Factory function to create and configure a bot

    Args:
        bot_id: Unique bot identifier
        groq_api_key: Groq API key
        deepgram_api_key: Deepgram API key
        piper_model_path: Path to Piper model
        campaign_config: Optional campaign configuration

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

    bot = Bot(
        bot_id=bot_id,
        groq_api_key=groq_api_key,
        deepgram_api_key=deepgram_api_key,
        piper_model_path=piper_model_path,
        on_state_change=on_state_change,
        on_audio_output=on_audio_output
    )

    # Inject campaign context if provided
    if campaign_config:
        await bot.inject_context(campaign_config)

    return bot
