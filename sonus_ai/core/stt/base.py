"""
STT Base Interface - Defines the contract for all STT providers
"""

from abc import ABC, abstractmethod
from typing import Callable, Optional


class STTProvider(ABC):
    """Abstract base class for Speech-to-Text providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for identification."""
        pass

    @property
    @abstractmethod
    def supports_streaming(self) -> bool:
        """Whether the provider supports real-time streaming."""
        pass

    @abstractmethod
    async def connect(self) -> bool:
        """
        Establish connection to the STT service.

        Returns:
            True if connected successfully
        """
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close the connection to the STT service."""
        pass

    @abstractmethod
    async def send_audio(self, audio_chunk: bytes) -> None:
        """
        Send audio chunk for transcription.

        Args:
            audio_chunk: Raw audio bytes
        """
        pass

    @abstractmethod
    def on_transcript(self, callback: Callable[[str, bool], None]) -> None:
        """
        Register callback for transcription results.

        Args:
            callback: Function called with (transcript: str, is_final: bool)
        """
        pass

    @abstractmethod
    def on_speech_start(self, callback: Callable[[], None]) -> None:
        """
        Register callback for speech start detection.

        Args:
            callback: Function called when speech starts
        """
        pass
