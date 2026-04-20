"""
Configuration management for Sonus AI.

This module handles environment configuration with validation using Pydantic.
It provides a singleton pattern for accessing configuration values.
"""

import asyncio
from functools import lru_cache
from typing import Optional

from dotenv import load_dotenv
from pydantic import Field, field_validator, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load environment variables from .env file
load_dotenv()


class Config(BaseSettings):
    """Application configuration with validation."""

    # SignalWire Configuration
    SIGNALWIRE_PROJECT_ID: str
    SIGNALWIRE_TOKEN: str
    SIGNALWIRE_SPACE: str
    SIGNALWIRE_SPACE_URL: str
    MASTER_NUMBER: str
    WEBHOOK_BASE_URL: str
    CALLER_ID_POOL: str = ""  # Comma-separated list of caller IDs for rotation

    # API Keys
    GROQ_API_KEY: str = ""
    DEEPGRAM_API_KEY: str = ""
    SMSMOBILEAPI_KEY: str = ""  # SMSmobileAPI.com API key for sending SMS
    WIDGET_GROQ_API_KEY: str = (
        ""  # Separate key for browser widget, falls back to GROQ_API_KEY
    )
    GEMINI_API_KEY: str = ""  # Google Gemini API key for Gemini TTS voices

    # API Security
    API_SECRET_KEY: str = ""  # Set for production API key authentication

    # PII Encryption
    PII_ENCRYPTION_KEY: str = (
        ""  # Set for production PII encryption (32+ chars recommended)
    )

    # API Server Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # Security Configuration
    # Set to False in development to skip webhook signature validation
    WEBHOOK_SIGNATURE_VALIDATION: bool = True

    # Callback Number for voicemails
    CALLBACK_NUMBER: str = "7864435511"

    # Telephony Backend Toggle
    # True = SignalWire Cloud, False = Asterisk AMI
    USE_SIGNALWIRE: bool = True

    # =========================================================================
    # AVR (Agent Voice Response) Configuration
    # =========================================================================

    # Enable AVR bot integration (uses Asterisk + AudioSocket + AVR containers)
    USE_AVR_BOTS: bool = False

    # AVR Bot Pool Configuration
    AVR_BOT_START_PORT: int = 9092
    AVR_BOT_END_PORT: int = 9111
    AVR_BOT_HOST: str = "127.0.0.1"

    # AVR Service URLs (used by AVR provider containers)
    AVR_ASR_URL: str = "http://avr-asr:6010/speech-to-text-stream"
    AVR_LLM_URL: str = "http://avr-llm:6002/prompt-stream"
    AVR_TTS_URL: str = "http://avr-tts:6011/text-to-speech-stream"

    # Asterisk AMI Configuration
    ASTERISK_AMI_HOST: str = "127.0.0.1"
    ASTERISK_AMI_PORT: int = 5038
    ASTERISK_AMI_USERNAME: str = "sonus"
    # SECURITY: no default; must be provided via env var ASTERISK_AMI_PASSWORD.
    ASTERISK_AMI_PASSWORD: str = ""

    # Asterisk WebSocket (for WebPhone)
    ASTERISK_WSS_URL: str = "wss://dialer.ringai.us:8089/ws"
    ASTERISK_DOMAIN: str = "dialer.ringai.us"

    # Asterisk SIP URI for dialing (SignalWire -> Asterisk)
    ASTERISK_SIP_URI: str = "sip:9092@3.151.198.109"

    # Asterisk SIP Trunk Selection (signalwire, voipstudio, bulkvs)
    ASTERISK_SIP_TRUNK: str = "voipstudio"

    # Telephony Backend Selection (true = SignalWire Cloud, false = Asterisk/VoIP Studio)
    USE_SIGNALWIRE: str = "false"

    # VoIP Studio Configuration
    VOIPSTUDIO_USERNAME: str = "1398501"
    VOIPSTUDIO_PASSWORD: str = ""  # Set in .env file
    VOIPSTUDIO_SIP_SERVER: str = "sip.voipstudio.com"
    VOIPSTUDIO_CALLER_ID: str = "+13056024475"
    VOIPSTUDIO_API_URL: str = "https://l7api.com/v1.1/voipstudio"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",  # Ignore extra fields in .env file
    )

    @field_validator(
        "SIGNALWIRE_PROJECT_ID",
        "SIGNALWIRE_TOKEN",
        "SIGNALWIRE_SPACE",
        "SIGNALWIRE_SPACE_URL",
        "MASTER_NUMBER",
        "WEBHOOK_BASE_URL",
    )
    @classmethod
    def validate_required_fields(cls, v: str, info) -> str:
        """Validate that required SignalWire fields are not empty."""
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} is required and cannot be empty")
        return v.strip()

    def get_signalwire_client(self):
        """
        Create and return a configured SignalWire client.

        Note: Client creation itself is not blocking, but all operations
        on the client should be wrapped with asyncio.to_thread() when
        called from async contexts.

        Returns:
            SignalWire client instance configured with project credentials.
        """
        from signalwire.rest import Client

        return Client(
            self.SIGNALWIRE_PROJECT_ID,
            self.SIGNALWIRE_TOKEN,
            signalwire_space_url=self.SIGNALWIRE_SPACE_URL,
        )

    async def get_signalwire_client_async(self):
        """
        Create and return a configured SignalWire client asynchronously.

        This wraps client creation in asyncio.to_thread() to prevent
        blocking the event loop during any potential network operations.

        Returns:
            SignalWire client instance configured with project credentials.
        """
        return await asyncio.to_thread(self.get_signalwire_client)


@lru_cache()
def get_config() -> Config:
    """
    Get the singleton configuration instance.

    This function uses lru_cache to ensure only one Config instance
    is created and reused throughout the application lifecycle.

    Returns:
        Config: The singleton configuration instance.

    Raises:
        ValidationError: If required configuration values are missing or invalid.
    """
    return Config()
