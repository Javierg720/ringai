"""
FastAPI webhook server for SignalWire voice callbacks.

This module handles incoming webhook requests from SignalWire for voice calls,
including outbound call connections, call status updates, and AMD callbacks.

Emits real-time events for dashboard updates via the event broadcaster.

Security Features:
- HMAC-SHA256 signature validation for generic webhooks
- SignalWire-specific signature validation (HMAC-SHA1)
- Rate limiting per IP address
- Comprehensive authentication failure logging
"""

import base64
import hashlib
import hmac
import logging
import os
import time
from collections import defaultdict
from typing import Dict, Any, Optional
from urllib.parse import quote

from fastapi import APIRouter, Request, Response, HTTPException, Depends
from signalwire.voice_response import VoiceResponse, Connect, Stream

from api.events import (
    emit_call_ringing,
    emit_call_answered,
    emit_call_ended,
)
from utils.config import get_config

# Configure logging
logger = logging.getLogger(__name__)

# SignalWire SLA threshold in milliseconds
WEBHOOK_SLA_MS = 200

# =============================================================================
# Rate Limiting Configuration
# =============================================================================

# Rate limit: max requests per IP within the time window
RATE_LIMIT_MAX_REQUESTS = 100  # Max requests per window
RATE_LIMIT_WINDOW_SECONDS = 60  # Time window in seconds

# In-memory rate limiting storage (IP -> list of timestamps)
# For production, consider using Redis for distributed rate limiting
_rate_limit_store: Dict[str, list] = defaultdict(list)


# =============================================================================
# Webhook Secret Configuration
# =============================================================================


def get_webhook_secret() -> Optional[str]:
    """
    Get the webhook secret from environment variable.

    Returns:
        The WEBHOOK_SECRET value or None if not configured.
    """
    return os.environ.get("WEBHOOK_SECRET", "").strip() or None


# =============================================================================
# Rate Limiting Functions
# =============================================================================


def _get_client_ip(request: Request) -> str:
    """
    Extract the real client IP address from the request.

    Handles X-Forwarded-For header for requests behind reverse proxies.

    Args:
        request: FastAPI Request object

    Returns:
        Client IP address string
    """
    forwarded_for = request.headers.get("X-Forwarded-For", "")
    if forwarded_for:
        # X-Forwarded-For can contain multiple IPs, take the first (original client)
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _check_rate_limit(client_ip: str) -> bool:
    """
    Check if the client IP has exceeded the rate limit.

    Uses a sliding window algorithm to track requests.

    Args:
        client_ip: The client's IP address

    Returns:
        True if rate limit exceeded, False otherwise
    """
    current_time = time.time()
    window_start = current_time - RATE_LIMIT_WINDOW_SECONDS

    # Clean up old entries outside the window
    _rate_limit_store[client_ip] = [
        ts for ts in _rate_limit_store[client_ip] if ts > window_start
    ]

    # Check if limit exceeded
    if len(_rate_limit_store[client_ip]) >= RATE_LIMIT_MAX_REQUESTS:
        return True

    # Record this request
    _rate_limit_store[client_ip].append(current_time)
    return False


def _cleanup_rate_limit_store():
    """
    Periodically clean up stale entries from the rate limit store.

    Call this periodically (e.g., every few minutes) to prevent memory growth.
    """
    current_time = time.time()
    window_start = current_time - RATE_LIMIT_WINDOW_SECONDS

    stale_ips = []
    for ip, timestamps in _rate_limit_store.items():
        # Remove old timestamps
        _rate_limit_store[ip] = [ts for ts in timestamps if ts > window_start]
        # Mark empty entries for removal
        if not _rate_limit_store[ip]:
            stale_ips.append(ip)

    # Remove empty entries
    for ip in stale_ips:
        del _rate_limit_store[ip]


# =============================================================================
# HMAC-SHA256 Signature Validation (Generic Webhooks)
# =============================================================================


def validate_hmac_sha256_signature(
    body: bytes,
    signature: str,
    secret: str,
) -> bool:
    """
    Validate webhook signature using HMAC-SHA256.

    Supports multiple signature formats:
    - Raw hex: abcd1234...
    - Prefixed: sha256=abcd1234...

    Args:
        body: Raw request body bytes
        signature: The signature from the request header
        secret: The webhook secret key

    Returns:
        True if signature is valid, False otherwise
    """
    if not signature or not secret:
        return False

    # Remove 'sha256=' prefix if present (GitHub style)
    if signature.lower().startswith("sha256="):
        signature = signature[7:]

    # Compute expected signature
    expected = hmac.new(
        secret.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()

    # Constant-time comparison to prevent timing attacks
    return hmac.compare_digest(signature.lower(), expected.lower())


async def verify_webhook_auth(request: Request) -> None:
    """
    FastAPI dependency for generic webhook authentication.

    Performs:
    1. Rate limiting check
    2. HMAC-SHA256 signature validation using X-Signature or X-Hub-Signature header

    Uses WEBHOOK_SECRET from environment for signature validation.

    Args:
        request: FastAPI Request object

    Raises:
        HTTPException: 429 if rate limited, 401 if authentication fails
    """
    client_ip = _get_client_ip(request)
    path = request.url.path

    # Check rate limit first
    if _check_rate_limit(client_ip):
        logger.warning(f"Webhook rate limit exceeded - IP: {client_ip}, Path: {path}")
        raise HTTPException(
            status_code=429,
            detail="Too Many Requests: Rate limit exceeded",
        )

    # Get webhook secret
    webhook_secret = get_webhook_secret()

    # Skip signature validation if no secret configured (development mode)
    if not webhook_secret:
        logger.debug(
            "Webhook signature validation skipped - WEBHOOK_SECRET not configured"
        )
        return

    # Get signature from headers (check multiple common header names)
    signature = (
        request.headers.get("X-Signature")
        or request.headers.get("X-Hub-Signature-256")  # GitHub style
        or request.headers.get("X-Hub-Signature")
        or request.headers.get("X-Webhook-Signature")
    )

    if not signature:
        logger.warning(
            f"Webhook authentication failed - Missing signature header, "
            f"IP: {client_ip}, Path: {path}"
        )
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Missing signature header",
        )

    # Read request body for signature validation
    body = await request.body()

    # Validate signature
    if not validate_hmac_sha256_signature(body, signature, webhook_secret):
        logger.warning(
            f"Webhook authentication failed - Invalid signature, "
            f"IP: {client_ip}, Path: {path}, "
            f"Signature: {signature[:20]}..."
            if len(signature) > 20
            else f"Signature: {signature}"
        )
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Invalid signature",
        )

    logger.debug(f"Webhook authentication successful - IP: {client_ip}, Path: {path}")


async def verify_webhook_auth_optional(request: Request) -> Optional[str]:
    """
    Optional webhook authentication that returns status instead of raising.

    Useful for endpoints that need to handle authentication failures gracefully.

    Args:
        request: FastAPI Request object

    Returns:
        None if authentication successful, error message string otherwise
    """
    client_ip = _get_client_ip(request)
    path = request.url.path

    # Check rate limit first
    if _check_rate_limit(client_ip):
        logger.warning(f"Webhook rate limit exceeded - IP: {client_ip}, Path: {path}")
        return "Rate limit exceeded"

    # Get webhook secret
    webhook_secret = get_webhook_secret()

    # Skip signature validation if no secret configured
    if not webhook_secret:
        return None

    # Get signature from headers
    signature = (
        request.headers.get("X-Signature")
        or request.headers.get("X-Hub-Signature-256")
        or request.headers.get("X-Hub-Signature")
        or request.headers.get("X-Webhook-Signature")
    )

    if not signature:
        logger.warning(
            f"Webhook authentication failed - Missing signature header, "
            f"IP: {client_ip}, Path: {path}"
        )
        return "Missing signature header"

    # Read request body for signature validation
    body = await request.body()

    # Validate signature
    if not validate_hmac_sha256_signature(body, signature, webhook_secret):
        logger.warning(
            f"Webhook authentication failed - Invalid signature, "
            f"IP: {client_ip}, Path: {path}"
        )
        return "Invalid signature"

    return None


# =============================================================================
# Custom Exception Classes
# =============================================================================


class WebhookError(Exception):
    """Base webhook exception."""

    def __init__(self, message: str, call_sid: Optional[str] = None):
        self.message = message
        self.call_sid = call_sid
        super().__init__(self.message)


class InvalidWebhookPayload(WebhookError):
    """Invalid or missing payload fields."""

    pass


class AgentNotFoundError(WebhookError):
    """Agent not found in database."""

    pass


# Create FastAPI router (no prefix - added by server.py)
router = APIRouter(tags=["voice"])


def validate_signalwire_signature(
    request: Request,
    body: bytes,
    signature: Optional[str],
    auth_token: str,
) -> bool:
    """
    Validate SignalWire webhook signature using Twilio-compatible HMAC-SHA1.

    SignalWire uses the same signature validation scheme as Twilio:
    1. Build the full URL (including query params)
    2. Sort POST parameters alphabetically and append key=value pairs to URL
    3. Compute HMAC-SHA1 using auth token as key
    4. Base64 encode and compare to X-SignalWire-Signature header

    Args:
        request: FastAPI Request object
        body: Raw request body bytes
        signature: Value of X-SignalWire-Signature header
        auth_token: SignalWire auth token for HMAC key

    Returns:
        True if signature is valid, False otherwise
    """
    if not signature:
        return False

    # Build the full URL as SignalWire sees it
    # Use the webhook base URL from config + path + query string
    config = get_config()
    url = str(request.url)

    # If behind a reverse proxy, reconstruct URL from webhook base
    if config.WEBHOOK_BASE_URL:
        base = config.WEBHOOK_BASE_URL.rstrip("/")
        path = request.url.path
        query = request.url.query
        url = f"{base}{path}"
        if query:
            url = f"{url}?{query}"

    # Parse form data and sort alphabetically
    # For signature validation, we need to decode the body as form data
    try:
        body_str = body.decode("utf-8")
        # Parse form-encoded body
        params = {}
        if body_str:
            for pair in body_str.split("&"):
                if "=" in pair:
                    key, value = pair.split("=", 1)
                    # URL decode the values
                    from urllib.parse import unquote_plus

                    params[unquote_plus(key)] = unquote_plus(value)

        # Sort parameters alphabetically and append to URL
        for key in sorted(params.keys()):
            url += f"{key}{params[key]}"

    except Exception as e:
        logger.warning(f"Failed to parse body for signature validation: {e}")
        return False

    # Compute HMAC-SHA1 signature
    computed = hmac.new(
        auth_token.encode("utf-8"),
        url.encode("utf-8"),
        hashlib.sha1,
    ).digest()

    computed_signature = base64.b64encode(computed).decode("utf-8")

    # Constant-time comparison to prevent timing attacks
    return hmac.compare_digest(signature, computed_signature)


async def verify_webhook_signature(request: Request) -> Optional[Response]:
    """
    Verify SignalWire webhook signature and return error response if invalid.

    This function should be called at the start of each webhook handler.
    Includes rate limiting and comprehensive authentication failure logging.

    If signature validation is disabled in config, returns None (allows request).

    Args:
        request: FastAPI Request object

    Returns:
        None if signature is valid or validation disabled,
        Response with 429 status if rate limited,
        Response with 401 status if signature is invalid
    """
    config = get_config()
    client_ip = _get_client_ip(request)
    path = request.url.path

    # Check rate limit first (always enforced)
    if _check_rate_limit(client_ip):
        logger.warning(
            f"Webhook rate limit exceeded - IP: {client_ip}, Path: {path}, "
            f"Limit: {RATE_LIMIT_MAX_REQUESTS}/{RATE_LIMIT_WINDOW_SECONDS}s"
        )
        return Response(
            content="Too Many Requests: Rate limit exceeded",
            status_code=429,
            media_type="text/plain",
        )

    # Skip validation if disabled (development mode)
    if not config.WEBHOOK_SIGNATURE_VALIDATION:
        logger.debug("Webhook signature validation disabled")
        return None

    # Get signature header (SignalWire uses X-SignalWire-Signature)
    signature = request.headers.get("X-SignalWire-Signature")

    # Also check X-Twilio-Signature for compatibility
    if not signature:
        signature = request.headers.get("X-Twilio-Signature")

    # Log missing signature
    if not signature:
        logger.warning(
            f"Webhook authentication failed - Missing signature header, "
            f"IP: {client_ip}, Path: {path}"
        )
        return Response(
            content="Unauthorized: Missing signature header",
            status_code=401,
            media_type="text/plain",
        )

    # Read and cache the body for validation
    body = await request.body()

    # Validate signature
    if not validate_signalwire_signature(
        request=request,
        body=body,
        signature=signature,
        auth_token=config.SIGNALWIRE_TOKEN,
    ):
        logger.warning(
            f"Webhook authentication failed - Invalid signature, "
            f"IP: {client_ip}, Path: {path}, "
            f"Signature: {signature[:20]}..."
            if len(signature) > 20
            else f"Signature: {signature}"
        )
        return Response(
            content="Unauthorized: Invalid signature",
            status_code=401,
            media_type="text/plain",
        )

    logger.debug(f"Webhook signature verified - IP: {client_ip}, Path: {path}")
    return None


async def verify_signature(request: Request) -> None:
    """
    FastAPI dependency for webhook signature verification (SignalWire endpoints).

    Use with Depends() to enforce signature validation on webhook routes.
    Includes rate limiting and comprehensive authentication failure logging.

    Raises HTTPException with:
    - 429 if rate limit exceeded
    - 401 if signature is missing or invalid

    Args:
        request: FastAPI Request object

    Raises:
        HTTPException: If rate limit exceeded or signature validation fails
    """
    config = get_config()
    client_ip = _get_client_ip(request)
    path = request.url.path

    # Check rate limit first (always enforced)
    if _check_rate_limit(client_ip):
        logger.warning(
            f"Webhook rate limit exceeded - IP: {client_ip}, Path: {path}, "
            f"Limit: {RATE_LIMIT_MAX_REQUESTS}/{RATE_LIMIT_WINDOW_SECONDS}s"
        )
        raise HTTPException(
            status_code=429,
            detail="Too Many Requests: Rate limit exceeded",
        )

    # Skip signature validation if disabled (development mode)
    if not config.WEBHOOK_SIGNATURE_VALIDATION:
        logger.debug("Webhook signature validation disabled")
        return

    # Get signature header (SignalWire uses X-SignalWire-Signature)
    signature = request.headers.get("X-SignalWire-Signature")

    # Also check X-Twilio-Signature for compatibility
    if not signature:
        signature = request.headers.get("X-Twilio-Signature")

    # Log missing signature
    if not signature:
        logger.warning(
            f"Webhook authentication failed - Missing signature header, "
            f"IP: {client_ip}, Path: {path}, "
            f"Headers: X-SignalWire-Signature=None, X-Twilio-Signature=None"
        )
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Missing signature header",
        )

    # Read and cache the body for validation
    body = await request.body()

    # Validate signature
    if not validate_signalwire_signature(
        request=request,
        body=body,
        signature=signature,
        auth_token=config.SIGNALWIRE_TOKEN,
    ):
        logger.warning(
            f"Webhook authentication failed - Invalid signature, "
            f"IP: {client_ip}, Path: {path}, "
            f"Signature: {signature[:20]}..."
            if len(signature) > 20
            else f"Signature: {signature}"
        )
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Invalid signature",
        )

    logger.debug(f"Webhook signature verified - IP: {client_ip}, Path: {path}")


def _format_callback_number(number: str) -> str:
    """
    Format a phone number for voicemail with spaces for TTS readability.

    Args:
        number: Raw phone number string (e.g., "7864435511")

    Returns:
        Formatted string with spaces (e.g., "7 8 6, 4 4 3, 5 5 1 1")
    """
    # Remove any non-digit characters
    digits = "".join(c for c in number if c.isdigit())
    # Format as "X X X, X X X, X X X X" for 10-digit numbers
    if len(digits) == 10:
        return (
            f"{' '.join(digits[:3])}, {' '.join(digits[3:6])}, {' '.join(digits[6:])}"
        )
    # Fallback: just space out all digits
    return " ".join(digits)


def _create_error_response(call_sid: Optional[str] = None) -> VoiceResponse:
    """
    Create a standardized error response for webhook failures.

    Args:
        call_sid: Optional call SID for logging context

    Returns:
        VoiceResponse with error message and hangup
    """
    response = VoiceResponse()
    response.say("We encountered a technical issue. Goodbye.", voice="Polly.Amy")
    response.hangup()
    return response


@router.post("/outbound", dependencies=[Depends(verify_signature)])
async def voice_outbound(request: Request) -> Response:
    """
    Handle outbound call connection webhook with AMD detection.

    Called by SignalWire when an outbound call connects. Checks AMD result:
    - If machine/voicemail → plays personalized voicemail message and hangs up
    - If human → connects to bot via media stream for live conversation

    Args:
        request: FastAPI Request object containing webhook data

    Returns:
        Response with LaML XML content
    """
    start_time = time.time()
    call_sid = None
    config = get_config()

    try:
        # Parse form data from SignalWire webhook
        form_data = await request.form()
        call_sid = str(form_data.get("CallSid", ""))
        from_number = str(form_data.get("From", ""))
        to_number = str(form_data.get("To", ""))
        call_status = str(form_data.get("CallStatus", ""))
        answered_by = str(
            form_data.get("AnsweredBy", "")
        )  # AMD result: human, machine, machine_start, etc.

        # Get variables from URL query parameters (passed during originate)
        query_params = dict(request.query_params)
        agent_id = query_params.get("agent_id")
        lead_id = query_params.get("LEAD_ID") or query_params.get("lead_id")
        lead_name = query_params.get("lead_name", "")
        first_name = query_params.get("first_name", "")
        business_name = query_params.get("business_name", "")

        # If first_name not provided, extract from lead_name
        if not first_name and lead_name:
            first_name = lead_name.split()[0] if lead_name else "there"
        first_name = first_name or "there"
        business_name = business_name or "your business"

        logger.info(
            f"Outbound call webhook - CallSid: {call_sid}, "
            f"From: {from_number}, To: {to_number}, Status: {call_status}, "
            f"AnsweredBy: {answered_by}, AgentID: {agent_id}, FirstName: {first_name}"
        )

        # Create LaML response
        response = VoiceResponse()

        # Check if it's a voicemail/answering machine
        is_machine = answered_by and answered_by.lower().startswith("machine")

        if is_machine:
            # Voicemail detected - play personalized message then hang up
            logger.info(f"Voicemail detected for call {call_sid} - leaving message")

            # Get formatted callback number from config
            callback_formatted = _format_callback_number(config.CALLBACK_NUMBER)

            # Personalized voicemail message
            vm_message = (
                f"{first_name}, Ava, Fund Express. "
                f"I just looked at {business_name} — I can either cut your daily payment big time "
                f"or stack new cash on top this week. Numbers are stupid good. "
                f"Call me back when you got 60 seconds. This number. {callback_formatted}, "
                f"again, {callback_formatted}."
            )

            response.say(vm_message, voice="Polly.Amy")
            response.hangup()

            logger.info(f"Voicemail message queued for call {call_sid}")

        else:
            # Human answered (or AMD not triggered) - connect to bot
            logger.info(f"Human detected for call {call_sid} - connecting to bot")

            # Check if AVR bots are enabled (use Asterisk/AudioSocket)
            use_avr = config.USE_AVR_BOTS if hasattr(config, "USE_AVR_BOTS") else False

            if use_avr:
                # Route to Asterisk via SIP for AVR bot handling
                logger.info(f"Routing call {call_sid} to Asterisk AVR bot")

                # Store call config for AVR bot to fetch
                try:
                    import httpx

                    avr_config_url = f"{config.WEBHOOK_BASE_URL}/avr/config"
                    config_data = {
                        "call_id": call_sid,
                        "agent_id": agent_id,
                        "agent_name": f"Agent {agent_id}" if agent_id else "Default",
                        "systemPrompt": None,  # Will be loaded from agent settings
                        "voice": "aura-asteria-en",
                        "temperature": 0.7,
                    }

                    # Load agent prompt if agent_id provided
                    if agent_id:
                        try:
                            from utils.storage import get_db

                            db = get_db()
                            agent = db.get_agent(int(agent_id))
                            if agent:
                                config_data["agent_name"] = agent.get(
                                    "name", f"Agent {agent_id}"
                                )
                                config_data["systemPrompt"] = agent.get("prompt")
                                config_data["voice"] = agent.get(
                                    "voice_model", "aura-asteria-en"
                                )
                                config_data["temperature"] = agent.get(
                                    "temperature", 0.7
                                )

                                # Variable substitution
                                if config_data["systemPrompt"]:
                                    config_data["systemPrompt"] = config_data[
                                        "systemPrompt"
                                    ].replace("{{first_name}}", first_name)
                                    config_data["systemPrompt"] = config_data[
                                        "systemPrompt"
                                    ].replace("{{lead_name}}", lead_name or first_name)
                                    config_data["systemPrompt"] = config_data[
                                        "systemPrompt"
                                    ].replace("{{business_name}}", business_name)
                        except Exception as e:
                            logger.warning(f"Failed to load agent config: {e}")

                    # Post config (fire and forget)
                    async with httpx.AsyncClient() as client:
                        await client.post(avr_config_url, json=config_data, timeout=2.0)
                        logger.info(f"Stored AVR config for call {call_sid}")
                except Exception as e:
                    logger.warning(f"Failed to store AVR config: {e}")

                # Use SIP Dial to route to Asterisk
                # The SIP trunk should be configured in SignalWire pointing to Asterisk
                asterisk_sip = (
                    config.ASTERISK_SIP_URI
                    if hasattr(config, "ASTERISK_SIP_URI")
                    else "sip:9092@3.151.198.109"
                )

                # Dial extension 9092 (primary AVR bot) via Asterisk
                from signalwire.voice_response import Dial, Sip

                dial = Dial(timeout=30, caller_id=from_number)
                dial.sip(asterisk_sip)
                response.append(dial)

                logger.info(f"SIP dial to Asterisk for call {call_sid}: {asterisk_sip}")
            else:
                # Use Python VoiceBot via WebSocket media stream (original behavior)
                # Get the host from the request to build WebSocket URL
                host = request.headers.get("host", request.url.hostname)

                # Build WebSocket stream URL with parameters
                stream_url = f"wss://{host}/media/stream/{call_sid}"
                stream_params = []
                if agent_id:
                    stream_params.append(f"agent_id={agent_id}")
                if lead_name:
                    stream_params.append(f"lead_name={quote(lead_name)}")
                if business_name and business_name != "your business":
                    stream_params.append(f"business_name={quote(business_name)}")
                if to_number:
                    stream_params.append(f"to_number={quote(to_number)}")  # For SMS
                if lead_id:
                    stream_params.append(f"lead_id={lead_id}")  # For call history
                # Get campaign_id from query params
                campaign_id = query_params.get("CAMPAIGN_ID") or query_params.get(
                    "campaign_id"
                )
                if campaign_id:
                    stream_params.append(
                        f"campaign_id={campaign_id}"
                    )  # For call history
                stream_params.append(
                    "call_type=human"
                )  # Mark as human for SMS eligibility

                if stream_params:
                    stream_url += "?" + "&".join(stream_params)

                # Start bidirectional media stream
                connect = Connect()
                connect.stream(url=stream_url)
                response.append(connect)

                logger.info(
                    f"Starting media stream for call {call_sid} at {stream_url}"
                )

        # Log request timing
        elapsed_ms = (time.time() - start_time) * 1000
        if elapsed_ms > WEBHOOK_SLA_MS:
            logger.warning(
                f"Webhook /outbound exceeded SLA: {elapsed_ms:.1f}ms (limit: {WEBHOOK_SLA_MS}ms), "
                f"call_sid={call_sid}"
            )
        else:
            logger.debug(
                f"Webhook /outbound completed in {elapsed_ms:.1f}ms, call_sid={call_sid}"
            )

        # Return XML response
        return Response(content=str(response), media_type="application/xml")

    except Exception as e:
        logger.exception(f"Error handling outbound call webhook: call_sid={call_sid}")

        # Return error response with message and hangup
        response = _create_error_response(call_sid)
        return Response(content=str(response), media_type="application/xml")


@router.post("/status", dependencies=[Depends(verify_signature)])
async def voice_status(request: Request) -> Response:
    """
    Handle call status callback webhook.

    Called by SignalWire when call state changes (ringing, answered, completed, etc.).
    Logs the status changes and can be used to update call tracking systems.

    Args:
        request: FastAPI Request object containing webhook data

    Returns:
        Empty 200 OK response
    """
    start_time = time.time()
    call_sid = None

    try:
        # Parse form data from SignalWire webhook
        form_data = await request.form()
        call_sid = str(form_data.get("CallSid", ""))
        call_status = str(form_data.get("CallStatus", ""))
        from_number = str(form_data.get("From", ""))
        to_number = str(form_data.get("To", ""))
        direction = str(form_data.get("Direction", ""))
        duration = form_data.get("CallDuration")
        duration_str = str(duration) if duration else ""

        # Log call status update
        logger.info(
            f"Call status update - CallSid: {call_sid}, Status: {call_status}, "
            f"From: {from_number}, To: {to_number}, Direction: {direction}, "
            f"Duration: {duration_str}s"
        )

        # Get optional query params for tracking
        query_params = dict(request.query_params)
        lead_id_str = query_params.get("lead_id")
        campaign_id_str = query_params.get("campaign_id")
        lead_name = query_params.get("lead_name")

        lead_id = int(lead_id_str) if lead_id_str else None
        campaign_id = int(campaign_id_str) if campaign_id_str else None

        # Notify dialer of call status change for real-time state sync
        # This is critical for keeping dialer bot states in sync with actual call states
        try:
            from core.dialer import handle_call_status_update

            duration_int = int(duration_str) if duration_str else 0
            handle_call_status_update(call_sid, call_status, duration_int)
        except ImportError:
            logger.debug("Dialer not available for status sync")
        except Exception as e:
            logger.warning(f"Failed to notify dialer of status change: {e}")

        # Emit real-time events based on status (for dashboard WebSocket clients)
        if call_status == "ringing":
            logger.info(f"Call {call_sid} is ringing")
            emit_call_ringing(
                call_sid=call_sid,
                from_number=from_number,
                to_number=to_number,
                campaign_id=campaign_id,
                lead_id=lead_id,
                lead_name=lead_name,
            )
        elif call_status == "in-progress":
            logger.info(f"Call {call_sid} answered and in progress")
            emit_call_answered(
                call_sid=call_sid,
                from_number=from_number,
                to_number=to_number,
                answered_by="human",
                campaign_id=campaign_id,
                lead_id=lead_id,
            )
        elif call_status == "completed":
            logger.info(f"Call {call_sid} completed after {duration_str}s")
            duration_int = int(duration_str) if duration_str else 0
            emit_call_ended(
                call_sid=call_sid,
                disposition="completed",
                duration_seconds=duration_int,
                from_number=from_number,
                to_number=to_number,
                campaign_id=campaign_id,
                lead_id=lead_id,
            )
        elif call_status == "busy":
            logger.warning(f"Call {call_sid} received busy signal")
            emit_call_ended(
                call_sid=call_sid,
                disposition="busy",
                duration_seconds=0,
                from_number=from_number,
                to_number=to_number,
                campaign_id=campaign_id,
                lead_id=lead_id,
            )
        elif call_status == "failed":
            logger.error(f"Call {call_sid} failed")
            emit_call_ended(
                call_sid=call_sid,
                disposition="failed",
                duration_seconds=0,
                from_number=from_number,
                to_number=to_number,
                campaign_id=campaign_id,
                lead_id=lead_id,
            )
        elif call_status == "no-answer":
            logger.warning(f"Call {call_sid} - no answer")
            emit_call_ended(
                call_sid=call_sid,
                disposition="no-answer",
                duration_seconds=0,
                from_number=from_number,
                to_number=to_number,
                campaign_id=campaign_id,
                lead_id=lead_id,
            )

        # Log request timing
        elapsed_ms = (time.time() - start_time) * 1000
        if elapsed_ms > WEBHOOK_SLA_MS:
            logger.warning(
                f"Webhook /status exceeded SLA: {elapsed_ms:.1f}ms (limit: {WEBHOOK_SLA_MS}ms), "
                f"call_sid={call_sid}"
            )
        else:
            logger.debug(
                f"Webhook /status completed in {elapsed_ms:.1f}ms, call_sid={call_sid}"
            )

        return Response(status_code=200)

    except Exception as e:
        logger.exception(f"Error handling status callback: call_sid={call_sid}")
        return Response(status_code=200)


@router.post("/amd", dependencies=[Depends(verify_signature)])
async def voice_amd(request: Request) -> Response:
    """
    Async AMD webhook - called when SignalWire finishes detection.

    If machine → play full personalized voicemail then hang up automatically.
    If human → connect to bot immediately for live conversation.

    Args:
        request: FastAPI Request object containing webhook data

    Returns:
        Response with LaML XML content
    """
    start_time = time.time()
    call_sid = None
    config = get_config()

    try:
        # Parse form data from SignalWire webhook
        form_data = await request.form()
        call_sid = str(form_data.get("CallSid", ""))
        answered_by = str(
            form_data.get("AnsweredBy", "")
        )  # "human", "machine", "machine_start", "machine_end_beep", etc.
        from_number = str(form_data.get("From", ""))
        to_number = str(form_data.get("To", ""))

        # Get lead variables from URL query parameters (passed during originate)
        query_params = dict(request.query_params)
        agent_id = query_params.get("agent_id")
        lead_name = query_params.get("lead_name", "")
        # Get first_name - use lead_name's first word if first_name not provided
        first_name = query_params.get("first_name", "")
        if not first_name and lead_name:
            first_name = lead_name.split()[0] if lead_name else "there"
        first_name = first_name or "there"
        business_name = query_params.get("business_name", "your business")

        logger.info(
            f"AMD callback - CallSid: {call_sid}, AnsweredBy: {answered_by}, "
            f"From: {from_number}, To: {to_number}, FirstName: {first_name}, Business: {business_name}"
        )

        # Create LaML response
        response = VoiceResponse()

        # Check if it's a machine/voicemail (machine, machine_start, machine_end_beep, machine_end_silence, etc.)
        is_machine = answered_by and answered_by.lower().startswith("machine")

        if is_machine:
            # Voicemail detected - play personalized message then hang up automatically
            logger.info(f"Voicemail detected for call {call_sid} - leaving message")

            # Get formatted callback number from config
            callback_formatted = _format_callback_number(config.CALLBACK_NUMBER)

            # Personalized voicemail message with lead's name and business
            vm_message = (
                f"{first_name}, Ava, Fund Express. "
                f"I just looked at {business_name} — I can either cut your daily payment big time "
                f"or stack new cash on top this week. Numbers are stupid good. "
                f"Call me back when you got 60 seconds. This number. {callback_formatted}, "
                f"again, {callback_formatted}."
            )

            # Use Polly.Amy for natural-sounding voicemail (British accent, professional)
            response.say(vm_message, voice="Polly.Amy")

            # Hang up automatically after message finishes
            response.hangup()

            logger.info(f"Voicemail message queued for call {call_sid}")

        else:
            # Human detected (or unknown) - connect to bot for live conversation
            logger.info(f"Human detected for call {call_sid}, connecting to bot")

            # Get the host from the request to build WebSocket URL
            host = request.headers.get("host", request.url.hostname)
            stream_url = f"wss://{host}/media/stream/{call_sid}"

            # Pass agent_id, lead_name, business_name, to_number, and is_human flag to stream
            stream_params = []
            if agent_id:
                stream_params.append(f"agent_id={agent_id}")
            if lead_name:
                stream_params.append(f"lead_name={quote(lead_name)}")
            if business_name and business_name != "your business":
                stream_params.append(f"business_name={quote(business_name)}")
            if to_number:
                stream_params.append(f"to_number={quote(to_number)}")  # For SMS
            # Mark as human call so bot knows it can send SMS
            stream_params.append("call_type=human")

            if stream_params:
                stream_url += "?" + "&".join(stream_params)

            # Start bidirectional media stream for live bot conversation
            connect = Connect()
            connect.stream(url=stream_url)
            response.append(connect)

        # Log request timing
        elapsed_ms = (time.time() - start_time) * 1000
        if elapsed_ms > WEBHOOK_SLA_MS:
            logger.warning(
                f"Webhook /amd exceeded SLA: {elapsed_ms:.1f}ms (limit: {WEBHOOK_SLA_MS}ms), "
                f"call_sid={call_sid}"
            )
        else:
            logger.debug(
                f"Webhook /amd completed in {elapsed_ms:.1f}ms, call_sid={call_sid}"
            )

        # Return XML response
        return Response(content=str(response), media_type="application/xml")

    except Exception as e:
        logger.exception(f"Error handling AMD callback: call_sid={call_sid}")

        # Return error response with message and hangup
        response = _create_error_response(call_sid)
        return Response(content=str(response), media_type="application/xml")


@router.post("/recording", dependencies=[Depends(verify_signature)])
async def voice_recording(request: Request) -> Response:
    """
    Recording status webhook - called when a call recording is completed.

    Stores the recording URL in the call history database.

    Args:
        request: FastAPI Request object containing recording data

    Returns:
        Response with 200 status
    """
    try:
        form_data = await request.form()
        call_sid = str(form_data.get("CallSid", ""))
        recording_url = str(form_data.get("RecordingUrl", ""))
        recording_sid = str(form_data.get("RecordingSid", ""))
        recording_duration = form_data.get("RecordingDuration", 0)
        recording_status = str(form_data.get("RecordingStatus", ""))

        logger.info(
            f"Recording callback - CallSid: {call_sid}, Status: {recording_status}, "
            f"Duration: {recording_duration}s, URL: {recording_url}"
        )

        if recording_status == "completed" and recording_url:
            # Update call history with recording URL
            try:
                from utils.storage import DatabaseManager

                db = DatabaseManager()

                # Find and update the call record
                with db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "UPDATE call_history SET recording_url = ? WHERE call_sid = ?",
                        (recording_url, call_sid),
                    )
                    if cursor.rowcount > 0:
                        logger.info(f"Updated recording URL for call {call_sid}")
                    else:
                        logger.warning(f"No call record found for {call_sid}")
            except Exception as e:
                logger.error(f"Failed to update recording URL: {e}")

        return Response(status_code=200)

    except Exception as e:
        logger.exception(f"Error handling recording callback")
        return Response(status_code=200)


@router.get("/health")
async def health_check() -> Dict[str, str]:
    """
    Health check endpoint for voice webhooks.

    Returns:
        Dict with status message
    """
    return {"status": "healthy", "service": "voice-webhooks"}
