"""TTS Providers - Swappable text-to-speech engines"""

from .base import TTSProvider
from .edge_tts_provider import EdgeTTSProvider

__all__ = ["TTSProvider", "EdgeTTSProvider"]
