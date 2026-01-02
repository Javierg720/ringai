"""
Amazon Chime SDK integration for Sonus AI.

Amazon Chime SDK provides programmable voice calling capabilities
without the phone number limitations of Amazon Connect.
"""

import asyncio
import logging
import os
import json
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from datetime import datetime

try:
    import boto3
    from botocore.exceptions import ClientError, BotoCoreError

    HAS_BOTO3 = True
except ImportError:
    boto3 = None
    ClientError = Exception
    BotoCoreError = Exception
    HAS_BOTO3 = False
    logging.warning(
        "boto3 not installed. Amazon Chime SDK features will be unavailable."
    )

from core.telephony_base import (
    TelephonyProvider,
    CallInfo,
    DialResult,
    HangupResult,
)

logger = logging.getLogger(__name__)


@dataclass
class ChimeSDKConfig:
    """Amazon Chime SDK configuration."""

    # AWS Credentials (inherited from AWS CLI config)
    aws_region: str = "us-west-2"

    # Chime SDK Voice Connector settings
    voice_connector_id: Optional[str] = None
    voice_connector_name: str = "sonus-ai-connector"

    # SIP Configuration
    sip_media_app_id: Optional[str] = None
    sip_rule_id: Optional[str] = None

    # Phone numbers
    phone_numbers: List[str] = None
    default_caller_id: str = ""

    # Lambda ARN for call handling (optional)
    lambda_arn: Optional[str] = None

    @classmethod
    def from_env(cls) -> "ChimeSDKConfig":
        """Load configuration from environment variables."""
        return cls(
            aws_region=os.getenv("AWS_REGION", "us-west-2"),
            voice_connector_id=os.getenv("CHIME_VOICE_CONNECTOR_ID"),
            voice_connector_name=os.getenv(
                "CHIME_VOICE_CONNECTOR_NAME", "sonus-ai-connector"
            ),
            sip_media_app_id=os.getenv("CHIME_SIP_MEDIA_APP_ID"),
            sip_rule_id=os.getenv("CHIME_SIP_RULE_ID"),
            default_caller_id=os.getenv("CHIME_DEFAULT_CALLER_ID", ""),
            lambda_arn=os.getenv("CHIME_LAMBDA_ARN"),
        )


class AmazonChimeProvider(TelephonyProvider):
    """
    Amazon Chime SDK telephony provider for Sonus AI.

    Uses Chime SDK for voice calling with PSTN access.
    """

    def __init__(self, config: Optional[ChimeSDKConfig] = None):
        """Initialize Chime SDK provider."""
        self.config = config or ChimeSDKConfig.from_env()
        self._chime_client = None
        self._chime_voice_client = None
        self._connected = False
        self._active_calls: Dict[str, CallInfo] = {}

    @property
    def provider_name(self) -> str:
        """Return the name of this telephony provider."""
        return "amazon_chime_sdk"

    @property
    def chime_client(self):
        """Get or create boto3 Chime client."""
        if not self._chime_client and HAS_BOTO3:
            self._chime_client = boto3.client(
                "chime",
                region_name="us-east-1",  # Chime API is in us-east-1
            )
        return self._chime_client

    @property
    def chime_voice_client(self):
        """Get or create boto3 Chime SDK Voice client."""
        if not self._chime_voice_client and HAS_BOTO3:
            self._chime_voice_client = boto3.client(
                "chime-sdk-voice", region_name=self.config.aws_region
            )
        return self._chime_voice_client

    async def is_connected(self) -> bool:
        """Check if the provider is connected and ready."""
        return self._connected

    async def connect(self) -> bool:
        """
        Connect to Amazon Chime SDK and set up voice connector if needed.

        Returns:
            True if connection successful
        """
        if not HAS_BOTO3:
            logger.error("boto3 is not installed. Cannot use Amazon Chime SDK.")
            return False

        try:
            # Check if we have a voice connector, create if not
            if not self.config.voice_connector_id:
                await self._create_voice_connector()
            else:
                # Verify the voice connector exists
                await self._verify_voice_connector()

            # List available phone numbers
            await self._list_phone_numbers()

            self._connected = True
            logger.info("Connected to Amazon Chime SDK")
            return True

        except ClientError as e:
            logger.error(f"Failed to connect to Chime SDK: {e}")
            self._connected = False
            return False
        except Exception as e:
            logger.error(f"Unexpected error connecting to Chime SDK: {e}")
            self._connected = False
            return False

    async def _create_voice_connector(self):
        """Create a new Chime Voice Connector."""
        try:
            logger.info("Creating Chime Voice Connector...")

            response = await asyncio.to_thread(
                self.chime_client.create_voice_connector,
                Name=self.config.voice_connector_name,
                RequireEncryption=True,
                AwsRegion=self.config.aws_region,
            )

            self.config.voice_connector_id = response["VoiceConnector"][
                "VoiceConnectorId"
            ]
            logger.info(f"Created Voice Connector: {self.config.voice_connector_id}")

            # Configure origination settings for outbound calls
            await self._configure_origination()

        except ClientError as e:
            if e.response["Error"]["Code"] == "ServiceQuotaExceededException":
                logger.error(
                    "Voice Connector limit reached. Need to request quota increase."
                )
            raise

    async def _verify_voice_connector(self):
        """Verify that the voice connector exists and is active."""
        try:
            response = await asyncio.to_thread(
                self.chime_client.get_voice_connector,
                VoiceConnectorId=self.config.voice_connector_id,
            )

            vc = response["VoiceConnector"]
            logger.info(f"Voice Connector {vc['Name']} is {vc['VoiceConnectorArn']}")

        except ClientError as e:
            if e.response["Error"]["Code"] == "NotFoundException":
                logger.warning("Voice Connector not found, creating new one...")
                await self._create_voice_connector()
            else:
                raise

    async def _configure_origination(self):
        """Configure origination settings for outbound calls."""
        # For outbound PSTN calls, we need a SIP trunk provider
        # This would typically be configured with your SIP provider details
        logger.info("Configuring origination settings...")

        # Example configuration (you'd need actual SIP trunk details)
        origination_routes = [
            {
                "Host": "sip.example.com",  # Your SIP trunk provider
                "Port": 5060,
                "Protocol": "UDP",
                "Priority": 1,
                "Weight": 1,
            }
        ]

        try:
            await asyncio.to_thread(
                self.chime_client.put_voice_connector_origination,
                VoiceConnectorId=self.config.voice_connector_id,
                Origination={"Routes": origination_routes, "Disabled": False},
            )
            logger.info("Origination configured")
        except ClientError as e:
            logger.warning(f"Could not configure origination: {e}")

    async def _list_phone_numbers(self):
        """List available phone numbers."""
        try:
            response = await asyncio.to_thread(
                self.chime_client.list_phone_numbers,
                Status="Assigned",
                ProductType="VoiceConnector",
            )

            self.config.phone_numbers = []
            for phone in response.get("PhoneNumbers", []):
                number = phone["E164PhoneNumber"]
                self.config.phone_numbers.append(number)
                logger.info(f"Found phone number: {number}")

            if not self.config.phone_numbers:
                logger.warning("No phone numbers found. Need to order numbers.")

        except ClientError as e:
            logger.error(f"Error listing phone numbers: {e}")

    async def order_phone_number(self, area_code: str = "971"):
        """
        Order a new phone number for the voice connector.

        Args:
            area_code: Desired area code (US only for now)

        Returns:
            The ordered phone number or None
        """
        try:
            logger.info(
                f"Searching for available phone numbers in area code {area_code}..."
            )

            # Search for available numbers
            response = await asyncio.to_thread(
                self.chime_client.search_available_phone_numbers,
                AreaCode=area_code,
                Country="US",
                PhoneNumberType="Local",
                MaxResults=1,
            )

            available_numbers = response.get("E164PhoneNumbers", [])
            if not available_numbers:
                logger.error(f"No numbers available in area code {area_code}")
                return None

            phone_number = available_numbers[0]
            logger.info(f"Found available number: {phone_number}")

            # Order the phone number
            order_response = await asyncio.to_thread(
                self.chime_client.create_phone_number_order,
                ProductType="VoiceConnector",
                E164PhoneNumbers=[phone_number],
            )

            order_id = order_response["PhoneNumberOrder"]["PhoneNumberOrderId"]
            logger.info(f"Phone number order created: {order_id}")

            # Wait for order to complete
            await asyncio.sleep(2)

            # Associate with voice connector
            await asyncio.to_thread(
                self.chime_client.associate_phone_numbers_with_voice_connector,
                VoiceConnectorId=self.config.voice_connector_id,
                E164PhoneNumbers=[phone_number],
            )

            logger.info(f"Successfully ordered and associated: {phone_number}")
            return phone_number

        except ClientError as e:
            logger.error(f"Failed to order phone number: {e}")
            return None

    async def disconnect(self) -> None:
        """Disconnect from Amazon Chime SDK."""
        self._connected = False
        self._chime_client = None
        self._chime_voice_client = None
        logger.info("Disconnected from Amazon Chime SDK")

    async def dial(
        self,
        destination: str,
        caller_id: Optional[str] = None,
        timeout_ms: int = 60000,
        variables: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> DialResult:
        """
        Initiate outbound call via Chime SDK.

        Note: Chime SDK requires a SIP Media Application or Lambda function
        to handle the call logic. This is a simplified implementation.

        Args:
            destination: Phone number to call (E.164 format)
            caller_id: Caller ID to display
            timeout_ms: Dial timeout in milliseconds
            variables: Custom variables

        Returns:
            DialResult with call status
        """
        if not self._connected:
            await self.connect()

        if not self._connected:
            return DialResult(
                success=False, call_id="", message="Not connected to Chime SDK"
            )

        try:
            # Ensure phone number is in E.164 format
            if not destination.startswith("+"):
                destination = f"+1{destination}"

            # Generate a unique call ID
            call_id = str(uuid.uuid4())

            # For Chime SDK, you typically need a SIP Media Application
            # that handles the call logic via Lambda

            if self.config.sip_media_app_id and self.config.lambda_arn:
                # Create SIP Media Application Call
                response = await asyncio.to_thread(
                    self.chime_voice_client.create_sip_media_application_call,
                    SipMediaApplicationId=self.config.sip_media_app_id,
                    FromPhoneNumber=caller_id or self.config.default_caller_id,
                    ToPhoneNumber=destination,
                    SipHeaders={
                        "X-Call-Id": call_id,
                        "X-Campaign-Id": variables.get("campaign_id", "")
                        if variables
                        else "",
                    },
                )

                transaction_id = response["SipMediaApplicationCall"]["TransactionId"]

            else:
                # Without a SIP Media Application, we need to use Voice Connector
                # This requires SIP registration and more complex setup
                logger.warning(
                    "SIP Media Application not configured. Call may not complete."
                )
                transaction_id = call_id

            # Store call info
            call_info = CallInfo(
                call_id=call_id,
                status="initiated",
                from_number=caller_id or self.config.default_caller_id,
                to_number=destination,
                direction="outbound",
                duration=0,
                provider="amazon_chime_sdk",
                raw_data={"transaction_id": transaction_id, "variables": variables},
            )
            self._active_calls[call_id] = call_info

            logger.info(f"Initiated call via Chime SDK: {call_id} to {destination}")

            return DialResult(
                success=True,
                call_id=call_id,
                status="initiated",
                message=f"Call initiated to {destination}",
            )

        except ClientError as e:
            error_msg = f"Chime SDK error: {e}"
            logger.error(error_msg)
            return DialResult(success=False, call_id="", message=error_msg)

    async def hangup(self, call_id: str, **kwargs) -> HangupResult:
        """
        Hangup active call.

        Args:
            call_id: Call identifier

        Returns:
            HangupResult with status
        """
        if not self._connected:
            return HangupResult(success=False, message="Not connected to Chime SDK")

        try:
            # Update SIP Media Application Call
            if self.config.sip_media_app_id:
                await asyncio.to_thread(
                    self.chime_voice_client.update_sip_media_application_call,
                    SipMediaApplicationId=self.config.sip_media_app_id,
                    TransactionId=call_id,
                    Arguments={"Action": "Hangup"},
                )

            # Remove from active calls
            if call_id in self._active_calls:
                del self._active_calls[call_id]

            logger.info(f"Hung up call: {call_id}")

            return HangupResult(
                success=True, call_id=call_id, message="Call terminated"
            )

        except ClientError as e:
            error_msg = f"Failed to hangup: {e}"
            logger.error(error_msg)
            return HangupResult(success=False, call_id=call_id, message=error_msg)

    async def get_active_calls(self) -> List[CallInfo]:
        """Get list of all active calls."""
        return list(self._active_calls.values())


# Factory function
def create_chime_provider(
    config: Optional[Dict[str, Any]] = None,
) -> AmazonChimeProvider:
    """Create Amazon Chime SDK provider instance."""
    if config:
        chime_config = ChimeSDKConfig(**config)
    else:
        chime_config = ChimeSDKConfig.from_env()

    return AmazonChimeProvider(chime_config)
