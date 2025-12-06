"""
SMS utility using SMSmobileAPI.com

API Documentation: https://smsmobileapi.com/
"""

import logging
import httpx
from typing import Optional
import os

log = logging.getLogger(__name__)

# API Key - can be set via environment variable or directly
SMS_API_KEY = os.getenv(
    "SMSMOBILEAPI_KEY", "c6382521620e1f98d78d48217487b616670d392493c1075d"
)

SMS_API_BASE = "https://api.smsmobileapi.com"


async def send_sms(
    to: str,
    message: str,
    api_key: Optional[str] = None,
    send_whatsapp: bool = False,
) -> dict:
    """
    Send an SMS using SMSmobileAPI.

    Args:
        to: Recipient phone number (E.164 format recommended, e.g., +1234567890)
        message: Message to send (no 160 char limit)
        api_key: Optional API key override
        send_whatsapp: If True, also send via WhatsApp

    Returns:
        dict with response from API
    """
    key = api_key or SMS_API_KEY

    if not key:
        log.error("No SMS API key configured")
        return {"success": False, "error": "No API key configured"}

    # Clean phone number
    to_clean = (
        to.strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    )
    if not to_clean.startswith("+"):
        # Assume US number
        if to_clean.startswith("1") and len(to_clean) == 11:
            to_clean = "+" + to_clean
        else:
            to_clean = "+1" + to_clean

    params = {
        "apikey": key,
        "recipients": to_clean,
        "message": message,
    }

    if send_whatsapp:
        params["sendwa"] = "1"

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{SMS_API_BASE}/sendsms/", params=params)

            if response.status_code == 200:
                log.info(f"SMS sent successfully to {to_clean}")
                return {"success": True, "response": response.text}
            else:
                log.error(f"SMS API error: {response.status_code} - {response.text}")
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
    message = f"Hey {lead_name}! Here's your quick 60-second application for working capital: https://fundexpress.app/apply"
    return await send_sms(to, message)


async def get_received_sms(
    api_key: Optional[str] = None, only_unread: bool = True
) -> dict:
    """
    Get received SMS messages.

    Args:
        api_key: Optional API key override
        only_unread: If True, only return unread messages

    Returns:
        dict with SMS messages
    """
    key = api_key or SMS_API_KEY

    if not key:
        return {"success": False, "error": "No API key configured"}

    params = {"apikey": key}
    if only_unread:
        params["onlyunread"] = "yes"

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{SMS_API_BASE}/getsms/", params=params)

            if response.status_code == 200:
                return {"success": True, "messages": response.json()}
            else:
                return {"success": False, "error": response.text}

    except Exception as e:
        log.error(f"SMS receive error: {e}")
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
