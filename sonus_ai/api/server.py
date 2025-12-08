"""
Sonus AI API Server
FastAPI server for SignalWire webhooks and WebSocket media streams.

Includes real-time event broadcasting via WebSocket for dashboard updates.
"""

import asyncio
import json
import os
import uuid
import uvicorn
import logging
from contextlib import asynccontextmanager
from typing import Optional, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.websockets import WebSocketState

from api.webhooks import router as voice_router
from api.media_stream import router as media_router
from api.browser_test import router as browser_test_router
from api.events import EventBroadcaster, EventType, Event
from api.middleware import (
    APIKeyMiddleware,
    RateLimitMiddleware,
    RequestTimingMiddleware,
)
from utils.config import get_config

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
log = logging.getLogger(__name__)

# Graceful shutdown configuration
GRACEFUL_SHUTDOWN_TIMEOUT = 30  # Maximum seconds to wait for calls to complete
SHUTDOWN_POLL_INTERVAL = 1  # Seconds between active call checks

# Server state for graceful shutdown
_accepting_new_calls = True


def is_accepting_new_calls() -> bool:
    """Check if server is accepting new calls."""
    return _accepting_new_calls


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown.
    Replaces deprecated @app.on_event() decorators.
    """
    global _accepting_new_calls

    # === STARTUP ===
    config = get_config()
    log.info("=" * 50)
    log.info("Sonus AI API Server Starting")
    log.info("=" * 50)
    log.info(f"SignalWire Space: {config.SIGNALWIRE_SPACE}")
    log.info(f"Webhook Base URL: {config.WEBHOOK_BASE_URL}")
    log.info(f"Master Number: {config.MASTER_NUMBER}")
    log.info("=" * 50)

    _accepting_new_calls = True

    # Start periodic cleanup task for expired calls
    from api.media_stream import start_periodic_cleanup

    await start_periodic_cleanup()

    # === PRE-WARM CONNECTIONS FOR LOW LATENCY ===
    # These run in parallel to eliminate cold-start latency on first call
    log.info("Pre-warming connections for low-latency calls...")
    try:
        from core.voice_bot import prewarm_tts_connection, get_global_httpx_client

        # Pre-warm TTS HTTP connection (eliminates ~200ms on first call)
        await prewarm_tts_connection()

        # Ensure global HTTP client is initialized
        await get_global_httpx_client()

        log.info("Connection pre-warming complete - ready for low-latency calls")
    except Exception as e:
        log.warning(f"Pre-warming failed (non-critical): {e}")

    yield  # Server is running

    # === SHUTDOWN ===
    log.info("=" * 50)
    log.info("Sonus AI API Server shutting down - starting graceful shutdown")
    log.info("=" * 50)

    # Step 1: Stop accepting new calls and periodic cleanup
    _accepting_new_calls = False
    log.info("Stopped accepting new calls")

    # Stop periodic cleanup task
    from api.media_stream import stop_periodic_cleanup

    await stop_periodic_cleanup()

    # Step 2: Wait for active calls to complete (with timeout)
    from api.media_stream import get_active_call_count, force_cleanup_all_calls

    start_time = asyncio.get_event_loop().time()
    active_calls = get_active_call_count()

    if active_calls > 0:
        log.info(
            f"Waiting for {active_calls} active call(s) to complete (timeout: {GRACEFUL_SHUTDOWN_TIMEOUT}s)"
        )

    while active_calls > 0:
        elapsed = asyncio.get_event_loop().time() - start_time

        if elapsed >= GRACEFUL_SHUTDOWN_TIMEOUT:
            log.warning(
                f"Graceful shutdown timeout reached with {active_calls} active call(s)"
            )
            break

        remaining = GRACEFUL_SHUTDOWN_TIMEOUT - elapsed
        log.info(
            f"Shutdown progress: {active_calls} active call(s), {remaining:.1f}s remaining"
        )

        await asyncio.sleep(SHUTDOWN_POLL_INTERVAL)
        active_calls = get_active_call_count()

    # Step 3: Force cleanup any remaining calls
    final_count = get_active_call_count()
    if final_count > 0:
        log.warning(f"Force cleaning up {final_count} remaining call(s)")
        await force_cleanup_all_calls()

    # Step 4: Shutdown event broadcaster
    try:
        broadcaster = EventBroadcaster.get_instance_sync()
        await broadcaster.shutdown()
        log.info("Event broadcaster shutdown complete")
    except Exception as e:
        log.error(f"Error shutting down event broadcaster: {e}")

    log.info("Graceful shutdown complete")
    log.info("=" * 50)


# Create FastAPI app with lifespan
app = FastAPI(
    title="Sonus AI API",
    description="SignalWire voice webhooks and media streaming for AI dialer",
    version="1.0.0",
    lifespan=lifespan,
)

# Security: CORS middleware
# NOTE: allow_credentials=True requires specific origins (not "*")
# In production, set CORS_ALLOWED_ORIGINS environment variable
_allowed_origins = os.environ.get(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:3000,http://localhost:8501,http://127.0.0.1:3000,http://127.0.0.1:8501",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Security: Request timing middleware (outermost - runs first)
app.add_middleware(RequestTimingMiddleware)

# Security: Rate limiting middleware
app.add_middleware(RateLimitMiddleware, requests_per_minute=120)

# Security: API key authentication middleware (innermost - runs last)
app.add_middleware(APIKeyMiddleware, api_key=get_config().API_SECRET_KEY)

# Include routers
app.include_router(voice_router, prefix="/voice", tags=["voice"])
app.include_router(media_router, prefix="/media", tags=["media"])
app.include_router(browser_test_router, prefix="/media", tags=["browser-test"])


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "Sonus AI API", "version": "1.0.0"}


@app.get("/health")
async def health():
    """Detailed health check with system metrics."""
    import psutil
    from api.media_stream import get_active_call_count

    broadcaster = EventBroadcaster.get_instance_sync()

    # System metrics
    cpu_percent = psutil.cpu_percent(interval=None)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    # Process metrics
    process = psutil.Process()
    process_memory = process.memory_info()

    return {
        "status": "healthy",
        "accepting_calls": _accepting_new_calls,
        "active_calls": get_active_call_count(),
        "signalwire_configured": bool(get_config().SIGNALWIRE_PROJECT_ID),
        "event_subscribers": broadcaster.subscriber_count,
        "system": {
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_available_mb": memory.available // (1024 * 1024),
            "disk_percent": disk.percent,
            "disk_free_gb": disk.free // (1024 * 1024 * 1024),
        },
        "process": {
            "memory_rss_mb": process_memory.rss // (1024 * 1024),
            "memory_vms_mb": process_memory.vms // (1024 * 1024),
            "threads": process.num_threads(),
            "open_files": len(process.open_files()),
        },
    }


@app.get("/health/live")
async def health_live():
    """Kubernetes liveness probe - is the server running?"""
    return {"status": "alive"}


@app.get("/health/ready")
async def health_ready():
    """Kubernetes readiness probe - is the server ready to accept traffic?"""
    from api.media_stream import get_active_call_count

    # Check if we're accepting new calls
    if not _accepting_new_calls:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "shutdown_in_progress"},
        )

    # Check SignalWire configuration
    config = get_config()
    if not config.SIGNALWIRE_PROJECT_ID:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "signalwire_not_configured"},
        )

    return {
        "status": "ready",
        "active_calls": get_active_call_count(),
    }


@app.websocket("/events")
async def events_websocket(
    websocket: WebSocket,
    events: Optional[str] = Query(
        None, description="Comma-separated event types to subscribe to"
    ),
    campaigns: Optional[str] = Query(
        None, description="Comma-separated campaign IDs to filter"
    ),
    calls: Optional[str] = Query(
        None, description="Comma-separated call SIDs to filter"
    ),
):
    """
    WebSocket endpoint for real-time dashboard events.

    Connect to receive live updates about calls and campaigns.

    Query Parameters:
        events: Comma-separated list of event types (e.g., "call.ringing,call.ended")
                Valid types: call.ringing, call.answered, call.transcript, call.ended,
                            campaign.stats, campaign.started, campaign.paused
        campaigns: Comma-separated campaign IDs to filter (e.g., "1,2,3")
        calls: Comma-separated call SIDs to filter

    Message Format (sent to client):
        {
            "type": "call.ringing",
            "timestamp": "2024-01-01T12:00:00.000Z",
            "data": { ... event-specific payload ... }
        }

    Client can send:
        {"type": "ping"} - Server responds with {"type": "pong"}
        {"type": "subscribe", "events": ["call.ringing"]} - Update subscription

    Example:
        ws://localhost:8080/events?events=call.ringing,call.answered
    """
    await websocket.accept()

    # Generate unique subscriber ID
    subscriber_id = f"dashboard-{uuid.uuid4().hex[:12]}"

    # Parse event filter
    event_filter: Optional[Set[EventType]] = None
    if events:
        event_filter = set()
        for event_name in events.split(","):
            event_name = event_name.strip()
            try:
                event_filter.add(EventType(event_name))
            except ValueError:
                log.warning(f"Unknown event type in subscription: {event_name}")

    # Parse campaign filter
    campaign_filter: Optional[Set[int]] = None
    if campaigns:
        campaign_filter = set()
        for cid in campaigns.split(","):
            try:
                campaign_filter.add(int(cid.strip()))
            except ValueError:
                log.warning(f"Invalid campaign ID in filter: {cid}")

    # Parse call filter
    call_filter: Optional[Set[str]] = None
    if calls:
        call_filter = set(c.strip() for c in calls.split(",") if c.strip())

    # Get broadcaster and subscribe
    broadcaster = await EventBroadcaster.get_instance()
    subscriber = await broadcaster.subscribe(
        subscriber_id=subscriber_id,
        event_filter=event_filter,
        campaign_filter=campaign_filter,
        call_filter=call_filter,
    )

    log.info(
        f"Dashboard WebSocket connected: {subscriber_id} "
        f"(events={events}, campaigns={campaigns})"
    )

    # Send connection acknowledgment
    ack_event = Event(
        type=EventType.CONNECTION_ACK,
        data={
            "subscriber_id": subscriber_id,
            "filters": {
                "events": [e.value for e in event_filter] if event_filter else None,
                "campaigns": list(campaign_filter) if campaign_filter else None,
                "calls": list(call_filter) if call_filter else None,
            },
        },
    )
    try:
        await websocket.send_text(ack_event.to_json())
    except Exception as e:
        log.error(f"Failed to send connection ack: {e}")

    # Task to receive client messages (ping/pong, subscription updates)
    async def receive_messages():
        try:
            while True:
                data = await websocket.receive_text()
                try:
                    msg = json.loads(data)
                    msg_type = msg.get("type", "")

                    if msg_type == "ping":
                        # Respond to ping with pong
                        await websocket.send_text(
                            json.dumps(
                                {
                                    "type": "pong",
                                    "timestamp": Event(
                                        type=EventType.HEARTBEAT, data={}
                                    ).timestamp,
                                }
                            )
                        )
                    elif msg_type == "subscribe":
                        # Dynamic subscription update
                        new_events = msg.get("events", [])
                        if new_events:
                            subscriber.event_filter = set()
                            for e in new_events:
                                try:
                                    subscriber.event_filter.add(EventType(e))
                                except ValueError:
                                    pass
                            log.info(
                                f"Updated subscription for {subscriber_id}: {new_events}"
                            )
                    else:
                        log.debug(
                            f"Unknown message type from {subscriber_id}: {msg_type}"
                        )

                except json.JSONDecodeError:
                    log.warning(f"Invalid JSON from {subscriber_id}: {data[:100]}")

        except WebSocketDisconnect:
            pass
        except Exception as e:
            log.debug(f"Receive task ended for {subscriber_id}: {e}")

    # Task to send events to client
    async def send_events():
        HEARTBEAT_INTERVAL = 30  # Send heartbeat every 30 seconds

        try:
            while True:
                # Wait for next event with timeout for heartbeat
                event = await subscriber.get(timeout=HEARTBEAT_INTERVAL)

                if event is None:
                    # Timeout - send heartbeat to keep connection alive
                    if websocket.client_state == WebSocketState.CONNECTED:
                        try:
                            heartbeat = Event(
                                type=EventType.HEARTBEAT,
                                data={"subscriber_id": subscriber_id},
                            )
                            await websocket.send_text(heartbeat.to_json())
                        except Exception:
                            break
                else:
                    # Send event to client
                    if websocket.client_state == WebSocketState.CONNECTED:
                        try:
                            await websocket.send_text(event.to_json())
                        except Exception as e:
                            log.error(f"Failed to send event to {subscriber_id}: {e}")
                            break
                    else:
                        break

        except Exception as e:
            log.debug(f"Send task ended for {subscriber_id}: {e}")

    # Run both tasks concurrently
    receive_task = asyncio.create_task(receive_messages())
    send_task = asyncio.create_task(send_events())

    try:
        # Wait for either task to complete (connection closed)
        done, pending = await asyncio.wait(
            [receive_task, send_task], return_when=asyncio.FIRST_COMPLETED
        )

        # Cancel remaining tasks
        for task in pending:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    except Exception as e:
        log.error(f"Error in events WebSocket for {subscriber_id}: {e}")

    finally:
        # Clean up subscription
        await broadcaster.unsubscribe(subscriber_id)

        # Close WebSocket if still open
        if websocket.client_state == WebSocketState.CONNECTED:
            try:
                await websocket.close()
            except Exception:
                pass

        log.info(f"Dashboard WebSocket disconnected: {subscriber_id}")


@app.get("/events/stats")
async def events_stats():
    """Get event broadcaster statistics."""
    broadcaster = await EventBroadcaster.get_instance()
    return broadcaster.stats


# ==================== CALL TAKEOVER API ====================


@app.post("/calls/{call_sid}/takeover")
async def takeover_call(call_sid: str):
    """
    Take over a call from the AI bot.
    Pauses the bot and returns connection info for live agent.
    """
    from api.media_stream import active_calls_manager

    bot = await active_calls_manager.get(call_sid)
    if not bot:
        return JSONResponse(
            status_code=404, content={"error": "Call not found", "call_sid": call_sid}
        )

    # Pause the bot (stop listening/speaking)
    bot.takeover_active = True
    bot.is_speaking = False

    log.info(f"Call {call_sid} taken over by live agent")

    return {
        "success": True,
        "call_sid": call_sid,
        "status": "takeover_active",
        "message": "Bot paused. You can now speak to the caller.",
    }


@app.post("/calls/{call_sid}/release")
async def release_call(call_sid: str):
    """
    Release a call back to the AI bot.
    Resumes bot operation after live agent is done.
    """
    from api.media_stream import active_calls_manager

    bot = await active_calls_manager.get(call_sid)
    if not bot:
        return JSONResponse(
            status_code=404, content={"error": "Call not found", "call_sid": call_sid}
        )

    # Resume the bot
    bot.takeover_active = False

    log.info(f"Call {call_sid} released back to bot")

    return {
        "success": True,
        "call_sid": call_sid,
        "status": "bot_active",
        "message": "Bot resumed control of the call.",
    }


@app.post("/calls/{call_sid}/hangup")
async def hangup_call(call_sid: str):
    """Hang up a call."""
    try:
        from core.signalwire_manager import get_signalwire_manager

        manager = get_signalwire_manager()
        result = await manager.hangup(call_sid)
        return result
    except Exception as e:
        return JSONResponse(
            status_code=500, content={"error": str(e), "call_sid": call_sid}
        )


@app.get("/calls/active")
async def get_active_calls():
    """Get list of all active calls with their status."""
    from api.media_stream import active_calls_manager

    calls = active_calls_manager.get_all_sync()

    result = []
    for call_sid, bot in calls.items():
        # Determine bot state
        if getattr(bot, "takeover_active", False):
            state = "takeover"
        elif bot.is_speaking:
            state = "speaking"
        else:
            state = "listening"

        # Get last transcript snippet
        transcript_snippet = ""
        if hasattr(bot, "conversation") and bot.conversation:
            last_turn = list(bot.conversation)[-1] if bot.conversation else None
            if last_turn:
                transcript_snippet = (
                    last_turn.text[:100] if hasattr(last_turn, "text") else ""
                )

        result.append(
            {
                "call_sid": call_sid,
                "state": state,
                "is_speaking": bot.is_speaking,
                "takeover_active": getattr(bot, "takeover_active", False),
                "transcript_snippet": transcript_snippet,
                "caller_phone": getattr(bot, "caller_phone", None),
                "caller_name": getattr(bot, "caller_name", None),
            }
        )

    return {"calls": result, "count": len(result)}


def run_server():
    """Run the API server."""
    config = get_config()
    uvicorn.run(
        "api.server:app",
        host=config.API_HOST,
        port=config.API_PORT,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    run_server()
