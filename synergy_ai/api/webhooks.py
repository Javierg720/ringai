"""
FastAPI webhook server for SignalWire voice callbacks.

This module handles incoming webhook requests from SignalWire for voice calls,
including outbound call connections, call status updates, and AMD callbacks.
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, Request, Response
from signalwire.voice_response import VoiceResponse, Connect, Stream

# Configure logging
logger = logging.getLogger(__name__)

# Create FastAPI router (no prefix - added by server.py)
router = APIRouter(tags=["voice"])


@router.post("/outbound")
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
    try:
        # Parse form data from SignalWire webhook
        form_data = await request.form()
        call_sid = form_data.get("CallSid")
        from_number = form_data.get("From")
        to_number = form_data.get("To")
        call_status = form_data.get("CallStatus")
        answered_by = form_data.get("AnsweredBy", "")  # AMD result: human, machine, machine_start, etc.

        # Get variables from URL query parameters (passed during originate)
        query_params = dict(request.query_params)
        agent_id = query_params.get("agent_id")
        lead_id = query_params.get("lead_id")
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

            # Personalized voicemail message
            vm_message = (
                f"{first_name}, Ava, Fund Express. "
                f"I just looked at {business_name} — I can either cut your daily payment big time "
                f"or stack new cash on top this week. Numbers are stupid good. "
                f"Call me back when you got 60 seconds. This number. 7 8 6, 4 4 3, 5 5 1 1, "
                f"again, 7 8 6, 4 4 3, 5 5 1 1."
            )

            response.say(vm_message, voice="Polly.Amy")
            response.hangup()

            logger.info(f"Voicemail message queued for call {call_sid}")

        else:
            # Human answered (or AMD not triggered) - connect to bot
            logger.info(f"Human detected for call {call_sid} - connecting to bot")

            # Get the host from the request to build WebSocket URL
            host = request.headers.get("host", request.url.hostname)

            # Build WebSocket stream URL with parameters
            stream_url = f"wss://{host}/media/stream/{call_sid}"
            stream_params = []
            if agent_id:
                stream_params.append(f"agent_id={agent_id}")
            if lead_name:
                from urllib.parse import quote
                stream_params.append(f"lead_name={quote(lead_name)}")
            if to_number:
                stream_params.append(f"to_number={quote(to_number)}")  # For SMS
            stream_params.append("call_type=human")  # Mark as human for SMS eligibility

            if stream_params:
                stream_url += "?" + "&".join(stream_params)

            # Start bidirectional media stream
            connect = Connect()
            connect.stream(url=stream_url)
            response.append(connect)

            logger.info(f"Starting media stream for call {call_sid} at {stream_url}")

        # Return XML response
        return Response(
            content=str(response),
            media_type="application/xml"
        )

    except Exception as e:
        logger.error(f"Error handling outbound call webhook: {e}", exc_info=True)

        # Return empty response on error to avoid call failure
        response = VoiceResponse()
        return Response(
            content=str(response),
            media_type="application/xml"
        )


@router.post("/status")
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
    try:
        # Parse form data from SignalWire webhook
        form_data = await request.form()
        call_sid = form_data.get("CallSid")
        call_status = form_data.get("CallStatus")
        from_number = form_data.get("From")
        to_number = form_data.get("To")
        direction = form_data.get("Direction")
        duration = form_data.get("CallDuration")

        # Log call status update
        logger.info(
            f"Call status update - CallSid: {call_sid}, Status: {call_status}, "
            f"From: {from_number}, To: {to_number}, Direction: {direction}, "
            f"Duration: {duration}s"
        )

        # Additional status-specific logging
        if call_status == "ringing":
            logger.info(f"Call {call_sid} is ringing")
        elif call_status == "in-progress":
            logger.info(f"Call {call_sid} answered and in progress")
        elif call_status == "completed":
            logger.info(f"Call {call_sid} completed after {duration}s")
        elif call_status == "busy":
            logger.warning(f"Call {call_sid} received busy signal")
        elif call_status == "failed":
            logger.error(f"Call {call_sid} failed")
        elif call_status == "no-answer":
            logger.warning(f"Call {call_sid} - no answer")

        # TODO: Update call tracking database/system here
        # Example: await update_call_status(call_sid, call_status, duration)

        return Response(status_code=200)

    except Exception as e:
        logger.error(f"Error handling status callback: {e}", exc_info=True)
        return Response(status_code=200)


@router.post("/amd")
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
    try:
        # Parse form data from SignalWire webhook
        form_data = await request.form()
        call_sid = form_data.get("CallSid")
        answered_by = form_data.get("AnsweredBy")  # "human", "machine", "machine_start", "machine_end_beep", etc.
        from_number = form_data.get("From")
        to_number = form_data.get("To")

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

            # Personalized voicemail message with lead's name and business
            vm_message = (
                f"{first_name}, Ava, Fund Express. "
                f"I just looked at {business_name} — I can either cut your daily payment big time "
                f"or stack new cash on top this week. Numbers are stupid good. "
                f"Call me back when you got 60 seconds. This number. 7 8 6, 4 4 3, 5 5 1 1, "
                f"again, 7 8 6, 4 4 3, 5 5 1 1."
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

            # Pass agent_id, lead_name, to_number, and is_human flag to stream
            stream_params = []
            if agent_id:
                stream_params.append(f"agent_id={agent_id}")
            if lead_name:
                from urllib.parse import quote
                stream_params.append(f"lead_name={quote(lead_name)}")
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

        # Return XML response
        return Response(
            content=str(response),
            media_type="application/xml"
        )

    except Exception as e:
        logger.error(f"Error handling AMD callback: {e}", exc_info=True)

        # Return empty response on error to avoid call failure
        response = VoiceResponse()
        return Response(
            content=str(response),
            media_type="application/xml"
        )


@router.get("/health")
async def health_check() -> Dict[str, str]:
    """
    Health check endpoint for voice webhooks.

    Returns:
        Dict with status message
    """
    return {"status": "healthy", "service": "voice-webhooks"}
