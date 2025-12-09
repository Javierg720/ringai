"""
Configuration management for Sonus AI.

This module handles environment configuration with validation using Pydantic.
It provides a singleton pattern for accessing configuration values.
"""

import asyncio
from functools import lru_cache
from typing import Optional

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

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

    class Config:
        """Pydantic configuration."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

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
