"""
Sonus AI Voice Bot - Modular Architecture
Clean, modular voice bot with swappable STT, LLM, and TTS providers.

This replaces the monolithic bot.py with a cleaner design.
"""

import asyncio
import audioop
import functools
import hashlib
import io
import json
import re
import time
from abc import ABC, abstractmethod
from collections import deque, OrderedDict
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Tuple

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

# WebSocket exceptions for reconnection handling
try:
    from websockets.exceptions import ConnectionClosed as WebSocketConnectionClosed
except ImportError:
    # Fallback if websockets is not installed - use base Exception
    WebSocketConnectionClosed = Exception  # type: ignore

# Note: MemoryManager removed - training mode functionality deprecated
# Agents are now edited via the UI, not via voice commands

# Deepgram TTS support - lazy imported to avoid circular imports
_deepgram_tts_provider_class = None


def _get_deepgram_tts_class():
    """Lazy load Deepgram TTS provider to avoid circular imports."""
    global _deepgram_tts_provider_class
    if _deepgram_tts_provider_class is None:
        from core.tts.deepgram_tts_provider import DeepgramTTSProvider, DEEPGRAM_VOICES

        _deepgram_tts_provider_class = (DeepgramTTSProvider, DEEPGRAM_VOICES)
    return _deepgram_tts_provider_class


# =============================================================================
# GLOBAL CONNECTION POOLS & PRE-WARMING
# =============================================================================
# These are initialized ONCE at module load and shared across all VoiceBot instances
# to eliminate per-call connection overhead (saves ~2-5 seconds per call)

# TTS timeout and retry configuration
TTS_TIMEOUT = 3.0  # seconds
TTS_MAX_RETRIES = 3
TTS_CONCURRENCY_LIMIT = 50  # Max concurrent TTS requests to prevent thundering herd

_global_httpx_client: Optional["httpx.AsyncClient"] = None
_global_httpx_lock = asyncio.Lock()
_global_deepgram_pool: Optional["DeepgramConnectionPool"] = None
_greeting_cache: Dict[str, bytes] = {}  # agent_id -> pre-synthesized greeting audio
_tts_cache_global: Optional["TTSCache"] = None  # Global TTS cache shared across bots
_tts_semaphore: Optional[asyncio.Semaphore] = None  # Limits concurrent TTS API calls


def _get_tts_semaphore() -> asyncio.Semaphore:
    """Get or create global TTS semaphore for concurrency control.

    Limits concurrent TTS API requests to prevent:
    1. Thundering herd overwhelming Edge TTS API
    2. Connection pool exhaustion
    3. Latency spikes from API rate limiting
    """
    global _tts_semaphore
    if _tts_semaphore is None:
        _tts_semaphore = asyncio.Semaphore(TTS_CONCURRENCY_LIMIT)
    return _tts_semaphore


async def get_global_httpx_client() -> "httpx.AsyncClient":
    """Get or create global HTTP client with connection pooling.

    This client is shared across ALL VoiceBot instances to:
    1. Eliminate cold-start TCP handshake latency (~100-200ms per connection)
    2. Reuse keep-alive connections for TTS API calls
    3. Prevent socket exhaustion at scale (100+ concurrent calls)
    """
    global _global_httpx_client
    if _global_httpx_client is None:
        async with _global_httpx_lock:
            if _global_httpx_client is None:
                import httpx

                limits = httpx.Limits(
                    max_connections=200,  # Support 100+ concurrent calls
                    max_keepalive_connections=50,
                )
                timeout = httpx.Timeout(timeout=10.0, connect=3.0)
                _global_httpx_client = httpx.AsyncClient(
                    limits=limits,
                    timeout=timeout,
                    http2=True,  # HTTP/2 multiplexing for better performance
                )
                log.info("Global HTTP client initialized with connection pooling")
    return _global_httpx_client


async def prewarm_tts_connection(base_url: str = "http://localhost:5050"):
    """Pre-warm TTS connection by making a tiny request.

    Call this at server startup to eliminate first-call latency.
    """
    try:
        client = await get_global_httpx_client()
        # Tiny synthesis to warm up the connection
        await client.post(
            f"{base_url}/v1/audio/speech",
            json={
                "model": "tts-1",
                "input": ".",
                "voice": "en-US-AvaNeural",
                "response_format": "mp3",
                "speed": 1.0,
            },
            timeout=5.0,
        )
        log.info("TTS connection pre-warmed")
    except Exception as e:
        log.warning(f"TTS pre-warm failed (non-critical): {e}")


async def presyntheisize_greeting(
    greeting: str, voice: str = "en-US-AvaNeural", agent_id: str = "default"
) -> Optional[bytes]:
    """Pre-synthesize a greeting to cache for instant playback.

    Call this when an agent is configured to pre-cache their greeting.
    Returns mulaw audio ready for SignalWire.
    """
    global _greeting_cache

    cache_key = f"{agent_id}:{voice}:{greeting[:50]}"
    if cache_key in _greeting_cache:
        return _greeting_cache[cache_key]

    try:
        client = await get_global_httpx_client()
        response = await client.post(
            "http://localhost:5050/v1/audio/speech",
            json={
                "model": "tts-1",
                "input": greeting,
                "voice": voice,
                "response_format": "mp3",
                "speed": 1.2,
            },
        )
        if response.status_code == 200:
            mp3_data = response.content
            # Convert to mulaw synchronously (fast operation)
            import miniaudio

            decoded = miniaudio.decode(
                mp3_data, output_format=miniaudio.SampleFormat.SIGNED16
            )
            pcm_data = bytes(decoded.samples)
            if decoded.nchannels == 2:
                pcm_data = audioop.tomono(pcm_data, 2, 0.5, 0.5)
            if decoded.sample_rate != 8000:
                pcm_data, _ = audioop.ratecv(
                    pcm_data, 2, 1, decoded.sample_rate, 8000, None
                )
            mulaw = audioop.lin2ulaw(pcm_data, 2)
            _greeting_cache[cache_key] = mulaw
            log.info(f"Pre-synthesized greeting for {agent_id}: {len(mulaw)} bytes")
            return mulaw
    except Exception as e:
        log.error(f"Failed to pre-synthesize greeting: {e}")
    return None


def get_cached_greeting(greeting: str, voice: str, agent_id: str) -> Optional[bytes]:
    """Get a pre-synthesized greeting if available."""
    cache_key = f"{agent_id}:{voice}:{greeting[:50]}"
    return _greeting_cache.get(cache_key)


# Memory management constants
MAX_CONVERSATION_TURNS = 50  # Maximum conversation turns to keep
MAX_LLM_HISTORY_TOKENS = 4000  # Approximate max tokens for LLM history
CHARS_PER_TOKEN = 4  # Approximate characters per token

# Dollar amount detection pattern
DOLLAR_AMOUNT_PATTERN = re.compile(
    r"\$?\d{1,3}(?:,?\d{3})*(?:\.\d{2})?"  # $50,000 or 50000 or 50,000.00
    r"|(?:(?:fifty|sixty|seventy|eighty|ninety|hundred|thousand|million)\s*)+"  # word amounts
    r"|\d+\s*(?:k|K|grand|thousand|mil|million)",  # 50k, 100 thousand, etc.
    re.IGNORECASE,
)

# =============================================================================
# CONSENT DISCLAIMER - Disabled for now
# =============================================================================
CONSENT_DISCLAIMER = ""

# =============================================================================
# AUDIO PLAYBACK CONSTANTS
# =============================================================================

# Audio format for telephony: 8kHz sample rate, 8-bit mulaw (1 byte per sample)
AUDIO_SAMPLE_RATE_HZ = 8000
MULAW_BYTES_PER_SAMPLE = 1  # mulaw is 8-bit (1 byte per sample)

# Interrupt detection interval: How often we yield to the event loop to check
# for user interrupts during audio playback.
#
# Trade-offs:
# - Smaller interval (e.g., 100ms): More responsive interrupts, but more async overhead
# - Larger interval (e.g., 1000ms): Less overhead, but slower interrupt response
# - 100ms provides very responsive interrupt detection for natural conversation flow
#
# IMPORTANT: We only yield to the event loop (asyncio.sleep(0)) between chunks,
# NOT blocking with real delays. The audio buffer is sent immediately to SignalWire
# which handles its own playback timing. The previous implementation had a critical
# bug: await asyncio.sleep(0.05) per 100ms chunk added 50% latency overhead,
# causing a 10-second response to take 15 seconds.
INTERRUPT_CHECK_INTERVAL_MS = 100

# Calculate chunk size from sample rate (not magic numbers)
# Formula: sample_rate * bytes_per_sample * interval_seconds
# = 8000 * 1 * 0.5 = 4000 bytes per chunk (500ms of audio)
INTERRUPT_CHECK_CHUNK_SIZE = int(
    AUDIO_SAMPLE_RATE_HZ * MULAW_BYTES_PER_SAMPLE * INTERRUPT_CHECK_INTERVAL_MS / 1000
)

import httpx

from utils.logging import get_logger, bind_context, clear_context

log = get_logger(__name__)


# =============================================================================
# ENUMS AND DATA CLASSES
# =============================================================================


class BotState(Enum):
    """Bot conversation states"""

    IDLE = "idle"
    CONNECTED = "connected"
    SPEAKING = "speaking"
    LISTENING = "listening"
    PROCESSING = "processing"
    ENDED = "ended"


@dataclass
class ConversationTurn:
    """Single conversation turn record"""

    timestamp: datetime
    speaker: str  # 'human' or 'bot'
    text: str
    duration_ms: float = 0.0


@dataclass
class CallMetrics:
    """Performance metrics for the call"""

    call_started: Optional[datetime] = None
    call_ended: Optional[datetime] = None
    total_turns: int = 0
    avg_stt_latency_ms: float = 0.0
    avg_llm_latency_ms: float = 0.0
    avg_tts_latency_ms: float = 0.0
    interruptions: int = 0


@dataclass
class BotConfig:
    """Configuration for the voice bot"""

    # API Keys
    groq_api_key: str
    deepgram_api_key: str
    gemini_api_key: str = ""  # Google Gemini API key

    # Voice settings
    voice: str = "en-US-AvaNeural"
    speed: float = 1.0
    pitch: float = 1.0

    # Deepgram TTS settings (optional - uses same key as STT)
    deepgram_tts_enabled: bool = True  # Use Deepgram for deepgram-* voices

    # LLM settings
    llm_provider: str = "groq"  # "groq" or "gemini"
    temperature: float = 0.5  # Lower for more focused, consistent responses
    system_prompt: Optional[str] = None
    max_tokens: int = 150  # Limit response length for conversational brevity

    # Behavior
    interrupt_sensitivity: float = 1.0  # 0.0 = hard to interrupt, 1.0 = easy
    vad_silence_ms: int = 250  # Fast VAD for responsive conversation (was 400)

    # Voicemail message to leave when answering machine detected
    vm_message: Optional[str] = None


# =============================================================================
# TTS PROVIDER - Edge TTS
# =============================================================================


class TTSCache:
    """LRU cache for TTS audio to avoid re-synthesizing common phrases."""

    def __init__(self, max_size: int = 100):
        self.max_size = max_size
        self._cache: OrderedDict[str, bytes] = OrderedDict()
        self._hits = 0
        self._misses = 0

    def _make_key(self, text: str, voice: str, rate: float, pitch: float) -> str:
        """Create cache key from TTS parameters."""
        key_str = f"{text}|{voice}|{rate}|{pitch}"
        return hashlib.md5(key_str.encode()).hexdigest()

    def get(self, text: str, voice: str, rate: float, pitch: float) -> Optional[bytes]:
        """Get cached audio if available."""
        key = self._make_key(text, voice, rate, pitch)
        if key in self._cache:
            # Move to end (most recently used)
            self._cache.move_to_end(key)
            self._hits += 1
            log.debug(
                f"TTS cache HIT: '{text[:30]}...' (hits={self._hits}, misses={self._misses})"
            )
            return self._cache[key]
        self._misses += 1
        log.debug(
            f"TTS cache MISS: '{text[:30]}...' (hits={self._hits}, misses={self._misses})"
        )
        return None

    def put(self, text: str, voice: str, rate: float, pitch: float, audio: bytes):
        """Store audio in cache."""
        key = self._make_key(text, voice, rate, pitch)
        if key in self._cache:
            self._cache.move_to_end(key)
        else:
            if len(self._cache) >= self.max_size:
                # Remove oldest (first) item
                self._cache.popitem(last=False)
            self._cache[key] = audio

    def stats(self) -> Dict[str, Any]:
        """Return cache statistics."""
        return {
            "hits": self._hits,
            "misses": self._misses,
            "size": len(self._cache),
            "hit_rate": self._hits / (self._hits + self._misses)
            if (self._hits + self._misses) > 0
            else 0,
        }


class EdgeTTSProvider:
    """Edge TTS via local OpenAI-compatible API.

    OPTIMIZATION: Uses global HTTP client with connection pooling to eliminate
    per-instance connection overhead. First TTS call latency reduced from ~500ms to ~50ms.
    """

    def __init__(self, voice="en-US-AvaNeural", rate=1.0, pitch=1.0):
        self.voice = voice
        self._rate = max(0.5, min(2.0, rate))  # Use passed rate, clamped to valid range
        self._pitch = max(
            0.5, min(2.0, pitch)
        )  # Use passed pitch, clamped to valid range
        self.base_url = "http://localhost:5050"
        # Use global shared cache instead of per-instance cache
        global _tts_cache_global
        if _tts_cache_global is None:
            _tts_cache_global = TTSCache(max_size=200)  # Larger shared cache
        self._cache = _tts_cache_global

    async def _get_client(self) -> "httpx.AsyncClient":
        """Get the global shared HTTP client.

        OPTIMIZATION: Uses global connection pool shared across all VoiceBot instances.
        This eliminates TCP handshake latency for each new call.
        """
        return await get_global_httpx_client()

    async def close(self):
        """No-op: Global client is managed at application level."""
        # Don't close the global client - it's shared across all bots
        pass

    def set_voice(self, voice):
        self.voice = voice

    def set_rate(self, rate):
        self._rate = max(0.5, min(2.0, rate))

    def set_pitch(self, pitch):
        self._pitch = max(0.5, min(2.0, pitch))

    async def _make_tts_request_with_retry(self, input_text: str) -> Optional[bytes]:
        """Make TTS API request with retry logic, timeout, and concurrency control.

        Uses:
        - Semaphore to limit concurrent TTS requests (prevents thundering herd)
        - Tenacity for exponential backoff retries on transient failures
        - Timeout to prevent hanging requests
        """
        import httpx

        @retry(
            stop=stop_after_attempt(TTS_MAX_RETRIES),
            wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
            retry=retry_if_exception_type((httpx.HTTPError, asyncio.TimeoutError)),
            reraise=True,
        )
        async def _request():
            # Acquire semaphore to limit concurrent TTS requests
            semaphore = _get_tts_semaphore()
            async with semaphore:
                client = await self._get_client()
                async with asyncio.timeout(TTS_TIMEOUT):
                    response = await client.post(
                        f"{self.base_url}/v1/audio/speech",
                        json={
                            "model": "tts-1",
                            "input": input_text,
                            "voice": self.voice,
                            "response_format": "mp3",
                            "speed": self._rate,
                        },
                        timeout=TTS_TIMEOUT,
                    )
                    if response.status_code != 200:
                        log.error(f"Edge TTS API error: {response.status_code}")
                        raise httpx.HTTPStatusError(
                            f"TTS API returned {response.status_code}",
                            request=response.request,
                            response=response,
                        )
                    return response.content

        return await _request()

    async def synthesize(self, text):
        """Synthesize text to PCM audio via local API."""
        import httpx

        try:
            # Check cache first
            cached_audio = self._cache.get(text, self.voice, self._rate, self._pitch)
            if cached_audio is not None:
                return cached_audio

            mp3_data = await self._make_tts_request_with_retry(text)
            if not mp3_data:
                log.warning("Edge TTS produced no audio")
                return None

            # Apply pitch adjustment post-synthesis if pitch != 1.0
            if self._pitch != 1.0:
                mp3_data = await self._adjust_pitch_mp3(mp3_data, self._pitch)

            # Run MP3 decode in executor to prevent event loop blocking
            loop = asyncio.get_event_loop()
            pcm_audio = await loop.run_in_executor(
                None, self._mp3_to_pcm_sync, mp3_data
            )

            # Cache the result for future use
            if pcm_audio:
                self._cache.put(text, self.voice, self._rate, self._pitch, pcm_audio)

            return pcm_audio
        except asyncio.TimeoutError:
            log.error(f"Edge TTS timed out after {TTS_TIMEOUT}s (retries exhausted)")
            return None
        except httpx.HTTPError as e:
            log.error(f"Edge TTS HTTP error after {TTS_MAX_RETRIES} retries: {e}")
            return None
        except Exception as e:
            log.error(f"Edge TTS error: {e}")
            return None

    async def _adjust_pitch_mp3(self, mp3_data: bytes, pitch: float) -> bytes:
        """Adjust audio pitch using pydub post-synthesis."""
        import io

        try:
            from pydub import AudioSegment

            audio = AudioSegment.from_mp3(io.BytesIO(mp3_data))
            # Change pitch by adjusting frame rate
            new_frame_rate = int(audio.frame_rate * pitch)
            pitched = audio._spawn(
                audio.raw_data, overrides={"frame_rate": new_frame_rate}
            )
            # Set back to original frame rate - this changes the pitch
            pitched = pitched.set_frame_rate(audio.frame_rate)

            output = io.BytesIO()
            pitched.export(output, format="mp3")
            return output.getvalue()
        except Exception as e:
            log.warning(f"Pitch adjustment failed, returning original audio: {e}")
            return mp3_data

    def get_cache_stats(self) -> Dict[str, Any]:
        """Return TTS cache statistics."""
        return self._cache.stats()

    def _mp3_to_pcm_sync(self, mp3_data: bytes) -> Optional[bytes]:
        """
        Convert MP3 to PCM 8kHz 16-bit mono for telephony.
        Uses pydub (ffmpeg) for high-quality conversion without artifacts.
        """
        try:
            import io
            from pydub import AudioSegment

            # Load MP3 data
            audio = AudioSegment.from_mp3(io.BytesIO(mp3_data))

            # Convert to mono, 8kHz, 16-bit in one step
            # pydub/ffmpeg handles resampling with proper anti-aliasing
            audio = audio.set_channels(1).set_frame_rate(8000).set_sample_width(2)

            # Get raw PCM bytes
            return audio.raw_data
        except Exception as e:
            log.error(f"MP3 conversion error: {e}")
            return None


# =============================================================================
# STT PROVIDER - Deepgram
# =============================================================================


class DeepgramSTTProvider:
    """Deepgram real-time STT with streaming WebSocket and auto-reconnection.

    Features:
    - Automatic reconnection on connection drop with exponential backoff
    - Audio buffering during reconnection to prevent data loss
    - Connection state tracking
    - Configurable retry limits
    - Proper cleanup of old connections before reconnecting
    - Graceful degradation if reconnect fails
    """

    # Reconnection constants
    MAX_RECONNECT_ATTEMPTS = 3  # Max 3 attempts as requested
    INITIAL_BACKOFF_S = 1.0  # Start with 1 second
    MAX_BACKOFF_S = 4.0  # Cap at 4 seconds (1s, 2s, 4s pattern)
    AUDIO_BUFFER_MAX_SIZE = 50  # Max audio chunks to buffer during reconnect

    def __init__(
        self, api_key: str, language: str = "en-US", endpointing_ms: int = 300
    ):
        self.api_key = api_key
        self.language = language
        self.endpointing_ms = endpointing_ms  # Reduced from 600 for faster response
        self.connection = None
        self._on_transcript: Optional[Callable[[str, bool], None]] = None
        self._on_speech_start: Optional[Callable[[], None]] = None

        # Reconnection state
        self._is_connected = False
        self._is_reconnecting = False
        self._reconnect_attempts = 0
        self._audio_buffer: deque = deque(maxlen=self.AUDIO_BUFFER_MAX_SIZE)
        self._reconnect_lock = asyncio.Lock()
        self._should_stay_connected = False  # Track if we should auto-reconnect

    def on_transcript(self, callback: Callable[[str, bool], None]):
        self._on_transcript = callback

    def on_speech_start(self, callback: Callable[[], None]):
        self._on_speech_start = callback

    @property
    def is_connected(self) -> bool:
        """Check if currently connected to Deepgram."""
        return self._is_connected and self.connection is not None

    async def connect(self) -> bool:
        """Connect to Deepgram WebSocket."""
        self._should_stay_connected = True
        return await self._do_connect()

    async def _do_connect(self) -> bool:
        """Internal connect implementation."""
        try:
            from deepgram import (
                DeepgramClient,
                DeepgramClientOptions,
                LiveOptions,
                LiveTranscriptionEvents,
            )

            client = DeepgramClient(
                self.api_key,
                config=DeepgramClientOptions(options={"keepalive": "true"}),
            )

            self.connection = client.listen.asynclive.v("1")

            # Register handlers
            self.connection.on(
                LiveTranscriptionEvents.Transcript, self._handle_transcript
            )
            self.connection.on(
                LiveTranscriptionEvents.SpeechStarted, self._handle_speech_start
            )
            # Register error and close handlers for auto-reconnection
            self.connection.on(LiveTranscriptionEvents.Error, self._handle_error)
            self.connection.on(LiveTranscriptionEvents.Close, self._handle_close)

            options = LiveOptions(
                model="nova-2",
                language=self.language,
                encoding="linear16",
                sample_rate=16000,
                channels=1,
                punctuate=True,
                interim_results=True,
                endpointing=self.endpointing_ms,
            )

            await self.connection.start(options)
            self._is_connected = True
            self._reconnect_attempts = 0  # Reset on successful connect
            log.info("Deepgram STT connected")

            # Flush any buffered audio from reconnection
            await self._flush_audio_buffer()

            return True

        except Exception as e:
            log.error(f"Deepgram connect error: {e}")
            self._is_connected = False
            return False

    async def _handle_error(self, *args, **kwargs):
        """Handle Deepgram WebSocket errors with automatic reconnection."""
        error = args[1] if len(args) > 1 else kwargs.get("error", "Unknown error")
        log.error(f"Deepgram WebSocket error: {error}")
        self._is_connected = False

        # Trigger reconnection if we should stay connected
        if self._should_stay_connected and not self._is_reconnecting:
            log.info("Initiating Deepgram reconnection due to WebSocket error")
            asyncio.create_task(self._handle_deepgram_disconnect())

    async def _handle_close(self, *args, **kwargs):
        """Handle Deepgram WebSocket close with automatic reconnection."""
        close_info = args[1] if len(args) > 1 else kwargs.get("close", {})
        log.warning(f"Deepgram WebSocket closed: {close_info}")
        self._is_connected = False

        # Trigger reconnection if we should stay connected
        if self._should_stay_connected and not self._is_reconnecting:
            log.info("Initiating Deepgram reconnection due to WebSocket close")
            asyncio.create_task(self._handle_deepgram_disconnect())

    async def _handle_deepgram_disconnect(self) -> bool:
        """Handle Deepgram WebSocket disconnect with reconnection.

        This is the main entry point for reconnection logic, providing
        a clean interface that wraps the internal _reconnect method.

        Returns:
            True if reconnection succeeded, False otherwise.
        """
        return await self._reconnect()

    async def _reconnect(self) -> bool:
        """Attempt to reconnect with exponential backoff.

        Returns:
            True if reconnection succeeded, False otherwise.
        """
        async with self._reconnect_lock:
            if self._is_reconnecting or self._is_connected:
                return self._is_connected

            self._is_reconnecting = True

        try:
            while (
                self._should_stay_connected
                and self._reconnect_attempts < self.MAX_RECONNECT_ATTEMPTS
                and not self._is_connected
            ):
                self._reconnect_attempts += 1

                # Calculate backoff: 1s, 2s, 4s (exponential with base 2)
                backoff_s = min(
                    self.INITIAL_BACKOFF_S * (2 ** (self._reconnect_attempts - 1)),
                    self.MAX_BACKOFF_S,
                )

                log.warning(
                    f"Deepgram disconnected, reconnecting in {backoff_s:.0f}s "
                    f"(attempt {self._reconnect_attempts}/{self.MAX_RECONNECT_ATTEMPTS})"
                )

                await asyncio.sleep(backoff_s)

                if not self._should_stay_connected:
                    break

                # Clean up old connection before reconnecting
                await self._cleanup_old_connection()

                # Attempt reconnection
                try:
                    success = await self._do_connect()
                    if success:
                        log.info(
                            f"Deepgram reconnected successfully after "
                            f"{self._reconnect_attempts} attempt(s)"
                        )
                        return True
                except Exception as e:
                    log.error(f"Deepgram reconnect attempt failed: {e}")

            # All retries exhausted
            if not self._is_connected and self._should_stay_connected:
                log.error(
                    f"Deepgram reconnect failed after {self.MAX_RECONNECT_ATTEMPTS} "
                    f"retries - STT will be unavailable for this call"
                )
            return False

        finally:
            self._is_reconnecting = False

    async def _cleanup_old_connection(self):
        """Clean up old WebSocket connection before reconnecting."""
        if self.connection:
            try:
                log.debug("Cleaning up old Deepgram connection before reconnect")
                await self.connection.finish()
            except Exception as e:
                log.debug(f"Error cleaning up old Deepgram connection: {e}")
            finally:
                self.connection = None

    async def _flush_audio_buffer(self):
        """Send any buffered audio after reconnection."""
        if not self._audio_buffer:
            return

        buffered_count = len(self._audio_buffer)
        log.info(f"Flushing {buffered_count} buffered audio chunks")

        while self._audio_buffer and self._is_connected:
            audio = self._audio_buffer.popleft()
            try:
                await self.connection.send(audio)
            except Exception as e:
                log.error(f"Error flushing buffered audio: {e}")
                break

    async def disconnect(self):
        """Close Deepgram connection."""
        self._should_stay_connected = False  # Prevent auto-reconnect
        self._is_connected = False

        if self.connection:
            try:
                await self.connection.finish()
            except:
                pass
            self.connection = None

        # Clear audio buffer
        self._audio_buffer.clear()
        log.info("Deepgram STT disconnected")

    async def send_audio(self, audio: bytes):
        """Send audio to Deepgram with reconnection handling.

        Handles WebSocket disconnects gracefully by:
        1. Buffering audio during reconnection
        2. Triggering automatic reconnection on send failures
        3. Logging errors without crashing
        """
        # If reconnecting, buffer the audio
        if self._is_reconnecting or not self._is_connected:
            if len(self._audio_buffer) < self.AUDIO_BUFFER_MAX_SIZE:
                self._audio_buffer.append(audio)
            else:
                log.debug("Audio buffer full, dropping oldest chunk")
            # Trigger reconnect if not already in progress
            if not self._is_reconnecting and self._should_stay_connected:
                asyncio.create_task(self._handle_deepgram_disconnect())
            return

        if self.connection:
            try:
                await self.connection.send(audio)
            except WebSocketConnectionClosed as e:
                # WebSocket connection closed - trigger reconnection
                log.warning(f"Deepgram WebSocket connection closed during send: {e}")
                self._is_connected = False
                # Buffer this audio chunk and trigger reconnect
                if len(self._audio_buffer) < self.AUDIO_BUFFER_MAX_SIZE:
                    self._audio_buffer.append(audio)
                if self._should_stay_connected and not self._is_reconnecting:
                    asyncio.create_task(self._handle_deepgram_disconnect())
            except Exception as e:
                log.error(f"Deepgram send error: {e}")
                self._is_connected = False
                # Buffer this audio chunk and trigger reconnect
                if len(self._audio_buffer) < self.AUDIO_BUFFER_MAX_SIZE:
                    self._audio_buffer.append(audio)
                if self._should_stay_connected and not self._is_reconnecting:
                    asyncio.create_task(self._handle_deepgram_disconnect())

    async def _handle_transcript(self, *args, **kwargs):
        """Handle transcript from Deepgram."""
        try:
            result = args[1] if len(args) > 1 else kwargs.get("result")
            if not result:
                return

            transcript = result.channel.alternatives[0].transcript
            if not transcript:
                return

            # Use is_final OR speech_final - either indicates end of utterance
            # speech_final = true when silence detected after speech
            # is_final = true for final transcript of an utterance
            is_final = result.is_final or getattr(result, "speech_final", False)

            if self._on_transcript:
                self._on_transcript(transcript, is_final)

        except Exception as e:
            log.error(f"Transcript handler error: {e}")

    async def _handle_speech_start(self, *args, **kwargs):
        """Handle speech start detection."""
        if self._on_speech_start:
            self._on_speech_start()


# =============================================================================
# LLM PROVIDER - Groq
# =============================================================================


class GroqLLMProvider:
    """Groq LLM for fast inference."""

    MODELS = {
        "llama-3.3-70b": "llama-3.3-70b-versatile",
        "llama-3.1-8b": "llama-3.1-8b-instant",
        "qwen-32b": "qwen/qwen3-32b",
        "llama-4-scout": "meta-llama/llama-4-scout-17b-16e-instruct",
    }

    def __init__(
        self,
        api_key: str,
        model: str = "llama-4-scout",
        temperature: float = 0.5,
        max_tokens: int = 150,
    ):
        from groq import AsyncGroq

        self.client = AsyncGroq(api_key=api_key)
        self.model = self.MODELS.get(model, model)
        self.temperature = temperature
        self.max_tokens = max_tokens  # Limit response length for conversational brevity
        self.system_prompt = ""
        self.history: List[Dict[str, str]] = []
        self.max_history = 10
        self._max_history_tokens = MAX_LLM_HISTORY_TOKENS

    def set_system_prompt(self, prompt: str):
        self.system_prompt = prompt

    def set_temperature(self, temp: float):
        self.temperature = max(0.0, min(1.0, temp))

    def clear_history(self):
        self.history = []

    async def close(self):
        """Close the Groq client and release resources."""
        if hasattr(self.client, "close"):
            await self.client.close()
        elif hasattr(self.client, "aclose"):
            await self.client.aclose()
        log.debug("Groq LLM client closed")

    def _trim_history_by_tokens(self):
        """Trim history based on estimated token count (4 chars ≈ 1 token)."""
        total_chars = sum(len(msg["content"]) for msg in self.history)
        estimated_tokens = total_chars // CHARS_PER_TOKEN

        while estimated_tokens > self._max_history_tokens and len(self.history) > 2:
            # Remove oldest pair (user + assistant)
            removed = self.history[:2]
            self.history = self.history[2:]
            removed_chars = sum(len(msg["content"]) for msg in removed)
            estimated_tokens -= removed_chars // CHARS_PER_TOKEN
            log.debug(
                f"Token-aware trim: removed oldest pair, "
                f"~{removed_chars // CHARS_PER_TOKEN} tokens, "
                f"remaining ~{estimated_tokens} tokens"
            )

    async def get_response(self, user_message: str) -> str:
        """Get complete response from LLM."""
        full_response = ""
        async for chunk in self.get_response_stream(user_message):
            full_response += chunk
        return full_response

    async def get_response_stream(self, user_message: str) -> AsyncGenerator[str, None]:
        """Stream response from LLM."""
        self.history.append({"role": "user", "content": user_message})

        # Trim history if it exceeds max_history messages
        if len(self.history) > self.max_history * 2:
            old_len = len(self.history)
            self.history = self.history[-self.max_history * 2 :]
            log.debug(
                f"Trimmed LLM history from {old_len} to {len(self.history)} messages"
            )

        # Token-aware trimming: estimate tokens and trim if exceeds limit
        self._trim_history_by_tokens()

        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.history[-self.max_history * 2 :])

        try:
            stream = await self.client.chat.completions.create(
                messages=messages,
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=True,
            )

            full_response = ""
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    text = chunk.choices[0].delta.content
                    full_response += text
                    yield text

            self.history.append({"role": "assistant", "content": full_response})

        except Exception as e:
            log.error(f"LLM error: {e}")
            yield "Sorry, I had trouble processing that."


# =============================================================================
# LLM PROVIDER - Google Gemini
# =============================================================================


class GeminiLLMProvider:
    """Google Gemini LLM provider for conversational AI."""

    MODELS = {
        "gemini-2.0-flash": "gemini-2.0-flash",
        "gemini-2.0-flash-lite": "gemini-2.0-flash-lite",
        "gemini-1.5-flash": "gemini-1.5-flash",
        "gemini-1.5-pro": "gemini-1.5-pro",
    }

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash-lite",
        temperature: float = 0.5,
        max_tokens: int = 150,
    ):
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        self.model_name = self.MODELS.get(model, model)
        self.model = genai.GenerativeModel(self.model_name)
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.system_prompt = ""
        self.history: List[Dict[str, str]] = []
        self.max_history = 10
        self._max_history_tokens = MAX_LLM_HISTORY_TOKENS

        log.info(f"Gemini LLM initialized: model={self.model_name}")

    def set_system_prompt(self, prompt: str):
        self.system_prompt = prompt

    def set_temperature(self, temp: float):
        self.temperature = max(0.0, min(1.0, temp))

    def clear_history(self):
        self.history = []

    async def close(self):
        """Close the Gemini client (no-op, stateless)."""
        log.debug("Gemini LLM client closed")

    def _trim_history_by_tokens(self):
        """Trim history based on estimated token count (4 chars ≈ 1 token)."""
        total_chars = sum(len(msg["content"]) for msg in self.history)
        estimated_tokens = total_chars // CHARS_PER_TOKEN

        while estimated_tokens > self._max_history_tokens and len(self.history) > 2:
            removed = self.history[:2]
            self.history = self.history[2:]
            removed_chars = sum(len(msg["content"]) for msg in removed)
            estimated_tokens -= removed_chars // CHARS_PER_TOKEN

    async def get_response(self, user_message: str) -> str:
        """Get complete response from Gemini."""
        full_response = ""
        async for chunk in self.get_response_stream(user_message):
            full_response += chunk
        return full_response

    async def get_response_stream(self, user_message: str) -> AsyncGenerator[str, None]:
        """Stream response from Gemini."""
        self.history.append({"role": "user", "content": user_message})

        # Trim history if needed
        if len(self.history) > self.max_history * 2:
            self.history = self.history[-self.max_history * 2 :]
        self._trim_history_by_tokens()

        # Build the prompt with system instruction and history
        # Gemini uses a different format - combine system prompt with conversation
        conversation_text = f"System Instructions: {self.system_prompt}\n\n"
        for msg in self.history[-self.max_history * 2 :]:
            role = "User" if msg["role"] == "user" else "Assistant"
            conversation_text += f"{role}: {msg['content']}\n"
        conversation_text += "Assistant:"

        try:
            # Use generate_content_async for async streaming
            response = await self.model.generate_content_async(
                conversation_text,
                generation_config={
                    "temperature": self.temperature,
                    "max_output_tokens": self.max_tokens,
                },
                stream=True,
            )

            full_response = ""
            async for chunk in response:
                if chunk.text:
                    full_response += chunk.text
                    yield chunk.text

            self.history.append({"role": "assistant", "content": full_response})

        except Exception as e:
            log.error(f"Gemini LLM error: {e}")
            yield "Sorry, I had trouble processing that."


# =============================================================================
# VOICE BOT - Main Orchestrator
# =============================================================================


class VoiceBot:
    """
    Production voice bot with modular STT, LLM, and TTS.

    Features:
    - Edge TTS with adjustable voice/speed/pitch
    - Deepgram Nova-2 streaming STT
    - Groq LLM for fast responses
    - Sentence-by-sentence TTS streaming for low latency
    - Interrupt handling with configurable sensitivity
    """

    def __init__(
        self,
        bot_id: str,
        config: BotConfig,
        on_state_change: Optional[Callable[[BotState], None]] = None,
        on_audio_output: Optional[Callable[[bytes], None]] = None,
        on_clear_buffer: Optional[Callable[[], Any]] = None,
    ):
        self.bot_id = bot_id
        self.config = config
        self.state = BotState.IDLE

        # Callbacks
        self.on_state_change = on_state_change
        self.on_audio_output = on_audio_output
        self.on_clear_buffer = (
            on_clear_buffer  # Clears SignalWire audio buffer on interrupt
        )

        # Check if using Grok Voice (use Grok LLM instead of Groq/Gemini)
        self.use_grok_llm = config.voice.startswith("grok-voice-")

        # Initialize TTS provider (Edge TTS or Deepgram based on voice selection)
        self.tts = self._create_tts_provider(config)

        self.stt = DeepgramSTTProvider(
            api_key=config.deepgram_api_key,
            endpointing_ms=config.vad_silence_ms,
        )

        # Initialize LLM provider based on config
        self.llm = self._create_llm_provider(config)

        # Set system prompt
        if config.system_prompt:
            self.llm.set_system_prompt(config.system_prompt)
        else:
            self.llm.set_system_prompt(self._default_prompt())

        # State
        self.metrics = CallMetrics()
        # Use deque with maxlen for automatic eviction of old conversation turns
        self.conversation: deque[ConversationTurn] = deque(
            maxlen=MAX_CONVERSATION_TURNS
        )
        self.is_speaking = False
        self.speech_interrupted = False
        self.speaking_start_time = 0.0

        # GEMINI FIX: Atomic lock for state changes to prevent race conditions
        # Protects against interrupt happening exactly when _respond finishes
        self.state_lock = asyncio.Lock()

        # GEMINI FIX: Lock for conversation history to prevent race conditions
        # Protects against concurrent appends corrupting history
        self.history_lock = asyncio.Lock()

        # Interrupt sensitivity -> grace period
        # 0.0 = 3.0s grace, 1.0 = 0.5s grace
        self.interrupt_grace_period = (
            0.15  # Very short grace period for easy interrupts (was 0.3)
        )

        # Task tracking to prevent fire-and-forget issues
        self._response_task: Optional[asyncio.Task] = None

        # SMS tracking - phone number and whether app link was sent
        self.caller_phone: Optional[str] = None
        self.caller_name: str = "there"
        self.app_link_sent: bool = False
        # Track qualification answers for SMS trigger
        self.got_dollar_amount: bool = False
        self.got_purpose: bool = False

        # Live agent takeover flag
        self.takeover_active: bool = False

        # Hangup control - LLM can request to end the call
        self.should_hangup: bool = False
        self.on_hangup: Optional[Callable[[], None]] = None

        # No-speech timeout - hang up if no human speech detected for too long
        self.last_speech_time: float = time.time()  # Track last human speech
        self.no_speech_timeout_seconds: int = 60  # Hang up after 60s of no speech
        self._no_speech_timeout_task: Optional[asyncio.Task] = None

        log.info("voice_bot_initialized", bot_id=bot_id, voice=config.voice)

    def _create_tts_provider(self, config: BotConfig):
        """Create the appropriate TTS provider based on voice selection.

        Deepgram voices start with 'deepgram-' prefix (e.g., 'deepgram-Asteria').
        Edge TTS voices start with language code (e.g., 'en-US-AvaNeural').
        """
        voice = config.voice

        if voice.startswith("deepgram-"):
            # Extract Deepgram voice name (remove 'deepgram-' prefix)
            deepgram_voice = voice[9:]  # Remove 'deepgram-' prefix

            if not config.deepgram_api_key:
                log.warning(
                    f"Deepgram voice '{voice}' requested but no API key provided. Falling back to Edge TTS."
                )
                return EdgeTTSProvider(
                    voice="en-US-AvaNeural",
                    rate=config.speed,
                    pitch=config.pitch,
                )

            # Lazy load Deepgram TTS provider
            DeepgramTTSProvider, DEEPGRAM_VOICES = _get_deepgram_tts_class()

            log.info(f"Using Deepgram TTS with voice: {deepgram_voice}")
            return DeepgramTTSProvider(
                api_key=config.deepgram_api_key,
                voice=deepgram_voice,
                rate=config.speed,
            )
        else:
            # Default to Edge TTS
            return EdgeTTSProvider(
                voice=voice,
                rate=config.speed,
                pitch=config.pitch,
            )

    def _create_llm_provider(self, config: BotConfig):
        """Create the appropriate LLM provider based on config.

        Supports:
        - groq: Groq LLM (Llama models) - fast inference
        - gemini: Google Gemini - multimodal capabilities
        - grok: xAI Grok LLM (selected automatically when grok-voice-* is chosen)
        """
        
        # If Grok Voice is selected, use Grok LLM
        if self.use_grok_llm:
            from core.llm.grok_llm import GrokLLMProvider
            log.info("Using Grok LLM provider (Grok Voice mode)")
            return GrokLLMProvider(
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        
        provider = config.llm_provider.lower() if config.llm_provider else "groq"

        if provider == "gemini":
            if not config.gemini_api_key:
                log.warning(
                    "Gemini LLM requested but no API key provided. Falling back to Groq."
                )
                return GroqLLMProvider(
                    api_key=config.groq_api_key,
                    temperature=config.temperature,
                )

            log.info("Using Gemini LLM provider")
            return GeminiLLMProvider(
                api_key=config.gemini_api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        else:
            # Default to Groq
            log.info("Using Groq LLM provider")
            return GroqLLMProvider(
                api_key=config.groq_api_key,
                temperature=config.temperature,
            )

    def _default_prompt(self) -> str:
        return """You are a friendly AI phone assistant. Keep responses brief and conversational.
- Use short sentences suitable for phone calls
- Be helpful and professional
- If you don't understand, ask for clarification"""

    def set_caller_info(self, phone: str, name: str = "there"):
        """Set caller phone number and name for SMS functionality."""
        self.caller_phone = phone
        self.caller_name = name
        # Bind caller context for all subsequent logs from this bot
        bind_context(bot_id=self.bot_id, caller_phone=phone, caller_name=name)
        log.info("caller_info_set", phone=phone, name=name)

    def _contains_dollar_amount(self, text: str) -> bool:
        """Check if text contains a dollar amount or money reference."""
        # Check regex pattern
        if DOLLAR_AMOUNT_PATTERN.search(text):
            return True
        # Also check for common money phrases
        money_phrases = [
            "i need",
            "looking for",
            "want",
            "could use",
            "around",
            "about",
            "maybe",
            "probably",
            "at least",
            "up to",
        ]
        text_lower = text.lower()
        has_money_context = any(phrase in text_lower for phrase in money_phrases)
        has_number = bool(re.search(r"\d+", text))
        return has_money_context and has_number

    def _contains_purpose(self, text: str) -> bool:
        """Check if text contains a purpose/use for the funding."""
        purpose_keywords = [
            "payroll",
            "inventory",
            "equipment",
            "expansion",
            "marketing",
            "advertising",
            "renovate",
            "renovation",
            "hire",
            "hiring",
            "buy",
            "purchase",
            "pay off",
            "debt",
            "bills",
            "taxes",
            "cash flow",
            "working capital",
            "grow",
            "growth",
            "new location",
            "supplies",
            "materials",
            "vehicle",
            "truck",
            "machine",
            "repair",
            "upgrade",
            "invest",
            "opportunity",
            "project",
            "build",
            "construction",
        ]
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in purpose_keywords)

    def _is_voicemail_greeting(self, transcript: str) -> bool:
        """Detect if the transcript sounds like a voicemail/answering machine greeting."""
        voicemail_phrases = [
            # Standard voicemail phrases
            "leave a message",
            "leave your message",
            "leave me a message",
            "leave us a message",
            "record your message",
            "after the tone",
            "after the beep",
            "at the tone",
            "at the beep",
            "please leave",
            "not available",
            "not here right now",
            "can't come to the phone",
            "cannot come to the phone",
            "can't take your call",
            "cannot take your call",
            "unable to take your call",
            "away from the phone",
            "stepped away",
            "out of the office",
            "currently unavailable",
            "voicemail",
            "voice mail",
            "mailbox",
            "press 1 to leave",
            "press one to leave",
            # Business hours messages
            "business hours",
            "office hours",
            "we are closed",
            "we're closed",
            "call back during",
            "call back between",
            # Generic answering machine
            "answering machine",
            "no one is available",
            "no one available",
            "all representatives",
            "all agents are busy",
            "your call is important",
            "please hold",
            "remain on the line",
            "wait for the next available",
        ]
        text_lower = transcript.lower()
        return any(phrase in text_lower for phrase in voicemail_phrases)

    def _should_hangup_call(self, bot_response: str) -> bool:
        """Check if the bot response indicates the call should end."""
        hangup_patterns = [
            "[hangup]",
            "[end_call]",
            "[disconnect]",
            "[[ hang up]]",
            "[[hang up]]",
            "[[ hangup]]",
            "[[hangup]]",
            "<hangup>",
            "<end_call>",
            "goodbye",
            "have a great day",
            "have a good day",
            "take care",
            "talk soon",
            "talk to you later",
            "thanks for your time",
            "thank you for your time",
            "i'll let you go",
            "i will let you go",
        ]
        response_lower = bot_response.lower()
        return any(pattern in response_lower for pattern in hangup_patterns)

    def request_hangup(self):
        """Request to hang up the call. Can be called by LLM or externally."""
        log.info(f"Bot {self.bot_id}: Hangup requested")
        self.should_hangup = True
        if self.on_hangup:
            self.on_hangup()

    async def _leave_voicemail(self):
        """Leave voicemail message and hang up when answering machine detected."""
        vm_message = self.config.vm_message

        if vm_message:
            log.info(
                f"Bot {self.bot_id}: Leaving voicemail message: '{vm_message[:50]}...'"
            )
            # Speak the voicemail message
            await self._speak(vm_message)
            # Wait a moment for audio to finish
            await asyncio.sleep(0.5)
        else:
            log.info(f"Bot {self.bot_id}: No voicemail message configured, hanging up")

        # Hang up after leaving message (or immediately if no message)
        self.request_hangup()

    async def _send_application_link(self):
        """Send application link via SMS if not already sent."""
        if self.app_link_sent or not self.caller_phone:
            return

        try:
            from utils.sms import send_application_link

            result = await send_application_link(self.caller_phone, self.caller_name)
            if result.get("success"):
                self.app_link_sent = True
                log.info(
                    f"Bot {self.bot_id}: Application link sent to {self.caller_phone}"
                )
            else:
                log.error(
                    f"Bot {self.bot_id}: Failed to send SMS: {result.get('error')}"
                )
        except Exception as e:
            log.error(f"Bot {self.bot_id}: SMS error: {e}")

    def _set_state(self, new_state: BotState):
        """Update bot state and notify callback."""
        old_state = self.state
        self.state = new_state
        log.info(
            "bot_state_changed",
            bot_id=self.bot_id,
            old_state=old_state.value,
            new_state=new_state.value,
        )
        if self.on_state_change:
            self.on_state_change(new_state)

    async def start(
        self, initial_greeting: str = None, pre_synthesized_audio: bytes = None
    ) -> bool:
        """Start the bot and connect STT.

        LATENCY OPTIMIZATION: Runs STT connection and greeting synthesis in PARALLEL.
        - STT WebSocket connection: ~300-500ms
        - TTS greeting synthesis: ~200-400ms
        - Running in parallel: max(STT, TTS) instead of STT + TTS

        Args:
            initial_greeting: Text to speak as greeting
            pre_synthesized_audio: Pre-synthesized mulaw audio (skips TTS entirely)
        """
        start_time = time.time()
        self._set_state(BotState.CONNECTED)
        self.metrics.call_started = datetime.now()

        # Set up STT callbacks BEFORE connecting
        self.stt.on_transcript(self._handle_transcript)
        self.stt.on_speech_start(self._handle_speech_start)

        # PARALLEL OPTIMIZATION: Run STT connection and greeting synthesis simultaneously
        greeting_audio = None

        if pre_synthesized_audio:
            # Use pre-cached audio - instant playback!
            log.info(
                f"Bot {self.bot_id}: Using pre-synthesized greeting ({len(pre_synthesized_audio)} bytes)"
            )
            stt_connected = await self.stt.connect()
            greeting_audio = pre_synthesized_audio
        elif initial_greeting:
            # Synthesize greeting IN PARALLEL with STT connection
            async def synthesize_greeting():
                audio = await self.tts.synthesize(initial_greeting)
                if audio:
                    return audioop.lin2ulaw(audio, 2)  # Convert to mulaw
                return None

            # Run both in parallel - critical for <500ms latency
            stt_task = asyncio.create_task(self.stt.connect())
            tts_task = asyncio.create_task(synthesize_greeting())

            stt_connected, greeting_audio = await asyncio.gather(stt_task, tts_task)

            parallel_time = (time.time() - start_time) * 1000
            log.info(
                f"Bot {self.bot_id}: Parallel init completed in {parallel_time:.0f}ms"
            )
        else:
            # No greeting specified - just connect STT
            stt_connected = await self.stt.connect()

        if not stt_connected:
            log.error("Failed to connect STT")
            return False

        # Play consent disclaimer if configured (disabled for now)
        if CONSENT_DISCLAIMER:
            await self._speak(CONSENT_DISCLAIMER)

        # Send greeting audio IMMEDIATELY - no synthesis wait!
        if greeting_audio and self.on_audio_output:
            self._set_state(BotState.SPEAKING)
            self.is_speaking = True
            self.speaking_start_time = time.time()

            # Send in chunks to allow interrupt detection
            for j in range(0, len(greeting_audio), INTERRUPT_CHECK_CHUNK_SIZE):
                if self.speech_interrupted:
                    break
                chunk = greeting_audio[j : j + INTERRUPT_CHECK_CHUNK_SIZE]
                self.on_audio_output(chunk)
                await asyncio.sleep(0)

            self.is_speaking = False
            self._set_state(BotState.LISTENING)

            # Record greeting in conversation
            if initial_greeting:
                self.conversation.append(
                    ConversationTurn(
                        timestamp=datetime.now(),
                        speaker="bot",
                        text=initial_greeting,
                    )
                )
        elif initial_greeting and not greeting_audio:
            # Fallback: TTS failed, try again
            await self._speak(initial_greeting)
        elif not initial_greeting:
            # Generate greeting using LLM (slower path)
            greeting = await self.llm.get_response(
                "Generate a brief, natural greeting to start the call. Keep it under 2 sentences."
            )
            await self._speak(greeting)

        total_time = (time.time() - start_time) * 1000
        log.info(f"Bot {self.bot_id}: start() completed in {total_time:.0f}ms")

        # Start no-speech timeout monitoring task
        self.last_speech_time = time.time()
        self._no_speech_timeout_task = asyncio.create_task(
            self._monitor_no_speech_timeout()
        )

        return True

    async def _monitor_no_speech_timeout(self):
        """Monitor for no human speech and hang up if timeout exceeded."""
        while self.state not in (BotState.ENDED,):
            await asyncio.sleep(10)  # Check every 10 seconds

            if self.state == BotState.ENDED:
                break

            time_since_speech = time.time() - self.last_speech_time
            if time_since_speech >= self.no_speech_timeout_seconds:
                log.warning(
                    f"Bot {self.bot_id}: No speech detected for {time_since_speech:.0f}s, "
                    f"triggering hangup (timeout={self.no_speech_timeout_seconds}s)"
                )
                self.request_hangup()
                break

    async def stop(self):
        """Stop the bot and cleanup."""
        self._set_state(BotState.ENDED)
        self.metrics.call_ended = datetime.now()

        # Cancel no-speech timeout task
        if self._no_speech_timeout_task and not self._no_speech_timeout_task.done():
            self._no_speech_timeout_task.cancel()
            try:
                await self._no_speech_timeout_task
            except asyncio.CancelledError:
                pass
            self._no_speech_timeout_task = None

        # Cancel pending response task to prevent orphaned coroutines
        if self._response_task and not self._response_task.done():
            self._response_task.cancel()
            try:
                await self._response_task
            except asyncio.CancelledError:
                log.debug(f"Bot {self.bot_id}: cancelled pending response task")
            except Exception as e:
                log.error(f"Bot {self.bot_id}: error cancelling response task: {e}")
            self._response_task = None

        await self.stt.disconnect()

        # Close TTS HTTP client to release connections
        await self.tts.close()

        # Close Groq LLM client to release resources
        await self.llm.close()

        log.info(
            "voice_bot_stopped",
            bot_id=self.bot_id,
            total_turns=self.metrics.total_turns,
            interruptions=self.metrics.interruptions,
        )
        # Clear context at end of call
        clear_context()

    async def process_audio(self, audio: bytes):
        """Process incoming audio from caller.

        IMPORTANT: Always send audio to Deepgram for interrupt detection.
        Previously muted during TTS which broke interrupts completely.
        """
        if self.state == BotState.ENDED:
            return

        # Resample 8kHz mulaw to 16kHz linear for Deepgram
        try:
            # Convert mulaw to linear PCM
            linear = audioop.ulaw2lin(audio, 2)
            # Resample 8kHz to 16kHz
            linear_16k = audioop.ratecv(linear, 2, 1, 8000, 16000, None)[0]
            await self.stt.send_audio(linear_16k)
        except Exception as e:
            log.error(f"Audio processing error: {e}")

    def _handle_speech_start(self):
        """Handle speech start - potential interrupt.

        NOTE: We no longer interrupt on speech_start alone.
        Interrupt requires 2+ words in transcript to prevent false triggers.
        This callback is kept for logging/debugging purposes only.
        """
        if not self.is_speaking:
            return

        # Check grace period (echo protection)
        time_since_speaking = time.time() - self.speaking_start_time
        if time_since_speaking < self.interrupt_grace_period:
            log.debug(
                "speech_ignored_grace_period",
                bot_id=self.bot_id,
                time_since_speaking=round(time_since_speaking, 2),
            )
            return

        # Log speech detection but DON'T interrupt yet
        # Wait for transcript with 2+ words to confirm real interrupt
        log.debug(
            "speech_detected_waiting_for_words",
            bot_id=self.bot_id,
            time_since_speaking=round(time_since_speaking, 2),
        )

    def _handle_transcript(self, transcript: str, is_final: bool):
        """Handle transcript from STT."""
        if not transcript.strip():
            return

        # Reset no-speech timeout - human is speaking
        self.last_speech_time = time.time()

        log.info(
            "stt_transcript",
            bot_id=self.bot_id,
            transcript=transcript,
            is_final=is_final,
        )

        # Check for interrupt while speaking
        # Requires 2+ words to prevent false triggers from noise/echo
        word_count = len(transcript.split())
        if self.is_speaking and word_count >= 2:
            time_since_speaking = time.time() - self.speaking_start_time
            if time_since_speaking >= self.interrupt_grace_period:
                self.metrics.interruptions += 1
                log.info(
                    f"Interrupt detected ({word_count} words, final={is_final}): '{transcript}'"
                )
                # Use async interrupt handler to clear buffers
                asyncio.create_task(self._handle_interrupt())

        # Process final transcripts
        if is_final:
            # Check for voicemail/answering machine - leave message and hang up
            if self._is_voicemail_greeting(transcript):
                log.warning(
                    f"Bot {self.bot_id}: Voicemail detected in transcript: '{transcript[:100]}...'"
                )
                # Leave voicemail message if configured, then hang up
                asyncio.create_task(self._leave_voicemail())
                return

            # Track qualification answers for SMS trigger
            if self._contains_dollar_amount(transcript):
                self.got_dollar_amount = True
                log.info(f"Bot {self.bot_id}: Dollar amount detected in '{transcript}'")

            if self._contains_purpose(transcript):
                self.got_purpose = True
                log.info(f"Bot {self.bot_id}: Purpose detected in '{transcript}'")

            # Send application link only after BOTH dollar amount AND purpose are mentioned
            if not self.app_link_sent and self.got_dollar_amount and self.got_purpose:
                log.info(
                    f"Bot {self.bot_id}: Both amount and purpose confirmed - sending app link"
                )
                asyncio.create_task(self._send_application_link())

            self.conversation.append(
                ConversationTurn(
                    timestamp=datetime.now(),
                    speaker="human",
                    text=transcript,
                )
            )

            # Cancel any existing response task to prevent overlapping responses
            if self._response_task and not self._response_task.done():
                log.info(
                    f"Bot {self.bot_id}: cancelling previous response for new input"
                )
                self._response_task.cancel()
                # Don't await here - let it cancel in background

            # Generate response with proper task tracking
            self._response_task = asyncio.create_task(self._respond(transcript))
            self._response_task.add_done_callback(self._on_response_task_done)

    def _on_response_task_done(self, task: asyncio.Task):
        """Callback to handle response task completion and log any exceptions."""
        try:
            exc = task.exception()
            if exc is not None:
                log.error(
                    f"Bot {self.bot_id}: response task failed with exception: {exc}"
                )
        except asyncio.CancelledError:
            log.debug(f"Bot {self.bot_id}: response task was cancelled")
        except asyncio.InvalidStateError:
            # Task not done yet - shouldn't happen in done callback
            pass

    async def _respond(self, user_message: str):
        """Generate and speak response to user message with streaming TTS.

        Critical latency optimization: Stream LLM response sentence-by-sentence
        and start TTS on FIRST complete sentence, don't wait for full response.
        This achieves <400ms time-to-first-audio.
        """
        # GEMINI FIX: Use atomic lock for state changes
        async with self.state_lock:
            self._set_state(BotState.PROCESSING)
            self.speech_interrupted = False
            # CRITICAL FIX: Set speaking flag so interrupts are detected
            self.is_speaking = True
            self.speaking_start_time = time.time()

        start_time = time.time()
        first_sentence_time = None
        sentence_buffer = ""
        full_response = ""
        sentences_spoken = 0

        # Regex pattern to detect sentence boundaries
        sentence_end_pattern = re.compile(r"[.!?](?:\s|$)")

        try:
            # Stream LLM response and speak sentence-by-sentence
            async for chunk in self.llm.get_response_stream(user_message):
                if self.speech_interrupted:
                    log.info("Interrupted during LLM streaming, stopping")
                    break

                sentence_buffer += chunk
                full_response += chunk

                # Check for complete sentences in buffer
                while True:
                    match = sentence_end_pattern.search(sentence_buffer)
                    if not match:
                        break

                    # Extract complete sentence
                    sentence_end = match.end()
                    sentence = sentence_buffer[:sentence_end].strip()
                    sentence_buffer = sentence_buffer[sentence_end:].strip()

                    if sentence:
                        # Log time to first sentence (critical metric for latency)
                        if first_sentence_time is None:
                            first_sentence_time = (time.time() - start_time) * 1000
                            log.info(
                                f"LLM first sentence ({first_sentence_time:.0f}ms): {sentence[:50]}..."
                            )

                        # Speak sentence immediately (don't wait for full response)
                        await self._speak_sentence(sentence)
                        sentences_spoken += 1

                        if self.speech_interrupted:
                            break

            # Speak any remaining text in buffer (incomplete sentence at end)
            if sentence_buffer.strip() and not self.speech_interrupted:
                await self._speak_sentence(sentence_buffer.strip())
                sentences_spoken += 1

            total_latency = (time.time() - start_time) * 1000
            log.info(
                f"LLM response complete ({total_latency:.0f}ms total, {sentences_spoken} sentences): {full_response[:50]}..."
            )

            self.metrics.total_turns += 1

            # Record full response in conversation
            if full_response:
                self.conversation.append(
                    ConversationTurn(
                        timestamp=datetime.now(),
                        speaker="bot",
                        text=full_response,
                    )
                )

                # Check if the bot wants to hang up the call
                if self._should_hangup_call(full_response):
                    log.info(f"Bot {self.bot_id}: Hangup pattern detected in response")
                    self.request_hangup()

        except Exception as e:
            log.error(f"Response error: {e}")
            await self._speak("Sorry, I had trouble with that.")
        finally:
            # GEMINI FIX: Atomic reset to prevent race condition
            # Without lock, interrupt could happen exactly here and get overwritten
            async with self.state_lock:
                self.is_speaking = False
                if self.state != BotState.ENDED:
                    self._set_state(BotState.LISTENING)

    async def _handle_interrupt(self):
        """Handle speech interruption - stop audio and clear buffers."""
        # GEMINI FIX: Check for zombie state
        if self.state == BotState.ENDED:
            return

        log.info(f"Bot {self.bot_id}: Handling interrupt, clearing buffers")

        async with self.state_lock:
            self.is_speaking = False
            self.speech_interrupted = True

        # Clear SignalWire audio buffer immediately (fire and forget)
        if self.on_clear_buffer:
            asyncio.create_task(self._safe_clear_buffer())

        async with self.state_lock:
            if self.state != BotState.ENDED:
                self._set_state(BotState.LISTENING)

    async def _safe_clear_buffer(self):
        """Safely call the clear buffer callback."""
        try:
            if asyncio.iscoroutinefunction(self.on_clear_buffer):
                await self.on_clear_buffer()
            else:
                self.on_clear_buffer()
        except Exception as e:
            log.error(f"Error clearing buffer: {e}")

    async def _speak_sentence(self, sentence: str):
        """Speak a single sentence using TTS (internal helper for streaming).

        This is used by _respond() for streaming TTS. Does not set state or
        record to conversation - caller is responsible for that.
        """
        if not sentence.strip() or self.speech_interrupted:
            return

        # Synthesize sentence
        tts_start = time.time()
        audio = await self.tts.synthesize(sentence)
        tts_latency = (time.time() - tts_start) * 1000

        if audio and self.on_audio_output:
            log.info(f"TTS sentence ({tts_latency:.0f}ms): {sentence[:40]}...")

            # Convert PCM to mulaw for SignalWire
            mulaw = audioop.lin2ulaw(audio, 2)

            # Send audio in chunks to allow interrupt detection
            for j in range(0, len(mulaw), INTERRUPT_CHECK_CHUNK_SIZE):
                if self.speech_interrupted:
                    log.info("Interrupted mid-sentence")
                    break
                chunk = mulaw[j : j + INTERRUPT_CHECK_CHUNK_SIZE]
                self.on_audio_output(chunk)
                await asyncio.sleep(0)

    def _sanitize_tts_input(self, text: str) -> str:
        """Sanitize text for TTS to prevent audio artifacts and injection.

        Removes control characters and normalizes whitespace that could
        cause TTS engines to produce static or unexpected audio.
        """
        # Remove control characters (0x00-0x1F except newline/tab)
        sanitized = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
        # Normalize multiple spaces/newlines
        sanitized = re.sub(r"\s+", " ", sanitized)
        # Remove any SSML-like tags that could confuse TTS
        sanitized = re.sub(r"<[^>]+>", "", sanitized)
        return sanitized.strip()

    async def _speak(self, text: str, record_conversation: bool = True):
        """Speak text using TTS with sentence streaming."""
        self._set_state(BotState.SPEAKING)
        self.is_speaking = True
        self.speaking_start_time = time.time()
        self.speech_interrupted = False

        try:
            # Sanitize input to prevent TTS artifacts
            text = self._sanitize_tts_input(text)

            # Split into sentences for streaming
            sentences = re.split(r"(?<=[.!?])\s+", text)

            for i, sentence in enumerate(sentences):
                if not sentence.strip():
                    continue

                if self.speech_interrupted:
                    log.info("TTS interrupted, stopping")
                    break

                # Sanitize each sentence as well
                sentence = self._sanitize_tts_input(sentence)
                if not sentence:
                    continue

                # Synthesize sentence
                tts_start = time.time()
                audio = await self.tts.synthesize(sentence)
                tts_latency = (time.time() - tts_start) * 1000

                if audio and self.on_audio_output:
                    log.info(
                        f"TTS sentence {i + 1}/{len(sentences)} ({tts_latency:.0f}ms): {sentence[:40]}..."
                    )

                    # Convert PCM to mulaw for SignalWire
                    mulaw = audioop.lin2ulaw(audio, 2)

                    # Send audio in chunks to allow interrupt detection.
                    # Use INTERRUPT_CHECK_CHUNK_SIZE (500ms) for good balance between
                    # responsive interrupts and minimal async overhead.
                    # CRITICAL: Use asyncio.sleep(0) to yield without blocking.
                    # Do NOT use asyncio.sleep(0.05) - this adds 50ms per chunk,
                    # causing playback to take 1.5x the actual audio duration!
                    for j in range(0, len(mulaw), INTERRUPT_CHECK_CHUNK_SIZE):
                        if self.speech_interrupted:
                            log.info("Interrupted mid-sentence")
                            break
                        chunk = mulaw[j : j + INTERRUPT_CHECK_CHUNK_SIZE]
                        self.on_audio_output(chunk)
                        # Yield to event loop to check for interrupts - no real delay!
                        await asyncio.sleep(0)

            # Record in conversation (but not for streaming responses - handled by _respond)
            if record_conversation:
                self.conversation.append(
                    ConversationTurn(
                        timestamp=datetime.now(),
                        speaker="bot",
                        text=text,
                    )
                )

        except Exception as e:
            log.error(f"TTS error: {e}")
        finally:
            self.is_speaking = False
            if self.state != BotState.ENDED:
                self._set_state(BotState.LISTENING)

    def apply_settings(self, settings: Dict[str, Any]):
        """Apply agent settings dynamically.

        Note: Switching between TTS providers (Edge <-> Gemini) at runtime
        requires re-creating the bot. This method only updates voice within
        the same provider.
        """
        if "voice_model" in settings:
            voice = settings["voice_model"]
            if voice.startswith("en-US-"):
                # Edge TTS voice
                self.tts.set_voice(voice)
                log.info(f"Voice set to: {voice}")
            elif voice.startswith("deepgram-"):
                # Deepgram voice - set the voice name without prefix
                deepgram_voice = voice[9:]  # Remove 'deepgram-' prefix
                self.tts.set_voice(deepgram_voice)
                log.info(f"Deepgram voice set to: {deepgram_voice}")

        if "speed" in settings:
            self.tts.set_rate(settings["speed"])

        if "pitch" in settings:
            self.tts.set_pitch(settings["pitch"])

        if "temperature" in settings:
            self.llm.set_temperature(settings["temperature"])

        if "interrupt_sensitivity" in settings:
            sens = settings["interrupt_sensitivity"]
            self.interrupt_grace_period = 3.0 - (sens * 2.5)
            log.info(f"Interrupt grace period: {self.interrupt_grace_period:.2f}s")

        if "prompt" in settings and settings["prompt"]:
            self.llm.set_system_prompt(settings["prompt"])


# =============================================================================
# FACTORY FUNCTION
# =============================================================================


async def create_voice_bot(
    bot_id: str,
    groq_api_key: str,
    deepgram_api_key: str,
    system_prompt: Optional[str] = None,
    on_state_change: Optional[Callable[[BotState], None]] = None,
    on_audio_output: Optional[Callable[[bytes], None]] = None,
    agent_settings: Optional[Dict[str, Any]] = None,
) -> VoiceBot:
    """
    Factory function to create a configured VoiceBot.

    Args:
        bot_id: Unique identifier for the bot
        groq_api_key: Groq API key for LLM
        deepgram_api_key: Deepgram API key for STT (also used for Deepgram TTS)
        system_prompt: Optional custom system prompt
        on_state_change: Callback for state changes
        on_audio_output: Callback to send audio to caller
        agent_settings: Optional agent settings dict

    Returns:
        Configured VoiceBot instance
    """
    # Build config
    config = BotConfig(
        groq_api_key=groq_api_key,
        deepgram_api_key=deepgram_api_key,
        system_prompt=system_prompt,
    )

    # Apply agent settings to config
    if agent_settings:
        voice = agent_settings.get("voice_model")
        if voice and isinstance(voice, str):
            # Support Edge TTS (en-US-*) and Deepgram (deepgram-*) voices
            if voice.startswith("en-US-") or voice.startswith("deepgram-"):
                config.voice = voice
                log.info(f"Applied voice: {voice}")

        speed = agent_settings.get("speed")
        if speed is not None:
            config.speed = float(speed)
            log.info(f"Applied speed: {speed}")

        pitch = agent_settings.get("pitch")
        if pitch is not None:
            config.pitch = float(pitch)
            log.info(f"Applied pitch: {pitch}")

        temp = agent_settings.get("temperature")
        if temp is not None:
            config.temperature = float(temp)
            log.info(f"Applied temperature: {temp}")

        interrupt = agent_settings.get("interrupt_sensitivity")
        if interrupt is not None:
            config.interrupt_sensitivity = float(interrupt)
            log.info(f"Applied interrupt_sensitivity: {interrupt}")

        prompt = agent_settings.get("prompt")
        if prompt:
            config.system_prompt = prompt

        # LLM provider selection (groq or gemini)
        llm_provider = agent_settings.get("llm_provider")
        if llm_provider:
            config.llm_provider = llm_provider.lower()
            log.info(f"Applied llm_provider: {config.llm_provider}")

        # If using Gemini, get the API key from environment
        if config.llm_provider == "gemini":
            import os

            gemini_key = os.getenv("GEMINI_API_KEY", "")
            if gemini_key:
                config.gemini_api_key = gemini_key
                log.info("Using Gemini LLM provider")
            else:
                log.warning(
                    "Gemini provider selected but GEMINI_API_KEY not set, falling back to Groq"
                )
                config.llm_provider = "groq"

        # Voicemail message from agent settings
        vm_message = agent_settings.get("vm_message")
        if vm_message:
            config.vm_message = vm_message
            log.info(f"Applied vm_message: '{vm_message[:50]}...'")

    # Create bot
    bot = VoiceBot(
        bot_id=bot_id,
        config=config,
        on_state_change=on_state_change,
        on_audio_output=on_audio_output,
    )

    return bot


# =============================================================================
# PRE-CACHING UTILITIES
# =============================================================================


async def precache_agent_greetings(agents: List[Dict[str, Any]]) -> int:
    """Pre-cache greetings for multiple agents at server startup.

    Call this during server startup to pre-synthesize greetings for all active agents.
    This eliminates TTS latency (~200-400ms) on the first call.

    Args:
        agents: List of agent dicts with 'id', 'prompt', 'voice_model' keys

    Returns:
        Number of greetings successfully cached
    """
    import re

    cached = 0
    tasks = []

    for agent in agents:
        agent_id = str(agent.get("id", "unknown"))
        prompt = agent.get("prompt", "")
        voice = agent.get("voice_model", "en-US-AvaNeural")

        if not voice.startswith("en-US-"):
            voice = "en-US-AvaNeural"

        # Extract greeting using regex (same logic as media_stream.py)
        greeting = None
        patterns = [
            r'^GREETING:\s*["\']([^"\']+)["\']',
            r'GREETING:\s*["\']([^"\']+)["\']',
        ]
        for pattern in patterns:
            matches = list(re.finditer(pattern, prompt, re.IGNORECASE | re.MULTILINE))
            if matches:
                greeting = matches[-1].group(1).strip()
                break

        if greeting:
            # Create task for parallel synthesis
            tasks.append(presyntheisize_greeting(greeting, voice, agent_id))
            log.info(
                f"Queued greeting pre-cache for agent {agent_id}: {greeting[:40]}..."
            )

    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        cached = sum(
            1 for r in results if r is not None and not isinstance(r, Exception)
        )
        log.info(f"Pre-cached {cached}/{len(tasks)} agent greetings")

    return cached


async def warmup_all_connections() -> Dict[str, bool]:
    """Warm up all external service connections.

    Call this at server startup to eliminate cold-start latency.
    Returns status dict for each service.
    """
    results = {}

    # 1. HTTP client pool
    try:
        await get_global_httpx_client()
        results["http_pool"] = True
        log.info("HTTP connection pool warmed")
    except Exception as e:
        results["http_pool"] = False
        log.error(f"HTTP pool warmup failed: {e}")

    # 2. TTS service
    try:
        await prewarm_tts_connection()
        results["tts"] = True
    except Exception as e:
        results["tts"] = False
        log.error(f"TTS warmup failed: {e}")

    return results
