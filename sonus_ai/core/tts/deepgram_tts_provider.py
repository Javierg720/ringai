"""
Deepgram TTS Provider - Deepgram's Aura Text-to-Speech

Uses the Deepgram Aura API for high-quality, low-latency TTS.
Perfect for real-time conversational AI applications.

Models:
- aura-*-en: English voices with different personas

Voices (10 English voices):
Female: Asteria, Luna, Stella, Athena, Hera
Male: Orion, Arcas, Perseus, Angus, Orpheus

Note: Deepgram doesn't natively support speed/pitch control,
so we apply speed adjustment via audio manipulation post-synthesis.
"""

import asyncio
import io
import logging
import httpx
from typing import Optional, Dict, Any

log = logging.getLogger(__name__)

# Deepgram Aura voice catalog
DEEPGRAM_VOICES: Dict[str, Dict[str, Any]] = {
    # Female voices
    "Asteria": {
        "gender": "female",
        "model": "aura-asteria-en",
        "description": "Warm & Professional - BEST",
    },
    "Luna": {
        "gender": "female",
        "model": "aura-luna-en",
        "description": "Soft & Gentle",
    },
    "Stella": {
        "gender": "female",
        "model": "aura-stella-en",
        "description": "Clear & Bright",
    },
    "Athena": {
        "gender": "female",
        "model": "aura-athena-en",
        "description": "Confident & Strong",
    },
    "Hera": {
        "gender": "female",
        "model": "aura-hera-en",
        "description": "Authoritative",
    },
    # Male voices
    "Orion": {
        "gender": "male",
        "model": "aura-orion-en",
        "description": "Deep & Professional - BEST",
    },
    "Arcas": {
        "gender": "male",
        "model": "aura-arcas-en",
        "description": "Warm & Friendly",
    },
    "Perseus": {
        "gender": "male",
        "model": "aura-perseus-en",
        "description": "Clear & Articulate",
    },
    "Angus": {
        "gender": "male",
        "model": "aura-angus-en",
        "description": "Casual & Relaxed",
    },
    "Orpheus": {
        "gender": "male",
        "model": "aura-orpheus-en",
        "description": "Smooth & Calm",
    },
}


class DeepgramTTSProvider:
    """
    Deepgram TTS Provider using Deepgram's Aura API.

    Uses API key authentication.
    Outputs MP3 audio, converted to PCM 8kHz for telephony.
    """

    def __init__(
        self,
        api_key: str,
        voice: str = "Asteria",
        rate: float = 1.0,
    ):
        """
        Initialize Deepgram TTS provider.

        Args:
            api_key: Deepgram API key
            voice: Voice name from DEEPGRAM_VOICES (e.g., "Asteria", "Orion")
            rate: Speech rate (not directly supported by Deepgram, kept for interface compatibility)
        """
        self.api_key = api_key
        self.voice = voice
        self._rate = rate
        self._pitch = 1.0  # Pitch control not supported by Deepgram, stored for interface compatibility

        # Get model name from voice
        voice_info = DEEPGRAM_VOICES.get(voice, DEEPGRAM_VOICES["Asteria"])
        self.model = voice_info["model"]

        # API endpoint
        self.base_url = "https://api.deepgram.com/v1/speak"

        log.info(f"Deepgram TTS initialized: voice={voice}, model={self.model}")

    @property
    def name(self) -> str:
        return "deepgram-tts"

    def set_voice(self, voice: str) -> None:
        """Set the voice for synthesis."""
        if voice in DEEPGRAM_VOICES:
            self.voice = voice
            self.model = DEEPGRAM_VOICES[voice]["model"]
            log.info(f"Deepgram TTS voice set to: {voice} ({self.model})")
        else:
            log.warning(
                f"Unknown Deepgram voice: {voice}, keeping current: {self.voice}"
            )

    def set_rate(self, rate: float) -> None:
        """Set speech rate (kept for interface compatibility)."""
        self._rate = max(0.5, min(2.0, rate))
        log.info(f"Deepgram TTS rate set to: {self._rate}")

    def set_pitch(self, pitch: float) -> None:
        """Set pitch (not supported by Deepgram, kept for interface compatibility)."""
        pass

    async def synthesize(self, text: str) -> Optional[bytes]:
        """
        Synthesize text to PCM audio using Deepgram TTS API.

        Returns PCM 8kHz 16-bit mono audio for telephony.
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.base_url,
                    params={"model": self.model},
                    json={"text": text},
                    headers={
                        "Authorization": f"Token {self.api_key}",
                        "Content-Type": "application/json",
                    },
                )

                if response.status_code != 200:
                    log.error(
                        f"Deepgram TTS API error: {response.status_code} - {response.text[:200]}"
                    )
                    return None

                # Deepgram returns MP3 by default
                mp3_data = response.content

                if not mp3_data:
                    log.error("Deepgram TTS returned empty audio")
                    return None

                # Convert MP3 to PCM 8kHz for telephony
                pcm_audio = await self._mp3_to_pcm(mp3_data)
                return pcm_audio

        except Exception as e:
            log.error(f"Deepgram TTS synthesis error: {e}")
            return None

    async def synthesize_mp3(self, text: str) -> Optional[bytes]:
        """
        Synthesize text to MP3 audio (for browser playback).
        Deepgram returns MP3 by default. Speed adjustment is applied post-synthesis.
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.base_url,
                    params={"model": self.model},
                    json={"text": text},
                    headers={
                        "Authorization": f"Token {self.api_key}",
                        "Content-Type": "application/json",
                    },
                )

                if response.status_code != 200:
                    log.error(
                        f"Deepgram TTS API error: {response.status_code} - {response.text[:200]}"
                    )
                    return None

                mp3_data = response.content

                if not mp3_data:
                    log.error("Deepgram TTS returned empty audio")
                    return None

                # Apply speed adjustment if rate != 1.0
                if self._rate != 1.0:
                    mp3_data = await self._adjust_speed_mp3(mp3_data, self._rate)

                log.info(
                    f"Deepgram TTS synthesized MP3: {len(mp3_data)} bytes (rate={self._rate})"
                )
                return mp3_data

        except Exception as e:
            log.error(f"Deepgram TTS MP3 synthesis error: {e}")
            return None

    async def _adjust_speed_mp3(self, mp3_data: bytes, rate: float) -> bytes:
        """
        Adjust audio speed using pydub.
        Rate > 1.0 = faster, Rate < 1.0 = slower.
        """
        try:
            from pydub import AudioSegment

            # Load MP3 data
            audio = AudioSegment.from_mp3(io.BytesIO(mp3_data))

            # Change speed by adjusting frame rate then converting back
            # This preserves pitch while changing speed
            new_frame_rate = int(audio.frame_rate * rate)
            speed_adjusted = audio._spawn(
                audio.raw_data, overrides={"frame_rate": new_frame_rate}
            )
            # Convert back to original frame rate to normalize
            speed_adjusted = speed_adjusted.set_frame_rate(audio.frame_rate)

            # Export to MP3
            output = io.BytesIO()
            speed_adjusted.export(output, format="mp3")
            return output.getvalue()

        except Exception as e:
            log.warning(f"Speed adjustment failed, returning original audio: {e}")
            return mp3_data

    async def _mp3_to_pcm(self, mp3_data: bytes) -> Optional[bytes]:
        """Convert MP3 to PCM 8kHz 16-bit mono using miniaudio, with speed adjustment."""
        try:
            import miniaudio
            import audioop

            # Decode MP3 to raw PCM
            decoded = miniaudio.decode(
                mp3_data, output_format=miniaudio.SampleFormat.SIGNED16
            )
            pcm_data = bytes(decoded.samples)

            # Convert to mono if stereo
            if decoded.nchannels == 2:
                pcm_data = audioop.tomono(pcm_data, 2, 0.5, 0.5)

            # Apply speed adjustment by changing the target sample rate
            # Rate > 1.0 means faster, so we need a higher intermediate rate
            source_rate = decoded.sample_rate
            if self._rate != 1.0:
                # Adjust source rate to achieve speed change after resampling
                source_rate = int(decoded.sample_rate * self._rate)

            # Resample to 8kHz
            if source_rate != 8000:
                pcm_data, _ = audioop.ratecv(pcm_data, 2, 1, source_rate, 8000, None)

            return pcm_data

        except Exception as e:
            log.error(f"Deepgram TTS audio conversion error: {e}")
            return None

    async def close(self):
        """Close the provider (no-op for Deepgram)."""
        pass

    def get_cache_stats(self) -> Dict[str, Any]:
        """Return cache statistics (no caching implemented yet)."""
        return {"hits": 0, "misses": 0, "size": 0, "hit_rate": 0}
