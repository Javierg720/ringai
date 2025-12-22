"""
VoIP Studio API Manager for Sonus AI.

This module provides call control via VoIP Studio REST API:
- Originate outbound calls
- Hangup active calls
- Get call status
- List active calls

API Documentation: https://voipstudio.com/docs/api/resources/calls/
"""

import asyncio
import logging
import os
from typing import Dict, Optional, Any, List
from datetime import datetime

import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class VoIPStudioManager:
    """
    Manager for VoIP Studio cloud telephony operations via REST API.

    Provides methods for:
    - Originating outbound calls
    - Hanging up active calls
    - Retrieving call status
    - Managing live calls
    """

    _instance: Optional["VoIPStudioManager"] = None

    def __new__(cls):
        """Ensure singleton pattern - only one instance exists."""
        if cls._instance is None:
            cls._instance = super(VoIPStudioManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Initialize VoIP Studio client with credentials from environment."""
        if self._initialized:
            return

        # Load VoIP Studio credentials from environment
        self.api_key = os.getenv(
            "VOIPSTUDIO_API_KEY", "2411977339962918d039d99b4392512d8831f030"
        )
        self.api_url = os.getenv(
            "VOIPSTUDIO_API_URL", "https://l7api.com/v1.1/voipstudio"
        )
        self.caller_id = os.getenv("VOIPSTUDIO_CALLER_ID", "+13056024475")
        self.user_id = os.getenv(
            "VOIPSTUDIO_USER_ID", ""
        )  # Optional: specific user to originate from

        if not self.api_key:
            raise ValueError(
                "Missing VoIP Studio API key. "
                "Please set VOIPSTUDIO_API_KEY environment variable"
            )

        # Session for async HTTP requests
        self._session: Optional[aiohttp.ClientSession] = None

        self._initialized = True
        logger.info(f"VoIP Studio Manager initialized with API URL: {self.api_url}")

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                }
            )
        return self._session

    async def close(self):
        """Close the HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        Make an API request to VoIP Studio.

        Args:
            method: HTTP method (GET, POST, PATCH, DELETE)
            endpoint: API endpoint path
            data: JSON body data
            params: Query parameters

        Returns:
            Response JSON data

        Raises:
            Exception: If request fails
        """
        session = await self._get_session()
        url = f"{self.api_url}{endpoint}"

        try:
            async with session.request(
                method,
                url,
                json=data,
                params=params,
            ) as response:
                response_text = await response.text()

                if response.status == 204:
                    return {"success": True}

                if response.status >= 400:
                    logger.error(
                        f"VoIP Studio API error: {response.status} - {response_text}"
                    )
                    raise Exception(
                        f"VoIP Studio API error: {response.status} - {response_text}"
                    )

                if response_text:
                    return await response.json()
                return {"success": True}

        except aiohttp.ClientError as e:
            logger.error(f"VoIP Studio request failed: {e}")
            raise

    async def originate(
        self,
        endpoint: str,
        caller_id: Optional[str] = None,
        from_user: Optional[str] = None,
        variables: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Originate an outbound call via VoIP Studio API.

        Args:
            endpoint: Destination phone number (E.164 format preferred)
            caller_id: Caller ID to display (defaults to VOIPSTUDIO_CALLER_ID)
            from_user: User ID from which call should originate
            variables: Custom variables (stored for reference)

        Returns:
            Dict containing:
                - call_id: VoIP Studio call ID
                - status: Call status
                - from_number: Caller ID used
                - to_number: Destination number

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

        # Prepare call data
        call_data = {
            "to": clean_endpoint,
        }

        # Add caller ID if provided
        if caller_id:
            call_data["caller_id"] = caller_id
        elif self.caller_id:
            call_data["caller_id"] = self.caller_id

        # Add from user if specified
        if from_user:
            call_data["from"] = from_user
        elif self.user_id:
            call_data["from"] = self.user_id

        try:
            logger.info(f"Originating VoIP Studio call to {clean_endpoint}")

            response = await self._request("POST", "/calls", data=call_data)

            call_info = response.get("data", {})
            result = {
                "call_id": call_info.get("id"),
                "call_sid": str(call_info.get("id")),  # Alias for compatibility
                "status": call_info.get("state"),
                "from_number": call_data.get("caller_id", self.caller_id),
                "to_number": clean_endpoint,
                "dst": call_info.get("dst"),
                "src": call_info.get("src"),
                "variables": variables or {},
                "raw_response": call_info,
            }

            logger.info(
                f"VoIP Studio call created: {result['call_id']} (status: {result['status']})"
            )
            return result

        except Exception as e:
            logger.error(
                f"Failed to originate VoIP Studio call to {endpoint}: {str(e)}"
            )
            raise

    async def hangup(self, call_id: int) -> Dict[str, Any]:
        """
        Hangup an active call.

        Args:
            call_id: VoIP Studio call ID to terminate

        Returns:
            Dict containing:
                - call_id: The call ID
                - success: Boolean indicating if hangup was successful

        Raises:
            ValueError: If call_id is not provided
        """
        if not call_id:
            raise ValueError("call_id is required")

        try:
            logger.info(f"Hanging up VoIP Studio call: {call_id}")

            await self._request("DELETE", f"/calls/{call_id}")

            result = {
                "call_id": call_id,
                "call_sid": str(call_id),
                "success": True,
            }

            logger.info(f"VoIP Studio call {call_id} hung up successfully")
            return result

        except Exception as e:
            logger.error(f"Failed to hangup VoIP Studio call {call_id}: {str(e)}")
            return {
                "call_id": call_id,
                "call_sid": str(call_id),
                "success": False,
                "error": str(e),
            }

    async def get_call_status(self, call_id: int) -> Dict[str, Any]:
        """
        Retrieve the current status of a call.

        Args:
            call_id: VoIP Studio call ID to query

        Returns:
            Dict containing call details

        Raises:
            ValueError: If call_id is not provided
        """
        if not call_id:
            raise ValueError("call_id is required")

        try:
            logger.debug(f"Fetching status for VoIP Studio call: {call_id}")

            response = await self._request("GET", f"/calls/{call_id}")

            call_info = response.get("data", {})
            result = {
                "call_id": call_info.get("id"),
                "call_sid": str(call_info.get("id")),
                "status": call_info.get("state"),
                "from_number": call_info.get("src"),
                "to_number": call_info.get("dst"),
                "duration": call_info.get("duration"),
                "connected_at": call_info.get("connected_at"),
                "start_time": call_info.get("start_time"),
                "dst_rate": call_info.get("dst_rate"),
                "src_rate": call_info.get("src_rate"),
                "raw_response": call_info,
            }

            logger.debug(f"VoIP Studio call {call_id} status: {result['status']}")
            return result

        except Exception as e:
            logger.error(
                f"Failed to get status for VoIP Studio call {call_id}: {str(e)}"
            )
            raise

    async def transfer_call(
        self,
        call_id: int,
        destination: str,
    ) -> Dict[str, Any]:
        """
        Transfer an existing call to a different number.

        Args:
            call_id: VoIP Studio call ID
            destination: Destination number in E.164 format

        Returns:
            Dict containing transfer result
        """
        if not call_id:
            raise ValueError("call_id is required")
        if not destination:
            raise ValueError("destination is required")

        try:
            logger.info(f"Transferring VoIP Studio call {call_id} to {destination}")

            response = await self._request(
                "PATCH",
                f"/calls/{call_id}",
                data={"dst": destination},
            )

            call_info = response.get("data", {})
            result = {
                "call_id": call_info.get("id"),
                "call_sid": str(call_info.get("id")),
                "status": call_info.get("state"),
                "new_destination": destination,
                "success": True,
            }

            logger.info(f"VoIP Studio call {call_id} transferred to {destination}")
            return result

        except Exception as e:
            logger.error(
                f"Failed to transfer VoIP Studio call {call_id} to {destination}: {str(e)}"
            )
            raise

    async def list_active_calls(self) -> List[Dict[str, Any]]:
        """
        List all active calls.

        Returns:
            List of active call objects
        """
        try:
            response = await self._request("GET", "/calls")

            calls = response.get("data", [])
            return [
                {
                    "call_id": call.get("id"),
                    "call_sid": str(call.get("id")),
                    "status": call.get("state"),
                    "from_number": call.get("src"),
                    "to_number": call.get("dst"),
                    "duration": call.get("duration"),
                    "start_time": call.get("start_time"),
                }
                for call in calls
            ]

        except Exception as e:
            logger.error(f"Failed to list VoIP Studio active calls: {str(e)}")
            return []

    async def make_webcall(
        self,
        from_number: str,
        to_number: str,
    ) -> Dict[str, Any]:
        """
        Make a webcall (calls from_number first, then connects to to_number).

        Args:
            from_number: Source number in E.164 format
            to_number: Destination number in E.164 format

        Returns:
            Dict containing webcall details
        """
        try:
            logger.info(f"Making VoIP Studio webcall from {from_number} to {to_number}")

            response = await self._request(
                "POST",
                "/webcalls",
                data={
                    "from": from_number,
                    "to": to_number,
                },
            )

            call_info = response.get("data", {})
            return {
                "call_id": call_info.get("id"),
                "from_number": from_number,
                "to_number": to_number,
                "success": True,
                "raw_response": call_info,
            }

        except Exception as e:
            logger.error(f"Failed to make VoIP Studio webcall: {str(e)}")
            raise

    async def get_call_history(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """
        Get call history from VoIP Studio.

        Args:
            limit: Maximum number of records
            offset: Offset for pagination

        Returns:
            List of historical call records
        """
        try:
            response = await self._request(
                "GET",
                "/history/calls",
                params={"limit": limit, "offset": offset},
            )

            return response.get("data", [])

        except Exception as e:
            logger.error(f"Failed to get VoIP Studio call history: {str(e)}")
            return []


# Convenience function to get singleton instance
def get_voipstudio_manager() -> VoIPStudioManager:
    """
    Get the singleton VoIP Studio manager instance.

    Returns:
        VoIPStudioManager instance
    """
    return VoIPStudioManager()


# Async context manager for proper cleanup
class VoIPStudioSession:
    """Async context manager for VoIP Studio operations."""

    def __init__(self):
        self.manager = get_voipstudio_manager()

    async def __aenter__(self) -> VoIPStudioManager:
        return self.manager

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.manager.close()
