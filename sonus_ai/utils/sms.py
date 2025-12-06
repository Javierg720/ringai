"""
SMS utility using TopMessage API

API Documentation: https://topmessage.com/
"""

import logging
import httpx
from typing import Optional
import os

log = logging.getLogger(__name__)

# TopMessage API Key
TOPMESSAGE_API_KEY = os.getenv("TOPMESSAGE_API_KEY", "7c2577a8aabfcbea15528649a14e45fb")

TOPMESSAGE_API_BASE = "https://api.topmessage.com/v1"


async def send_sms(
    to: str,
    message: str,
    api_key: Optional[str] = None,
    sender: str = "MFE",
) -> dict:
    """
    Send an SMS using TopMessage API.

    Args:
        to: Recipient phone number (international format, e.g., 13057768712)
        message: Message to send
        api_key: Optional API key override
        sender: Sender name (up to 11 characters)

    Returns:
        dict with response from API
    """
    key = api_key or TOPMESSAGE_API_KEY

    if not key:
        log.error("No TopMessage API key configured")
        return {"success": False, "error": "No API key configured"}

    # Clean phone number - remove all non-digits, then ensure it starts with country code
    to_clean = "".join(c for c in to if c.isdigit())

    # If it's a 10-digit US number, add country code
    if len(to_clean) == 10:
        to_clean = "1" + to_clean
    # If it starts with +, remove it (we already stripped non-digits)

    headers = {"X-TopMessage-Key": key, "Content-Type": "application/json"}

    payload = {"data": {"from": sender, "to": [to_clean], "text": message}}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{TOPMESSAGE_API_BASE}/messages", headers=headers, json=payload
            )

            if response.status_code == 200 or response.status_code == 201:
                result = response.json()
                log.info(f"SMS sent successfully to {to_clean}: {result}")
                return {"success": True, "response": result}
            else:
                log.error(
                    f"TopMessage API error: {response.status_code} - {response.text}"
                )
                return {
                    "success": False,
                    "error": response.text,
                    "status_code": response.status_code,
                }

    except Exception as e:
        log.error(f"SMS send error: {e}")
        return {"success": False, "error": str(e)}


async def send_application_link(to: str, lead_name: str = "there") -> dict:
    """
    Send application link to a lead.

    Args:
        to: Recipient phone number
        lead_name: Lead's name for personalization

    Returns:
        dict with response
    """
    message = f"Hey {lead_name}! Here's your quick 60-second application: https://merchantfundexpress.com/ava-application"
    return await send_sms(to, message)


async def get_message_status(message_id: str, api_key: Optional[str] = None) -> dict:
    """
    Get status of a sent message.

    Args:
        message_id: Message ID from send response
        api_key: Optional API key override

    Returns:
        dict with message status
    """
    key = api_key or TOPMESSAGE_API_KEY

    if not key:
        return {"success": False, "error": "No API key configured"}

    headers = {"X-TopMessage-Key": key, "Content-Type": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{TOPMESSAGE_API_BASE}/messages/{message_id}", headers=headers
            )

            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            else:
                return {"success": False, "error": response.text}

    except Exception as e:
        log.error(f"Get message status error: {e}")
        return {"success": False, "error": str(e)}


# Synchronous wrapper for non-async contexts
def send_sms_sync(to: str, message: str) -> dict:
    """Synchronous wrapper for send_sms."""
    import asyncio

    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    return loop.run_until_complete(send_sms(to, message))
