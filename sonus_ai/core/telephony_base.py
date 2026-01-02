"""
Telephony Provider Abstraction Layer

Provides a unified interface for different telephony backends (Asterisk, SignalWire, etc.)
This enables easier testing, provider switching, and consistent call control across providers.
"""

import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class TelephonyProviderType(Enum):
    """Supported telephony provider types."""

    ASTERISK = "asterisk"
    SIGNALWIRE = "signalwire"
    AMAZON_CONNECT = "amazon_connect"


@dataclass
class CallInfo:
    """Standardized call information across providers."""

    call_id: str  # Provider-specific call identifier (channel for Asterisk, call_sid for SignalWire)
    status: str
    from_number: Optional[str] = None
    to_number: Optional[str] = None
    direction: Optional[str] = None
    duration: Optional[int] = None
    provider: Optional[str] = None
    raw_data: Optional[Dict[str, Any]] = None  # Provider-specific data


@dataclass
class DialResult:
    """Result of a dial operation."""

    success: bool
    call_id: Optional[str] = None
    status: Optional[str] = None
    message: Optional[str] = None
    raw_response: Optional[Dict[str, Any]] = None


@dataclass
class HangupResult:
    """Result of a hangup operation."""

    success: bool
    call_id: Optional[str] = None
    message: Optional[str] = None


class TelephonyProvider(ABC):
    """
    Abstract base class for telephony providers.

    All telephony implementations (Asterisk, SignalWire, etc.) should inherit
    from this class and implement the required methods.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the name of this telephony provider."""
        pass

    @abstractmethod
    async def dial(
        self,
        destination: str,
        caller_id: Optional[str] = None,
        timeout_ms: int = 60000,
        variables: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> DialResult:
        """
        Originate an outbound call.

        Args:
            destination: Phone number to call (E.164 format preferred)
            caller_id: Caller ID to display
            timeout_ms: Dial timeout in milliseconds
            variables: Custom variables to pass to the call
            **kwargs: Provider-specific options

        Returns:
            DialResult with call information
        """
        pass

    @abstractmethod
    async def hangup(self, call_id: str, **kwargs) -> HangupResult:
        """
        Hangup an active call.

        Args:
            call_id: Provider-specific call identifier
            **kwargs: Provider-specific options

        Returns:
            HangupResult indicating success/failure
        """
        pass

    @abstractmethod
    async def is_connected(self) -> bool:
        """
        Check if the provider is connected and ready.

        Returns:
            True if connected and ready to make calls
        """
        pass

    @abstractmethod
    async def get_active_calls(self) -> List[CallInfo]:
        """
        Get list of all active calls.

        Returns:
            List of CallInfo objects for active calls
        """
        pass

    async def get_call_status(self, call_id: str) -> Optional[CallInfo]:
        """
        Get status of a specific call.

        Args:
            call_id: Provider-specific call identifier

        Returns:
            CallInfo if found, None otherwise
        """
        # Default implementation - can be overridden for efficiency
        active_calls = await self.get_active_calls()
        for call in active_calls:
            if call.call_id == call_id:
                return call
        return None

    async def connect(self) -> bool:
        """
        Connect to the telephony provider.

        Returns:
            True if connection successful
        """
        # Default no-op for providers that don't need explicit connection
        return True

    async def disconnect(self) -> None:
        """
        Disconnect from the telephony provider.
        """
        # Default no-op for providers that don't need explicit disconnection
        pass


def get_telephony_provider(
    provider_type: Optional[TelephonyProviderType] = None,
) -> TelephonyProvider:
    """
    Factory function to get the appropriate telephony provider.

    Args:
        provider_type: Specific provider type to use. If None, auto-detects
                      based on TELEPHONY_PROVIDER environment variable.

    Returns:
        TelephonyProvider instance

    Raises:
        ValueError: If provider type is unknown or unavailable
    """
    if provider_type is None:
        # Auto-detect from environment
        env_provider = os.getenv("TELEPHONY_PROVIDER", "signalwire").lower()
        try:
            provider_type = TelephonyProviderType(env_provider)
        except ValueError:
            logger.warning(
                f"Unknown TELEPHONY_PROVIDER '{env_provider}', defaulting to SignalWire"
            )
            provider_type = TelephonyProviderType.SIGNALWIRE

    if provider_type == TelephonyProviderType.ASTERISK:
        from core.asterisk_ami import AsteriskAMI

        return AsteriskAMI()

    elif provider_type == TelephonyProviderType.SIGNALWIRE:
        from core.signalwire_manager import SignalWireManager

        return SignalWireManager()

    elif provider_type == TelephonyProviderType.AMAZON_CONNECT:
        from core.amazon_connect import AmazonConnectProvider

        return AmazonConnectProvider()

    else:
        raise ValueError(f"Unknown telephony provider type: {provider_type}")


async def get_telephony_provider_async(
    provider_type: Optional[TelephonyProviderType] = None,
) -> TelephonyProvider:
    """
    Factory function that returns a connected telephony provider.

    Same as get_telephony_provider() but also calls connect() on the provider.

    Args:
        provider_type: Specific provider type to use

    Returns:
        Connected TelephonyProvider instance
    """
    provider = get_telephony_provider(provider_type)
    await provider.connect()
    return provider
