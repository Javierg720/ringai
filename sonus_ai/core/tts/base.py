"""
TTS Base Interface - Defines the contract for all TTS providers
"""

from abc import ABC, abstractmethod
from typing import Optional, AsyncGenerator
import asyncio


class TTSProvider(ABC):
    """Abstract base class for Text-to-Speech providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for identification."""
        pass

    @property
    @abstractmethod
    def supports_streaming(self) -> bool:
        """Whether the provider supports real-time streaming synthesis."""
        pass

    @abstractmethod
    async def synthesize(self, text: str) -> Optional[bytes]:
        """
        Synthesize text to audio.

        Args:
            text: Text to synthesize

        Returns:
            PCM audio bytes (8kHz, 16-bit, mono) or None on failure
        """
        pass

    @abstractmethod
    async def synthesize_streaming(self, text: str) -> AsyncGenerator[bytes, None]:
        """
        Stream synthesized audio chunks.

        Args:
            text: Text to synthesize

        Yields:
            PCM audio chunks (8kHz, 16-bit, mono)
        """
        pass

    def set_voice(self, voice: str) -> None:
        """Set the voice/model to use."""
        pass

    def set_rate(self, rate: float) -> None:
        """Set speech rate (1.0 = normal, 0.5 = half speed, 2.0 = double speed)."""
        pass

    def set_pitch(self, pitch: float) -> None:
        """Set pitch adjustment (1.0 = normal)."""
        pass
