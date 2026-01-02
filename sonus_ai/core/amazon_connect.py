"""
Amazon Connect integration for Sonus AI.

This module provides integration with Amazon Connect for:
- Outbound dialing via Amazon Connect
- Call routing and management
- Real-time call events via Amazon Connect Streams API
- Contact flow integration
"""

import asyncio
import logging
import os
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple
from datetime import datetime
import json

try:
    import boto3
    from botocore.exceptions import ClientError, BotoCoreError
except ImportError:
    boto3 = None
    ClientError = Exception
    BotoCoreError = Exception
    logging.warning("boto3 not installed. Amazon Connect features will be unavailable.")

from core.telephony_base import (
    TelephonyProvider,
    CallInfo,
    DialResult,
    HangupResult,
)

logger = logging.getLogger(__name__)


@dataclass
class AmazonConnectConfig:
    """Amazon Connect configuration."""

    # AWS Credentials
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str = "us-east-1"

    # Amazon Connect Instance
    instance_id: str = ""  # Amazon Connect instance ID
    instance_arn: str = ""  # Full ARN of the instance

    # Contact Flow
    contact_flow_id: str = ""  # Contact flow ID for outbound calls
    queue_id: str = ""  # Queue ID for routing

    # Outbound Settings
    source_phone_number: str = ""  # Phone number to show as caller ID
    outbound_caller_id: str = ""  # Outbound caller ID name

    # API Settings
    max_retries: int = 3
    timeout: int = 30

    @classmethod
    def from_env(cls) -> "AmazonConnectConfig":
        """Load configuration from environment variables."""
        return cls(
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", ""),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", ""),
            aws_region=os.getenv("AWS_REGION", "us-east-1"),
            instance_id=os.getenv("AMAZON_CONNECT_INSTANCE_ID", ""),
            instance_arn=os.getenv("AMAZON_CONNECT_INSTANCE_ARN", ""),
            contact_flow_id=os.getenv("AMAZON_CONNECT_CONTACT_FLOW_ID", ""),
            queue_id=os.getenv("AMAZON_CONNECT_QUEUE_ID", ""),
            source_phone_number=os.getenv("AMAZON_CONNECT_SOURCE_PHONE", ""),
            outbound_caller_id=os.getenv("AMAZON_CONNECT_CALLER_ID", "Sonus AI"),
        )


class AmazonConnectProvider(TelephonyProvider):
    """
    Amazon Connect telephony provider for Sonus AI.

    Implements the TelephonyProvider interface for Amazon Connect.
    """

    def __init__(self, config: Optional[AmazonConnectConfig] = None):
        """
        Initialize Amazon Connect provider.

        Args:
            config: Amazon Connect configuration
        """
        self.config = config or AmazonConnectConfig.from_env()
        self._client: Optional[Any] = None
        self._connected = False
        self._active_calls: Dict[str, CallInfo] = {}
        self._event_handlers: Dict[str, List[Callable]] = {}

    @property
    def provider_name(self) -> str:
        """Return the name of this telephony provider."""
        return "amazon_connect"

    @property
    def client(self):
        """Get or create boto3 Connect client."""
        if not self._client and boto3:
            self._client = boto3.client(
                "connect",
                aws_access_key_id=self.config.aws_access_key_id,
                aws_secret_access_key=self.config.aws_secret_access_key,
                region_name=self.config.aws_region,
            )
        return self._client

    @property
    def connected(self) -> bool:
        """Check if connected to Amazon Connect."""
        return self._connected

    async def is_connected(self) -> bool:
        """
        Check if the provider is connected and ready.

        Returns:
            True if connected and ready to make calls
        """
        return self._connected

    async def connect(self) -> bool:
        """
        Connect to Amazon Connect and verify credentials.

        Returns:
            True if connection successful
        """
        if not boto3:
            logger.error("boto3 is not installed. Cannot connect to Amazon Connect.")
            return False

        try:
            # Test connection by describing the instance
            response = await asyncio.to_thread(
                self.client.describe_instance, InstanceId=self.config.instance_id
            )

            instance = response.get("Instance", {})
            self.config.instance_arn = instance.get("Arn", "")

            logger.info(
                f"Connected to Amazon Connect instance: {instance.get('InstanceAlias')}"
            )
            self._connected = True
            return True

        except ClientError as e:
            logger.error(f"Failed to connect to Amazon Connect: {e}")
            self._connected = False
            return False
        except Exception as e:
            logger.error(f"Unexpected error connecting to Amazon Connect: {e}")
            self._connected = False
            return False

    async def disconnect(self) -> None:
        """Disconnect from Amazon Connect."""
        self._connected = False
        self._client = None
        logger.info("Disconnected from Amazon Connect")

    async def dial(
        self,
        destination: str,
        caller_id: Optional[str] = None,
        timeout_ms: int = 60000,
        variables: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> DialResult:
        """
        Initiate outbound call via Amazon Connect.

        Args:
            destination: Phone number to call (E.164 format preferred)
            caller_id: Caller ID to display
            timeout_ms: Dial timeout in milliseconds
            variables: Custom variables to pass to the call
            **kwargs: Additional parameters

        Returns:
            DialResult with call status
        """
        if not self._connected:
            await self.connect()

        if not self._connected:
            return DialResult(
                success=False, call_id="", message="Not connected to Amazon Connect"
            )

        try:
            # Ensure phone number is in E.164 format
            phone_number = destination
            if not phone_number.startswith("+"):
                phone_number = f"+1{phone_number}"  # Assume US number

            # Prepare contact attributes
            attributes = variables or {}

            # Add metadata from kwargs
            agent_name = kwargs.get("agent_name", "Ava")
            campaign_id = kwargs.get("campaign_id", "")
            lead_id = kwargs.get("lead_id", "")

            attributes.update(
                {
                    "agent_name": agent_name,
                    "campaign_id": campaign_id,
                    "lead_id": lead_id,
                    "source": "sonus_ai",
                    "timestamp": datetime.utcnow().isoformat(),
                    "caller_id": caller_id or self.config.outbound_caller_id,
                }
            )

            # Convert all attribute values to strings
            string_attributes = {k: str(v) for k, v in attributes.items()}

            # Start outbound contact
            response = await asyncio.to_thread(
                self.client.start_outbound_voice_contact,
                DestinationPhoneNumber=phone_number,
                ContactFlowId=self.config.contact_flow_id,
                InstanceId=self.config.instance_id,
                SourcePhoneNumber=self.config.source_phone_number or caller_id,
                Attributes=string_attributes,
                ClientToken=f"{campaign_id}_{lead_id}_{datetime.utcnow().timestamp()}",
            )

            contact_id = response.get("ContactId", "")

            # Store call info
            call_info = CallInfo(
                call_id=contact_id,
                status="initiated",
                from_number=self.config.source_phone_number or caller_id,
                to_number=phone_number,
                direction="outbound",
                duration=0,
                provider="amazon_connect",
                raw_data={
                    "agent_name": agent_name,
                    "campaign_id": campaign_id,
                    "lead_id": lead_id,
                },
            )
            self._active_calls[contact_id] = call_info

            logger.info(
                f"Initiated outbound call via Amazon Connect: "
                f"contact_id={contact_id}, phone={phone_number}"
            )

            return DialResult(
                success=True,
                call_id=contact_id,
                status="initiated",
                message=f"Call initiated to {phone_number}",
                raw_response=response,
            )

        except ClientError as e:
            error_msg = f"Amazon Connect API error: {e}"
            logger.error(error_msg)
            return DialResult(success=False, call_id="", message=error_msg)
        except Exception as e:
            error_msg = f"Failed to initiate call: {e}"
            logger.error(error_msg)
            return DialResult(success=False, call_id="", message=error_msg)

    async def hangup(self, call_id: str, **kwargs) -> HangupResult:
        """
        Hangup active call.

        Args:
            call_id: Amazon Connect contact ID
            **kwargs: Additional parameters

        Returns:
            HangupResult with status
        """
        if not self._connected:
            return HangupResult(
                success=False, message="Not connected to Amazon Connect"
            )

        try:
            # Stop the contact
            await asyncio.to_thread(
                self.client.stop_contact,
                ContactId=call_id,
                InstanceId=self.config.instance_id,
            )

            # Remove from active calls
            if call_id in self._active_calls:
                del self._active_calls[call_id]

            logger.info(f"Hung up call: {call_id}")

            return HangupResult(
                success=True, call_id=call_id, message="Call terminated successfully"
            )

        except ClientError as e:
            error_msg = f"Failed to hangup call: {e}"
            logger.error(error_msg)
            return HangupResult(success=False, call_id=call_id, message=error_msg)

    async def get_call_info(self, call_id: str) -> Optional[CallInfo]:
        """
        Get information about a specific call.

        Args:
            call_id: Amazon Connect contact ID

        Returns:
            CallInfo if found, None otherwise
        """
        # Check local cache first
        if call_id in self._active_calls:
            return self._active_calls[call_id]

        if not self._connected:
            return None

        try:
            # Get contact details from Amazon Connect
            response = await asyncio.to_thread(
                self.client.describe_contact,
                ContactId=call_id,
                InstanceId=self.config.instance_id,
            )

            contact = response.get("Contact", {})

            # Parse contact info
            call_info = CallInfo(
                call_id=call_id,
                status=self._map_contact_state(contact.get("State")),
                from_number=contact.get("InitialContactId", ""),
                to_number=contact.get("DestinationPhoneNumber", ""),
                direction="outbound"
                if contact.get("InitiationMethod") == "OUTBOUND"
                else "inbound",
                duration=0,  # Calculate from timestamps if needed
                provider="amazon_connect",
                raw_data=contact.get("Attributes", {}),
            )

            return call_info

        except ClientError as e:
            logger.error(f"Failed to get call info: {e}")
            return None

    async def get_active_calls(self) -> List[CallInfo]:
        """
        Get list of all active calls.

        Returns:
            List of CallInfo objects
        """
        return list(self._active_calls.values())

    async def redirect_call(
        self, call_id: str, destination: str, context: Optional[str] = None
    ) -> bool:
        """
        Redirect call to different destination.

        Args:
            call_id: Amazon Connect contact ID
            destination: New destination (queue ID or phone number)
            context: Optional context for routing

        Returns:
            True if successful
        """
        if not self._connected:
            return False

        try:
            # Transfer contact to new queue or contact flow
            if context == "queue":
                await asyncio.to_thread(
                    self.client.transfer_contact,
                    ContactId=call_id,
                    InstanceId=self.config.instance_id,
                    QueueId=destination,
                    ClientToken=f"redirect_{datetime.utcnow().timestamp()}",
                )
            elif context == "flow":
                await asyncio.to_thread(
                    self.client.transfer_contact,
                    ContactId=call_id,
                    InstanceId=self.config.instance_id,
                    ContactFlowId=destination,
                    ClientToken=f"redirect_{datetime.utcnow().timestamp()}",
                )
            else:
                logger.error(f"Invalid context for redirect: {context}")
                return False

            logger.info(f"Redirected call {call_id} to {destination}")
            return True

        except ClientError as e:
            logger.error(f"Failed to redirect call: {e}")
            return False

    def _map_contact_state(self, state: Optional[str]) -> str:
        """Map Amazon Connect contact state to standard status."""
        if not state:
            return "unknown"

        state_map = {
            "INCOMING": "ringing",
            "PENDING": "dialing",
            "CONNECTING": "connecting",
            "CONNECTED": "in-progress",
            "CONNECTED_ONHOLD": "on-hold",
            "MISSED": "no-answer",
            "REJECTED": "rejected",
            "ENDED": "completed",
            "ERROR": "failed",
        }

        return state_map.get(state, state.lower())

    def register_event_handler(self, event: str, handler: Callable) -> None:
        """
        Register event handler for call events.

        Args:
            event: Event name (e.g., 'call.initiated', 'call.answered')
            handler: Async function to handle event
        """
        if event not in self._event_handlers:
            self._event_handlers[event] = []
        self._event_handlers[event].append(handler)

    async def _emit_event(self, event: str, data: Dict[str, Any]) -> None:
        """
        Emit event to registered handlers.

        Args:
            event: Event name
            data: Event data
        """
        handlers = self._event_handlers.get(event, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(data)
                else:
                    handler(data)
            except Exception as e:
                logger.error(f"Error in event handler for {event}: {e}")


# Factory function for creating provider
def create_amazon_connect_provider(
    config: Optional[Dict[str, Any]] = None,
) -> AmazonConnectProvider:
    """
    Create Amazon Connect provider instance.

    Args:
        config: Optional configuration dictionary

    Returns:
        AmazonConnectProvider instance
    """
    if config:
        connect_config = AmazonConnectConfig(**config)
    else:
        connect_config = AmazonConnectConfig.from_env()

    return AmazonConnectProvider(connect_config)
