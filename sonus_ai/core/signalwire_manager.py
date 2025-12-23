"""
SignalWire Cloud Telephony Manager

This module replaces the old sip_manager.py with SignalWire cloud telephony.
Provides call origination, hangup, and status monitoring via SignalWire REST API.

All SignalWire REST API calls are wrapped with asyncio.to_thread() to prevent
blocking the async event loop.

Inherits from TelephonyProvider for unified telephony abstraction.
"""

import asyncio
import os
import logging
from typing import Dict, List, Optional, Any
from dotenv import load_dotenv
from signalwire.rest import Client as SignalWireClient

from core.telephony_base import (
    TelephonyProvider,
    CallInfo,
    DialResult,
    HangupResult,
)

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class SignalWireManager(TelephonyProvider):
    """
    Singleton manager for SignalWire cloud telephony operations.

    Provides methods for:
    - Originating outbound calls
    - Hanging up active calls
    - Retrieving call status

    Inherits from TelephonyProvider for unified telephony abstraction.
    """

    _instance: Optional["SignalWireManager"] = None

    def __new__(cls):
        """Ensure singleton pattern - only one instance exists."""
        if cls._instance is None:
            cls._instance = super(SignalWireManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Initialize SignalWire client with credentials from environment."""
        if self._initialized:
            return

        # Load SignalWire credentials from environment
        self.project_id = os.getenv("SIGNALWIRE_PROJECT_ID")
        self.token = os.getenv("SIGNALWIRE_TOKEN")
        self.space = os.getenv("SIGNALWIRE_SPACE", "jmglobal")
        self.master_number = os.getenv("MASTER_NUMBER")
        self.webhook_base_url = os.getenv("WEBHOOK_BASE_URL")

        # Number rotation pool - load from CALLER_ID_POOL env var (comma-separated)
        # Falls back to MASTER_NUMBER if not set
        caller_pool_str = os.getenv("CALLER_ID_POOL", "")
        if caller_pool_str:
            self.caller_id_pool = [
                n.strip() for n in caller_pool_str.split(",") if n.strip()
            ]
        else:
            self.caller_id_pool = []
        self._caller_id_index = 0  # Current index for round-robin rotation

        # Validate required credentials
        if not all([self.project_id, self.token, self.space]):
            raise ValueError(
                "Missing required SignalWire credentials. "
                "Please set SIGNALWIRE_PROJECT_ID, SIGNALWIRE_TOKEN, and SIGNALWIRE_SPACE"
            )

        if not self.master_number and not self.caller_id_pool:
            logger.warning(
                "No caller IDs configured. Set MASTER_NUMBER or CALLER_ID_POOL"
            )

        if not self.webhook_base_url:
            logger.warning("WEBHOOK_BASE_URL not set in environment variables")

        if self.caller_id_pool:
            logger.info(f"Loaded {len(self.caller_id_pool)} numbers for rotation")

        # Initialize SignalWire client
        self.client = SignalWireClient(
            self.project_id,
            self.token,
            signalwire_space_url=f"{self.space}.signalwire.com",
        )

        self._initialized = True
        logger.info(f"SignalWire Manager initialized for space: {self.space}")

    @property
    def provider_name(self) -> str:
        """Return the name of this telephony provider."""
        return "signalwire"

    def _get_next_caller_id(self) -> str:
        """Get the next caller ID from the rotation pool.

        Uses round-robin rotation through the caller_id_pool.
        Falls back to master_number if pool is empty.

        Returns:
            str: The next caller ID to use
        """
        if self.caller_id_pool:
            # Round-robin through the pool
            caller_id = self.caller_id_pool[self._caller_id_index]
            self._caller_id_index = (self._caller_id_index + 1) % len(
                self.caller_id_pool
            )
            logger.debug(
                f"Rotating caller ID: {caller_id} (index: {self._caller_id_index})"
            )
            return caller_id
        return self.master_number or ""

    async def originate(
        self,
        endpoint: str,
        caller_id: Optional[str] = None,
        variables: Optional[Dict[str, Any]] = None,
        timeout_ms: int = 60000,
        enable_amd: bool = True,
    ) -> Dict[str, Any]:
        """
        Originate an outbound call via SignalWire.

        Args:
            endpoint: Destination phone number (E.164 format preferred)
            caller_id: Caller ID to display (defaults to MASTER_NUMBER)
            variables: Custom variables to pass to webhook
            timeout_ms: Call timeout in milliseconds (default: 60000)
            enable_amd: Enable Answering Machine Detection (default: True)

        Returns:
            Dict containing:
                - call_sid: SignalWire call SID
                - status: Call status
                - from_number: Caller ID used
                - to_number: Destination number
                - variables: Variables passed

        Raises:
            ValueError: If required parameters are missing
            Exception: If call creation fails
        """
        if not endpoint:
            raise ValueError("Endpoint (destination number) is required")

        # Format destination number to E.164
        clean_endpoint = "".join(c for c in endpoint if c.isdigit() or c == "+")
        if not clean_endpoint.startswith("+"):
            # Assume US number if no country code
            clean_endpoint = "+1" + clean_endpoint.lstrip("1")

        # Validate E.164 format (should be +1XXXXXXXXXX for US)
        if len(clean_endpoint) < 11 or len(clean_endpoint) > 15:
            raise ValueError(
                f"Invalid phone number format: {endpoint} -> {clean_endpoint}"
            )

        # Use caller ID pool rotation, or fall back to master number
        from_number = caller_id or self._get_next_caller_id()
        if not from_number:
            raise ValueError("No caller_id provided and MASTER_NUMBER not set")

        # Prepare webhook URL for outbound call handling
        webhook_url = f"{self.webhook_base_url}/voice/outbound"

        # Prepare call parameters
        call_params: Dict[str, Any] = {
            "to": clean_endpoint,
            "from_": from_number,
            "url": webhook_url,
            "timeout": timeout_ms // 1000,  # Convert ms to seconds
            "status_callback": f"{self.webhook_base_url}/voice/status",
            "status_callback_event": ["initiated", "ringing", "answered", "completed"],
            # Enable call recording
            "record": True,
            "recording_status_callback": f"{self.webhook_base_url}/voice/recording",
            "recording_status_callback_event": ["completed"],
        }

        # AMD disabled - SignalWire SDK doesn't support these parameters directly
        # The bot will handle any scenario (human or voicemail) via conversation flow
        # if enable_amd:
        #     pass

        # Add custom variables via URL query parameters
        if variables:
            from urllib.parse import urlencode

            query_string = urlencode(variables)
            call_params["url"] = f"{webhook_url}?{query_string}"

        try:
            logger.info(f"Originating call from {from_number} to {endpoint}")

            # Create the call via SignalWire REST API (wrapped in to_thread to avoid blocking)
            call = await asyncio.to_thread(self.client.calls.create, **call_params)

            result = {
                "call_sid": call.sid,
                "status": call.status,
                "from_number": from_number,
                "to_number": endpoint,
                "variables": variables or {},
                "amd_enabled": enable_amd,
            }

            logger.info(
                f"Call created successfully: {call.sid} (status: {call.status})"
            )
            return result

        except Exception as e:
            logger.error(f"Failed to originate call to {endpoint}: {str(e)}")
            raise

    async def hangup(self, call_sid: str) -> Dict[str, Any]:
        """
        Hangup an active call.

        Args:
            call_sid: SignalWire call SID to terminate

        Returns:
            Dict containing:
                - call_sid: The call SID
                - status: Updated call status
                - success: Boolean indicating if hangup was successful

        Raises:
            ValueError: If call_sid is not provided
            Exception: If hangup operation fails
        """
        if not call_sid:
            raise ValueError("call_sid is required")

        try:
            logger.info(f"Hanging up call: {call_sid}")

            # Update call status to 'completed' which terminates the call
            # Wrapped in to_thread to avoid blocking the event loop
            call = await asyncio.to_thread(
                self.client.calls(call_sid).update, status="completed"
            )

            result = {"call_sid": call_sid, "status": call.status, "success": True}

            logger.info(f"Call {call_sid} hung up successfully")
            return result

        except Exception as e:
            logger.error(f"Failed to hangup call {call_sid}: {str(e)}")
            return {
                "call_sid": call_sid,
                "status": "unknown",
                "success": False,
                "error": str(e),
            }

    async def get_call_status(self, call_sid: str) -> Dict[str, Any]:
        """
        Retrieve the current status of a call.

        Args:
            call_sid: SignalWire call SID to query

        Returns:
            Dict containing:
                - call_sid: The call SID
                - status: Current call status (queued, ringing, in-progress, completed, etc.)
                - from_number: Caller ID
                - to_number: Destination number
                - duration: Call duration in seconds (if available)
                - direction: Call direction (inbound/outbound)
                - start_time: Call start time
                - end_time: Call end time (if completed)

        Raises:
            ValueError: If call_sid is not provided
            Exception: If status retrieval fails
        """
        if not call_sid:
            raise ValueError("call_sid is required")

        try:
            logger.debug(f"Fetching status for call: {call_sid}")

            # Fetch call details from SignalWire (wrapped in to_thread to avoid blocking)
            call = await asyncio.to_thread(self.client.calls(call_sid).fetch)

            result = {
                "call_sid": call.sid,
                "status": call.status,
                "from_number": call.from_,
                "to_number": call.to,
                "duration": call.duration,
                "direction": call.direction,
                "start_time": call.start_time.isoformat() if call.start_time else None,
                "end_time": call.end_time.isoformat() if call.end_time else None,
                "price": call.price,
                "price_unit": call.price_unit,
            }

            # Include AMD result if available
            if hasattr(call, "answered_by") and call.answered_by:
                result["answered_by"] = call.answered_by

            logger.debug(f"Call {call_sid} status: {call.status}")
            return result

        except Exception as e:
            logger.error(f"Failed to get status for call {call_sid}: {str(e)}")
            raise

    async def get_account_info(self) -> Dict[str, Any]:
        """
        Retrieve SignalWire account information.

        Returns:
            Dict containing account details
        """
        try:
            # Wrapped in to_thread to avoid blocking the event loop
            account = await asyncio.to_thread(
                self.client.api.accounts(self.project_id).fetch
            )
            return {
                "sid": account.sid,
                "friendly_name": account.friendly_name,
                "status": account.status,
                "type": account.type,
            }
        except Exception as e:
            logger.error(f"Failed to get account info: {str(e)}")
            raise

    async def list_active_calls(self) -> list:
        """
        List all active calls in the account.

        Returns:
            List of active call SIDs
        """
        try:
            # Wrapped in to_thread to avoid blocking the event loop
            calls = await asyncio.to_thread(
                self.client.calls.list, status="in-progress"
            )
            return [call.sid for call in calls]
        except Exception as e:
            logger.error(f"Failed to list active calls: {str(e)}")
            return []

    async def is_mobile_number(self, phone_number: str) -> bool:
        """
        Check if a phone number is likely a mobile number.

        Uses SignalWire carrier lookup when available, falls back to prefix heuristics.

        Args:
            phone_number: Phone number to check (E.164 format preferred)

        Returns:
            True if likely mobile, False otherwise
        """
        try:
            # Clean the number
            clean_number = "".join(c for c in phone_number if c.isdigit() or c == "+")
            if not clean_number.startswith("+"):
                clean_number = "+1" + clean_number.lstrip("1")

            # Try SignalWire carrier lookup (wrapped in to_thread to avoid blocking)
            try:
                lookup = await asyncio.to_thread(
                    self.client.lookups.phone_numbers(clean_number).fetch,
                    type=["carrier"],
                )
                carrier_type = (
                    lookup.carrier.get("type", "").lower() if lookup.carrier else ""
                )
                if carrier_type:
                    is_mobile = carrier_type in ["mobile", "voip"]
                    logger.debug(
                        f"Carrier lookup for {clean_number}: type={carrier_type}, is_mobile={is_mobile}"
                    )
                    return is_mobile
            except Exception as lookup_error:
                logger.debug(f"Carrier lookup failed, using heuristics: {lookup_error}")

            # Fallback: US mobile prefixes heuristic (not 100% accurate but reasonable)
            # Most US numbers are mobile these days, so default to True for US numbers
            if clean_number.startswith("+1") and len(clean_number) == 12:
                return True  # Assume US numbers are mobile

            return True  # Default to allowing SMS

        except Exception as e:
            logger.error(f"Error checking mobile number {phone_number}: {e}")
            return False

    async def send_sms(
        self, to_number: str, message: str, from_number: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send an SMS message via SignalWire.

        Args:
            to_number: Destination phone number
            message: SMS message body
            from_number: Sender number (defaults to MASTER_NUMBER)

        Returns:
            Dict containing:
                - message_sid: SignalWire message SID
                - status: Message status
                - to: Destination number
                - success: Boolean indicating success

        Raises:
            ValueError: If required parameters are missing
        """
        if not to_number:
            raise ValueError("Destination number is required")
        if not message:
            raise ValueError("Message body is required")

        # Use master number as default sender
        sender = from_number or self.master_number
        if not sender:
            raise ValueError("No from_number provided and MASTER_NUMBER not set")

        # Clean destination number
        clean_to = "".join(c for c in to_number if c.isdigit() or c == "+")
        if not clean_to.startswith("+"):
            clean_to = "+1" + clean_to.lstrip("1")

        try:
            logger.info(f"Sending SMS from {sender} to {clean_to}")

            # Send via SignalWire (wrapped in to_thread to avoid blocking)
            sms = await asyncio.to_thread(
                self.client.messages.create, to=clean_to, from_=sender, body=message
            )

            result = {
                "message_sid": sms.sid,
                "status": sms.status,
                "to": clean_to,
                "from": sender,
                "success": True,
            }

            logger.info(f"SMS sent successfully: {sms.sid} (status: {sms.status})")
            return result

        except Exception as e:
            logger.error(f"Failed to send SMS to {clean_to}: {str(e)}")
            return {
                "message_sid": None,
                "status": "failed",
                "to": clean_to,
                "from": sender,
                "success": False,
                "error": str(e),
            }

    # =========================================================================
    # TelephonyProvider Abstract Method Implementations
    # =========================================================================

    async def dial(
        self,
        destination: str,
        caller_id: Optional[str] = None,
        timeout_ms: int = 60000,
        variables: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> DialResult:
        """
        Originate an outbound call via SignalWire.

        Args:
            destination: Phone number to call (E.164 format preferred)
            caller_id: Caller ID to display
            timeout_ms: Dial timeout in milliseconds
            variables: Custom variables to pass
            **kwargs: Additional options (enable_amd)

        Returns:
            DialResult with call information
        """
        enable_amd = kwargs.get("enable_amd", True)

        try:
            result = await self.originate(
                endpoint=destination,
                caller_id=caller_id,
                variables=variables,
                timeout_ms=timeout_ms,
                enable_amd=enable_amd,
            )

            return DialResult(
                success=True,
                call_id=result.get("call_sid"),
                status=result.get("status"),
                message="Call originated successfully",
                raw_response=result,
            )

        except Exception as e:
            logger.error(f"Dial failed: {e}")
            return DialResult(
                success=False,
                call_id=None,
                status="failed",
                message=str(e),
                raw_response=None,
            )

    async def hangup(self, call_id: str, **kwargs) -> HangupResult:
        """
        Hangup an active call.

        Args:
            call_id: SignalWire call SID
            **kwargs: Additional options (unused)

        Returns:
            HangupResult indicating success/failure
        """
        # Call the existing hangup method (renamed internally for clarity)
        result = await self._hangup_call(call_id)

        return HangupResult(
            success=result.get("success", False),
            call_id=call_id,
            message=result.get("error") if not result.get("success") else None,
        )

    async def _hangup_call(self, call_sid: str) -> Dict[str, Any]:
        """
        Internal hangup implementation (wraps existing hangup logic).
        """
        if not call_sid:
            return {
                "call_sid": call_sid,
                "success": False,
                "error": "call_sid is required",
            }

        try:
            logger.info(f"Hanging up call: {call_sid}")
            call = await asyncio.to_thread(
                self.client.calls(call_sid).update, status="completed"
            )
            return {"call_sid": call_sid, "status": call.status, "success": True}
        except Exception as e:
            logger.error(f"Failed to hangup call {call_sid}: {str(e)}")
            return {
                "call_sid": call_sid,
                "status": "unknown",
                "success": False,
                "error": str(e),
            }

    async def is_connected(self) -> bool:
        """
        Check if SignalWire client is initialized and ready.

        Returns:
            True if client is initialized
        """
        return self._initialized and self.client is not None

    async def get_active_calls(self) -> List[CallInfo]:
        """
        Get list of all active calls.

        Returns:
            List of CallInfo objects for active calls
        """
        calls: List[CallInfo] = []
        try:
            call_sids = await self.list_active_calls()
            for call_sid in call_sids:
                try:
                    status = await self.get_call_status(call_sid)
                    calls.append(
                        CallInfo(
                            call_id=call_sid,
                            status=status.get("status", "unknown"),
                            from_number=status.get("from_number"),
                            to_number=status.get("to_number"),
                            direction=status.get("direction"),
                            duration=status.get("duration"),
                            provider="signalwire",
                            raw_data=status,
                        )
                    )
                except Exception as e:
                    logger.warning(f"Failed to get status for call {call_sid}: {e}")
                    calls.append(
                        CallInfo(
                            call_id=call_sid,
                            status="unknown",
                            provider="signalwire",
                        )
                    )
        except Exception as e:
            logger.error(f"Error getting active calls: {e}")
        return calls


# Convenience function to get singleton instance
def get_signalwire_manager() -> SignalWireManager:
    """
    Get the singleton SignalWire manager instance.

    Returns:
        SignalWireManager instance
    """
    return SignalWireManager()
