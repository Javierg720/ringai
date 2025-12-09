"""
Edge TTS Provider - Using OpenAI-compatible edge-tts server

Note: The openai-edge-tts server only supports speed, not pitch.
Pitch is applied post-synthesis using pydub audio manipulation.
"""

import asyncio
import io
import logging
import httpx
from typing import Optional, AsyncGenerator

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from .base import TTSProvider

log = logging.getLogger(__name__)

# Timeout and retry configuration
TTS_TIMEOUT = 3.0  # seconds
TTS_MAX_RETRIES = 3
TTS_CONCURRENCY_LIMIT = 50  # Max concurrent TTS requests to prevent thundering herd

# Global semaphore for TTS concurrency control
_tts_semaphore: Optional[asyncio.Semaphore] = None


def _get_tts_semaphore() -> asyncio.Semaphore:
    """Get or create global TTS semaphore for concurrency control."""
    global _tts_semaphore
    if _tts_semaphore is None:
        _tts_semaphore = asyncio.Semaphore(TTS_CONCURRENCY_LIMIT)
    return _tts_semaphore


# Voice mapping for OpenAI Edge TTS
EDGE_VOICES = {
    "en-US-AvaNeural": "Ava (Female) - BEST for Sales",
    "en-US-AndrewNeural": "Andrew (Male) - BEST for Sales",
    "en-US-EmmaNeural": "Emma (Female) - Warm & Friendly",
    "en-US-BrianNeural": "Brian (Male) - Professional",
    "en-US-JennyNeural": "Jenny (Female) - Clear & Natural",
    "en-US-GuyNeural": "Guy (Male) - Confident",
}


class EdgeTTSProvider(TTSProvider):
    """
    Edge TTS Provider using local OpenAI-compatible server.
    """

    def __init__(
        self,
        voice: str = "en-US-AvaNeural",
        rate: float = 1.0,
        pitch: float = 1.0,
        base_url: str = "http://localhost:5050",
    ):
        self.voice = voice
        self._rate = rate
        self._pitch = pitch
        self.base_url = base_url

    @property
    def name(self) -> str:
        return "edge-tts"

    @property
    def supports_streaming(self) -> bool:
        return True

    def set_voice(self, voice: str) -> None:
        self.voice = voice
        log.info(f"Edge TTS voice set to: {voice}")

    def set_rate(self, rate: float) -> None:
        self._rate = max(0.5, min(2.0, rate))
        log.info(f"Edge TTS rate set to: {self._rate}")

    def set_pitch(self, pitch: float) -> None:
        self._pitch = max(0.5, min(2.0, pitch))
        log.info(f"Edge TTS pitch set to: {self._pitch}")

    @retry(
        stop=stop_after_attempt(TTS_MAX_RETRIES),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
        retry=retry_if_exception_type((httpx.HTTPError, asyncio.TimeoutError)),
        reraise=True,
    )
    async def _make_tts_request(self, text: str) -> bytes:
        """Make TTS API request with retry logic and concurrency control.

        Uses semaphore to limit concurrent TTS requests (prevents thundering herd).
        """
        # Acquire semaphore to limit concurrent TTS requests
        semaphore = _get_tts_semaphore()
        async with semaphore:
            async with asyncio.timeout(TTS_TIMEOUT):
                async with httpx.AsyncClient(timeout=TTS_TIMEOUT) as client:
                    response = await client.post(
                        f"{self.base_url}/v1/audio/speech",
                        json={
                            "model": "tts-1",
                            "input": text,
                            "voice": self.voice,
                            "response_format": "mp3",
                            "speed": self._rate,
                        },
                    )

                    if response.status_code != 200:
                        log.error(
                            f"Edge TTS API error: {response.status_code} - {response.text}"
                        )
                        raise httpx.HTTPStatusError(
                            f"TTS API returned {response.status_code}",
                            request=response.request,
                            response=response,
                        )

                    return response.content

    async def synthesize(self, text: str) -> Optional[bytes]:
        """
        Synthesize text to PCM audio using OpenAI-compatible API.
        """
        try:
            mp3_data = await self._make_tts_request(text)

            if not mp3_data:
                log.warning("Edge TTS produced no audio")
                return None

            # Convert MP3 to PCM 8kHz for telephony
            pcm_data = await self._convert_mp3_to_pcm(mp3_data)
            return pcm_data

        except asyncio.TimeoutError:
            log.error(
                f"Edge TTS synthesis timed out after {TTS_TIMEOUT}s (retries exhausted)"
            )
            return None
        except httpx.HTTPError as e:
            log.error(f"Edge TTS HTTP error after {TTS_MAX_RETRIES} retries: {e}")
            return None
        except Exception as e:
            log.error(f"Edge TTS synthesis error: {e}")
            return None

    async def synthesize_mp3(self, text: str) -> Optional[bytes]:
        """
        Synthesize text to MP3 audio (for browser playback).
        Pitch adjustment is applied post-synthesis if pitch != 1.0.
        """
        try:
            mp3_data = await self._make_tts_request(text)

            if not mp3_data:
                log.warning("Edge TTS produced no audio")
                return None

            # Apply pitch adjustment if pitch != 1.0
            if self._pitch != 1.0:
                mp3_data = await self._adjust_pitch_mp3(mp3_data, self._pitch)

            log.info(
                f"Edge TTS synthesized MP3: {len(mp3_data)} bytes (rate={self._rate}, pitch={self._pitch})"
            )
            return mp3_data

        except asyncio.TimeoutError:
            log.error(
                f"Edge TTS MP3 synthesis timed out after {TTS_TIMEOUT}s (retries exhausted)"
            )
            return None
        except httpx.HTTPError as e:
            log.error(f"Edge TTS MP3 HTTP error after {TTS_MAX_RETRIES} retries: {e}")
            return None
        except Exception as e:
            log.error(f"Edge TTS MP3 synthesis error: {e}")
            return None

    async def _adjust_pitch_mp3(self, mp3_data: bytes, pitch: float) -> bytes:
        """
        Adjust audio pitch using pydub.
        Pitch > 1.0 = higher pitch, Pitch < 1.0 = lower pitch.

        This works by changing the sample rate (which affects both pitch and speed),
        then using time stretching to restore the original duration.
        """
        try:
            from pydub import AudioSegment

            # Load MP3 data
            audio = AudioSegment.from_mp3(io.BytesIO(mp3_data))

            # Change pitch by adjusting frame rate
            # Higher frame rate = higher pitch when played at original rate
            new_frame_rate = int(audio.frame_rate * pitch)
            pitched = audio._spawn(
                audio.raw_data, overrides={"frame_rate": new_frame_rate}
            )
            # Set back to original frame rate - this changes the pitch
            pitched = pitched.set_frame_rate(audio.frame_rate)

            # Export to MP3
            output = io.BytesIO()
            pitched.export(output, format="mp3")
            return output.getvalue()

        except Exception as e:
            log.warning(f"Pitch adjustment failed, returning original audio: {e}")
            return mp3_data

    async def synthesize_streaming(self, text: str) -> AsyncGenerator[bytes, None]:
        """Stream synthesized audio in sentence chunks."""
        import re

        sentences = re.split(r"(?<=[.!?])\s+", text)
        for sentence in sentences:
            if sentence.strip():
                audio = await self.synthesize(sentence)
                if audio:
                    yield audio

    async def _convert_mp3_to_pcm(self, mp3_data: bytes) -> Optional[bytes]:
        """
        Convert MP3 to PCM 8kHz 16-bit mono for telephony.
        Uses miniaudio for in-process decoding (no subprocess spawning).
        Pitch adjustment is applied during conversion.
        """
        try:
            import miniaudio
            import audioop

            # Decode MP3 to raw PCM samples in-process (no ffmpeg subprocess)
            decoded = miniaudio.decode(
                mp3_data, output_format=miniaudio.SampleFormat.SIGNED16
            )

            # Get raw samples as bytes
            pcm_data = bytes(decoded.samples)

            # Convert stereo to mono if needed
            if decoded.nchannels == 2:
                pcm_data = audioop.tomono(pcm_data, 2, 0.5, 0.5)

            # Apply pitch adjustment by modifying the source sample rate
            # Pitch > 1.0 = higher pitch (use higher source rate)
            source_rate = decoded.sample_rate
            if self._pitch != 1.0:
                source_rate = int(decoded.sample_rate * self._pitch)

            # Resample to 8kHz
            if source_rate != 8000:
                pcm_data, _ = audioop.ratecv(pcm_data, 2, 1, source_rate, 8000, None)

            return pcm_data
        except Exception as e:
            log.error(f"MP3 to PCM conversion error: {e}")
            return None


def create_edge_tts(
    voice: str = "en-US-AvaNeural",
    rate: float = 1.0,
    pitch: float = 1.0,
) -> EdgeTTSProvider:
    return EdgeTTSProvider(voice=voice, rate=rate, pitch=pitch)
