"""STT Providers - Swappable speech-to-text engines"""

from .base import STTProvider
from .deepgram_stt import DeepgramSTT

__all__ = ["STTProvider", "DeepgramSTT"]
