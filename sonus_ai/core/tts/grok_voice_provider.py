"""
xAI Grok Voice Agent - Realtime Speech-to-Speech Provider

End-to-end voice agent using xAI's Grok realtime API:
- Speech-in → Reasoning → Speech-out (single model)
- WebSocket-based real-time communication
- OpenAI-compatible SDK interface
- Pricing: $0.05/minute flat rate

API Docs: https://docs.x.ai/docs/guides/voice
Endpoint: wss://api.x.ai/v1/realtime
"""

import asyncio
import audioop
import base64
import json
import logging
import os
from typing import AsyncGenerator, Callable, Optional, Dict, Any
from datetime import datetime

from .base import TTSProvider

logger = logging.getLogger(__name__)


class GrokVoiceProvider(TTSProvider):
    """
    xAI Grok Voice Agent - End-to-end realtime speech-to-speech.

    This provider handles BOTH STT and TTS in a single model:
    - Input: PCM audio chunks (human speech)
    - Output: PCM audio chunks (AI speech)

    When selected, replaces traditional STT + LLM + TTS pipeline.
    """

    # Grok Voice voices
    VOICES = {
        "grok-voice-default": "Grok Voice (Default) - Natural Conversation",
        "grok-voice-fast": "Grok Voice (Fast) - Low Latency",
        "grok-voice-premium": "Grok Voice (Premium) - Highest Quality",
    }

    # API endpoint
    WS_URL = "wss://api.x.ai/v1/realtime"

    # Default API key (can be overridden) - SECURITY: loaded from env. See sonus_ai/.env.template.
    DEFAULT_API_KEY = os.getenv("XAI_API_KEY")

    # Audio format
    SAMPLE_RATE = 24000  # Grok expects 24kHz PCM16
    CHANNELS = 1

    def __init__(
        self,
        api_key: str,
        voice: str = "grok-voice-default",
        system_prompt: str = None,
        on_transcript: Optional[Callable[[str, bool], None]] = None,
        on_audio_start: Optional[Callable[[], None]] = None,
    ):
        """
        Initialize Grok Voice provider.

        Args:
            api_key: xAI API key
            voice: Voice model to use
            system_prompt: System instructions for the agent
            on_transcript: Callback for transcripts (text, is_final)
            on_audio_start: Callback when AI starts speaking
        """
        self.api_key = api_key
        self.voice = voice
        self.system_prompt = system_prompt or self._default_prompt()
        self.on_transcript = on_transcript
        self.on_audio_start = on_audio_start

        # WebSocket connection
        self._ws = None
        self._connected = False
        self._should_reconnect = False

        # Audio state
        self._is_speaking = False
        self._input_queue: asyncio.Queue[bytes] = asyncio.Queue()
        self._output_queue: asyncio.Queue[bytes] = asyncio.Queue()

        # Session management
        self._session_id: Optional[str] = None
        self._conversation_history: list[dict] = []

        # Tasks
        self._receive_task: Optional[asyncio.Task] = None
        self._send_task: Optional[asyncio.Task] = None

        logger.info(f"GrokVoiceProvider initialized: voice={voice}")

    def _default_prompt(self) -> str:
        return """You are a helpful AI voice assistant. Be concise, natural, and friendly. Keep responses brief for voice conversations."""

    @property
    def name(self) -> str:
        return "grok-voice"

    @property
    def supports_streaming(self) -> bool:
        return True

    def set_voice(self, voice: str) -> None:
        """Set the voice model."""
        if voice in self.VOICES:
            self.voice = voice
            logger.info(f"GrokVoice voice set to: {voice}")

    def set_rate(self, rate: float) -> None:
        """Grok Voice controls rate internally - this is a no-op."""
        pass

    def set_pitch(self, pitch: float) -> None:
        """Grok Voice controls pitch internally - this is a no-op."""
        pass

    async def connect(self) -> bool:
        """
        Connect to Grok Voice realtime API.

        Returns:
            True if connection successful
        """
        if self._connected:
            return True

        try:
            import websockets
            import httpx

            # Construct WebSocket URL with API key
            ws_url = f"{self.WS_URL}?api_key={self.api_key}"

            logger.info(f"Connecting to Grok Voice API: {self.WS_URL}")

            # Connect with timeout
            self._ws = await asyncio.wait_for(
                websockets.connect(
                    ws_url,
                    ping_interval=20,
                    ping_timeout=10,
                    close_timeout=10,
                ),
                timeout=10.0,
            )

            self._connected = True
            self._should_reconnect = True

            # Send session configuration
            await self._configure_session()

            # Start receive and send tasks
            self._receive_task = asyncio.create_task(self._receive_loop())
            self._send_task = asyncio.create_task(self._send_loop())

            logger.info("GrokVoice connected successfully")
            return True

        except asyncio.TimeoutError:
            logger.error("GrokVoice connection timed out")
            return False
        except Exception as e:
            logger.error(f"GrokVoice connection failed: {e}")
            return False

    async def _configure_session(self):
        """Send session configuration to Grok Voice API."""
        config = {
            "type": "session.update",
            "session": {
                "instructions": self.system_prompt,
                "voice": self._get_voice_model(),
                "input_audio_format": "pcm16",
                "input_audio_transcription": {
                    "model": "whisper-1"  # Grok uses Whisper internally
                },
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.5,
                    "prefix_padding_ms": 300,
                    "silence_duration_ms": 500,
                },
                "tools": [],
            },
        }

        if self._ws:
            await self._ws.send(json.dumps(config))
            logger.debug("Session configuration sent")

    def _get_voice_model(self) -> str:
        """Map voice name to Grok model."""
        voice_map = {
            "grok-voice-default": "verse-cascade",  # Default Grok voice
            "grok-voice-fast": "verse-cascade",
            "grok-voice-premium": "verse-cascade",
        }
        return voice_map.get(self.voice, "verse-cascade")

    async def _receive_loop(self):
        """Receive messages from Grok Voice API."""
        try:
            async for message in self._ws:
                try:
                    data = json.loads(message)
                    await self._handle_message(data)
                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to parse message: {e}")
                except Exception as e:
                    logger.error(f"Error handling message: {e}")

        except Exception as e:
            logger.error(f"Receive loop error: {e}")
            self._connected = False

    async def _handle_message(self, data: dict):
        """Handle incoming message from Grok API."""
        msg_type = data.get("type")

        # Session created
        if msg_type == "session.created":
            self._session_id = data.get("session", {}).get("id")
            logger.info(f"Session created: {self._session_id}")

        # Session updated
        elif msg_type == "session.updated":
            logger.debug("Session updated")

        # Transcript (STT result)
        elif msg_type == "conversation.item.input_audio_transcription.completed":
            transcript = data.get("transcript", "")
            if transcript and self.on_transcript:
                self.on_transcript(transcript, True)
                logger.info(f"Transcript: {transcript}")

        # Response started (AI开始说话)
        elif msg_type == "response.started":
            self._is_speaking = True
            if self.on_audio_start:
                self.on_audio_start()
            logger.info("AI started speaking")

        # Audio chunk (TTS audio)
        elif msg_type == "response.audio.delta":
            # Base64-encoded PCM audio
            audio_b64 = data.get("delta", "")
            if audio_b64:
                try:
                    audio_bytes = base64.b64decode(audio_b64)
                    # Convert 24kHz to 8kHz for telephony
                    audio_8khz = self._resample_to_8khz(audio_bytes)
                    await self._output_queue.put(audio_8khz)
                except Exception as e:
                    logger.error(f"Audio decode error: {e}")

        # Response done
        elif msg_type == "response.done":
            self._is_speaking = False
            logger.info("AI finished speaking")

        # Error
        elif msg_type == "error":
            error_msg = data.get("error", {}).get("message", "Unknown error")
            logger.error(f"Grok Voice API error: {error_msg}")

    async def _send_loop(self):
        """Send audio and control messages to Grok API."""
        try:
            while self._connected:
                # Get audio chunk from input queue
                try:
                    audio_chunk = await asyncio.wait_for(
                        self._input_queue.get(), timeout=0.1
                    )
                except asyncio.TimeoutError:
                    continue

                # Send as base64-encoded PCM
                audio_b64 = base64.b64encode(audio_chunk).decode("utf-8")

                message = {
                    "type": "input_audio_buffer.append",
                    "audio": audio_b64,
                }

                if self._ws:
                    await self._ws.send(json.dumps(message))

        except Exception as e:
            logger.error(f"Send loop error: {e}")
            self._connected = False

    def _resample_to_8khz(self, audio_bytes: bytes) -> bytes:
        """
        Resample audio from 24kHz PCM16 to 8kHz PCM16 for telephony.

        Args:
            audio_bytes: 24kHz PCM16 audio

        Returns:
            8kHz PCM16 audio
        """
        # audioop.ratecv: (data, width, channels, inrate, outrate, state[, weight])
        # 2 = 16-bit samples
        resampled, _ = audioop.ratecv(
            audio_bytes, 2, 1, self.SAMPLE_RATE, 8000, None
        )
        return resampled

    async def synthesize(self, text: str) -> Optional[bytes]:
        """
        Synthesize is NOT used for Grok Voice - use feed_audio() instead.

        This method is provided for API compatibility but will not work
        as expected since Grok Voice is end-to-end.

        Returns:
            None (not supported)
        """
        logger.warning(
            "synthesize() not supported for Grok Voice - use feed_audio() instead"
        )
        return None

    async def synthesize_streaming(self, text: str) -> AsyncGenerator[bytes, None]:
        """
        Streaming synthesis is NOT used for Grok Voice.

        Use get_audio_output() generator instead.
        """
        logger.warning(
            "synthesize_streaming() not supported for Grok Voice - use feed_audio()"
        )
        return
        yield  # Make it a generator

    async def feed_audio(self, audio_chunk: bytes):
        """
        Feed audio input to Grok Voice (human speech).

        Args:
            audio_chunk: PCM audio bytes (8kHz, 16-bit, mono)
        """
        if not self._connected:
            logger.warning("Not connected, cannot feed audio")
            return

        # Resample from 8kHz to 24kHz for Grok
        audio_24khz = self._resample_to_24khz(audio_chunk)
        await self._input_queue.put(audio_24khz)

    def _resample_to_24khz(self, audio_bytes: bytes) -> bytes:
        """
        Resample audio from 8kHz PCM16 to 24kHz PCM16 for Grok.

        Args:
            audio_bytes: 8kHz PCM16 audio

        Returns:
            24kHz PCM16 audio
        """
        resampled, _ = audioop.ratecv(audio_bytes, 2, 1, 8000, self.SAMPLE_RATE, None)
        return resampled

    async def get_audio_output(self) -> AsyncGenerator[bytes, None]:
        """
        Get audio output from Grok Voice (AI speech).

        Yields:
            PCM audio chunks (8kHz, 16-bit, mono)
        """
        while self._connected:
            try:
                audio_chunk = await asyncio.wait_for(
                    self._output_queue.get(), timeout=0.1
                )
                yield audio_chunk
            except asyncio.TimeoutError:
                continue

    async def disconnect(self):
        """Disconnect from Grok Voice API."""
        self._should_reconnect = False
        self._connected = False

        # Cancel tasks
        if self._receive_task:
            self._receive_task.cancel()
        if self._send_task:
            self._send_task.cancel()

        # Close WebSocket
        if self._ws:
            await self._ws.close()

        logger.info("GrokVoice disconnected")

    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.disconnect()


# Factory function
def create_grok_voice_provider(
    api_key: str,
    voice: str = "grok-voice-default",
    system_prompt: str = None,
    on_transcript: Callable[[str, bool], None] = None,
    on_audio_start: Callable[[], None] = None,
) -> GrokVoiceProvider:
    """
    Factory function to create Grok Voice provider.

    Args:
        api_key: xAI API key
        voice: Voice model to use
        system_prompt: System instructions
        on_transcript: Callback for transcripts
        on_audio_start: Callback when AI starts speaking

    Returns:
        Configured GrokVoiceProvider instance
    """
    return GrokVoiceProvider(
        api_key=api_key,
        voice=voice,
        system_prompt=system_prompt,
        on_transcript=on_transcript,
        on_audio_start=on_audio_start,
    )
