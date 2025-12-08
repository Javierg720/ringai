"""
Gemini TTS Provider - Google's Gemini 2.5 Text-to-Speech

Uses the Vertex AI / Gemini API for high-quality, controllable TTS.
Supports style prompts, multiple voices, and streaming synthesis.

Models:
- gemini-2.5-flash-tts: Low latency, cost-efficient (default)
- gemini-2.5-flash-lite-preview-tts: Even lower latency (preview)
- gemini-2.5-pro-tts: Highest quality, multi-speaker support

Voices (30 total):
Female: Achernar, Aoede, Autonoe, Callirrhoe, Despina, Erinome, Gacrux,
        Kore, Laomedeia, Leda, Pulcherrima, Sulafat, Vindemiatrix, Zephyr
Male: Achird, Algenib, Algieba, Alnilam, Charon, Enceladus, Fenrir,
      Iapetus, Orus, Puck, Rasalgethi, Sadachbia, Sadaltager, Schedar,
      Umbriel, Zubenelgenubi
"""

import asyncio
import base64
import logging
import httpx
from typing import Optional, AsyncGenerator, Dict, Any

from .base import TTSProvider

log = logging.getLogger(__name__)

# Gemini TTS voice catalog
GEMINI_VOICES: Dict[str, Dict[str, Any]] = {
    # Female voices
    "Kore": {"gender": "female", "description": "Clear & Natural - BEST for Sales"},
    "Aoede": {"gender": "female", "description": "Warm & Friendly"},
    "Achernar": {"gender": "female", "description": "Professional"},
    "Autonoe": {"gender": "female", "description": "Confident"},
    "Callirrhoe": {"gender": "female", "description": "Conversational"},
    "Despina": {"gender": "female", "description": "Energetic"},
    "Erinome": {"gender": "female", "description": "Calm"},
    "Gacrux": {"gender": "female", "description": "Authoritative"},
    "Laomedeia": {"gender": "female", "description": "Soft"},
    "Leda": {"gender": "female", "description": "Bright"},
    "Pulcherrima": {"gender": "female", "description": "Elegant"},
    "Sulafat": {"gender": "female", "description": "Soothing"},
    "Vindemiatrix": {"gender": "female", "description": "Articulate"},
    "Zephyr": {"gender": "female", "description": "Gentle"},
    # Male voices
    "Charon": {"gender": "male", "description": "Deep & Professional - BEST for Sales"},
    "Achird": {"gender": "male", "description": "Warm"},
    "Algenib": {"gender": "male", "description": "Clear"},
    "Algieba": {"gender": "male", "description": "Confident"},
    "Alnilam": {"gender": "male", "description": "Strong"},
    "Enceladus": {"gender": "male", "description": "Friendly"},
    "Fenrir": {"gender": "male", "description": "Bold"},
    "Iapetus": {"gender": "male", "description": "Calm"},
    "Orus": {"gender": "male", "description": "Energetic"},
    "Puck": {"gender": "male", "description": "Playful"},
    "Rasalgethi": {"gender": "male", "description": "Authoritative"},
    "Sadachbia": {"gender": "male", "description": "Soft"},
    "Sadaltager": {"gender": "male", "description": "Steady"},
    "Schedar": {"gender": "male", "description": "Rich"},
    "Umbriel": {"gender": "male", "description": "Mellow"},
    "Zubenelgenubi": {"gender": "male", "description": "Deep"},
}

# Available models
GEMINI_TTS_MODELS = {
    "flash": "gemini-2.5-flash-tts",
    "flash-lite": "gemini-2.5-flash-lite-preview-tts",
    "pro": "gemini-2.5-pro-tts",
}


class GeminiTTSProvider(TTSProvider):
    """
    Gemini TTS Provider using Google's Vertex AI API.

    Uses API key authentication for simplicity.
    Outputs LINEAR16 (PCM) audio at 24kHz, then resamples to 8kHz for telephony.
    """

    def __init__(
        self,
        api_key: str,
        voice: str = "Kore",
        model: str = "flash",
        language_code: str = "en-US",
        style_prompt: str = "",
        rate: float = 1.0,
    ):
        """
        Initialize Gemini TTS provider.

        Args:
            api_key: Google API key with Gemini TTS access
            voice: Voice name (e.g., "Kore", "Charon")
            model: Model variant ("flash", "flash-lite", "pro")
            language_code: BCP-47 language code (e.g., "en-US")
            style_prompt: Style instruction for delivery (e.g., "Speak in a friendly tone")
            rate: Speech rate multiplier (0.5-2.0)
        """
        self.api_key = api_key
        self.voice = voice
        self.model = GEMINI_TTS_MODELS.get(model, GEMINI_TTS_MODELS["flash"])
        self.language_code = language_code
        self.style_prompt = style_prompt
        self._rate = max(0.5, min(2.0, rate))

        # API endpoint - using Generative Language API with API key
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

        log.info(f"Gemini TTS initialized: voice={voice}, model={self.model}")

    @property
    def name(self) -> str:
        return "gemini-tts"

    @property
    def supports_streaming(self) -> bool:
        return True

    def set_voice(self, voice: str) -> None:
        """Set the voice for synthesis."""
        if voice in GEMINI_VOICES:
            self.voice = voice
            log.info(f"Gemini TTS voice set to: {voice}")
        else:
            log.warning(f"Unknown Gemini voice: {voice}, keeping current: {self.voice}")

    def set_rate(self, rate: float) -> None:
        """Set speech rate (0.5-2.0)."""
        self._rate = max(0.5, min(2.0, rate))
        log.info(f"Gemini TTS rate set to: {self._rate}")

    def set_pitch(self, pitch: float) -> None:
        """Set pitch (not directly supported, included for interface compatibility)."""
        # Gemini TTS doesn't have direct pitch control
        # Can be approximated through style prompts
        pass

    def set_style_prompt(self, prompt: str) -> None:
        """Set the style prompt for delivery control."""
        self.style_prompt = prompt
        log.info(f"Gemini TTS style prompt set: {prompt[:50]}...")

    async def synthesize(self, text: str) -> Optional[bytes]:
        """
        Synthesize text to PCM audio using Gemini TTS API.

        Returns PCM 8kHz 16-bit mono audio for telephony.
        """
        try:
            # Build the content with optional style prompt
            if self.style_prompt:
                content = f"{self.style_prompt}: {text}"
            else:
                content = text

            # Gemini API request payload
            payload = {
                "contents": [{"role": "user", "parts": [{"text": content}]}],
                "generationConfig": {
                    "speechConfig": {
                        "languageCode": self.language_code,
                        "voiceConfig": {
                            "prebuiltVoiceConfig": {"voiceName": self.voice}
                        },
                    }
                },
            }

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/{self.model}:generateContent",
                    params={"key": self.api_key},
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )

                if response.status_code != 200:
                    log.error(
                        f"Gemini TTS API error: {response.status_code} - {response.text}"
                    )
                    return None

                data = response.json()

                # Extract audio from response
                # Response format: candidates[0].content.parts[0].inlineData.data (base64)
                try:
                    audio_b64 = data["candidates"][0]["content"]["parts"][0][
                        "inlineData"
                    ]["data"]
                    audio_data = base64.b64decode(audio_b64)
                except (KeyError, IndexError) as e:
                    log.error(f"Failed to extract audio from Gemini response: {e}")
                    log.debug(f"Response: {data}")
                    return None

                if not audio_data:
                    log.warning("Gemini TTS produced no audio")
                    return None

                # Gemini outputs 24kHz 16-bit PCM, resample to 8kHz for telephony
                pcm_8k = await self._resample_to_8k(audio_data)
                return pcm_8k

        except Exception as e:
            log.error(f"Gemini TTS synthesis error: {e}")
            return None

    async def synthesize_mp3(self, text: str) -> Optional[bytes]:
        """
        Synthesize text to MP3 audio (for browser playback).

        Note: Gemini TTS outputs PCM, so we convert to MP3.
        """
        try:
            pcm_data = await self._synthesize_raw(text)
            if not pcm_data:
                return None

            # Convert PCM to MP3 using ffmpeg
            mp3_data = await self._pcm_to_mp3(pcm_data)
            return mp3_data

        except Exception as e:
            log.error(f"Gemini TTS MP3 synthesis error: {e}")
            return None

    async def _synthesize_raw(self, text: str) -> Optional[bytes]:
        """
        Synthesize and return raw 24kHz PCM audio (before resampling).
        """
        try:
            if self.style_prompt:
                content = f"{self.style_prompt}: {text}"
            else:
                content = text

            payload = {
                "contents": [{"role": "user", "parts": [{"text": content}]}],
                "generationConfig": {
                    "speechConfig": {
                        "languageCode": self.language_code,
                        "voiceConfig": {
                            "prebuiltVoiceConfig": {"voiceName": self.voice}
                        },
                    }
                },
            }

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/{self.model}:generateContent",
                    params={"key": self.api_key},
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )

                if response.status_code != 200:
                    log.error(f"Gemini TTS API error: {response.status_code}")
                    return None

                data = response.json()

                try:
                    audio_b64 = data["candidates"][0]["content"]["parts"][0][
                        "inlineData"
                    ]["data"]
                    return base64.b64decode(audio_b64)
                except (KeyError, IndexError):
                    return None

        except Exception as e:
            log.error(f"Gemini TTS raw synthesis error: {e}")
            return None

    async def synthesize_streaming(self, text: str) -> AsyncGenerator[bytes, None]:
        """
        Stream synthesized audio in sentence chunks.

        Note: Gemini supports true streaming, but for compatibility we use
        sentence-by-sentence synthesis like Edge TTS.
        """
        import re

        sentences = re.split(r"(?<=[.!?])\s+", text)
        for sentence in sentences:
            if sentence.strip():
                audio = await self.synthesize(sentence)
                if audio:
                    yield audio

    async def _resample_to_8k(self, pcm_24k: bytes) -> Optional[bytes]:
        """
        Resample 24kHz 16-bit PCM to 8kHz for telephony.
        """
        try:
            import audioop

            # Resample from 24kHz to 8kHz (factor of 3)
            pcm_8k, _ = audioop.ratecv(pcm_24k, 2, 1, 24000, 8000, None)
            return pcm_8k
        except Exception as e:
            log.error(f"Resample error: {e}")
            return pcm_24k  # Return original if resample fails

    async def _pcm_to_mp3(
        self, pcm_data: bytes, sample_rate: int = 24000
    ) -> Optional[bytes]:
        """
        Convert PCM to MP3 using ffmpeg subprocess.
        """
        try:
            import subprocess

            # Use ffmpeg to convert PCM to MP3
            process = await asyncio.create_subprocess_exec(
                "ffmpeg",
                "-f",
                "s16le",
                "-ar",
                str(sample_rate),
                "-ac",
                "1",
                "-i",
                "pipe:0",
                "-f",
                "mp3",
                "-q:a",
                "2",
                "pipe:1",
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )

            mp3_data, _ = await process.communicate(input=pcm_data)
            return mp3_data if mp3_data else None

        except Exception as e:
            log.error(f"PCM to MP3 conversion error: {e}")
            return None


def create_gemini_tts(
    api_key: str,
    voice: str = "Kore",
    model: str = "flash",
    language_code: str = "en-US",
    style_prompt: str = "",
) -> GeminiTTSProvider:
    """Factory function to create Gemini TTS provider."""
    return GeminiTTSProvider(
        api_key=api_key,
        voice=voice,
        model=model,
        language_code=language_code,
        style_prompt=style_prompt,
    )


def get_gemini_voice_options() -> Dict[str, str]:
    """
    Get voice options formatted for UI dropdown.

    Returns:
        Dict mapping voice ID to display name
    """
    options = {}
    for voice_name, info in GEMINI_VOICES.items():
        gender = info["gender"].capitalize()
        desc = info["description"]
        options[f"gemini-{voice_name}"] = f"{voice_name} ({gender}) - {desc}"
    return options
