"""
Sonus AI API Server
FastAPI server for SignalWire webhooks and WebSocket media streams.

Includes real-time event broadcasting via WebSocket for dashboard updates.
"""

import asyncio
import json
import os
import secrets
import uuid
import uvicorn
import logging
import httpx
from contextlib import asynccontextmanager
from typing import Optional, Set

from fastapi import (
    FastAPI,
    WebSocket,
    WebSocketDisconnect,
    Query,
    Request,
    Depends,
    HTTPException,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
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
from api.metrics import router as metrics_router, init_metrics
from utils.config import get_config

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
log = logging.getLogger(__name__)

# =============================================================================
# API TOKEN AUTHENTICATION
# =============================================================================

# Generate a secure default token if not provided (32 bytes = 64 hex chars)
_default_token = secrets.token_hex(32)
API_TOKEN = os.environ.get("API_TOKEN", _default_token)

# Log token status on startup (don't log the actual token for security)
if os.environ.get("API_TOKEN"):
    log.info("API_TOKEN loaded from environment variable")
else:
    log.warning(
        f"API_TOKEN not set in environment. Generated secure default token. "
        f"Set API_TOKEN environment variable for production. "
        f"Default token (first 8 chars): {_default_token[:8]}..."
    )

# Security scheme for Bearer token
security = HTTPBearer(auto_error=False)


def get_client_ip(request: Request) -> str:
    """Extract client IP address, respecting proxy headers."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def verify_api_token(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> bool:
    """
    Verify API token from Bearer header or X-API-Key header.

    Supports two authentication methods:
    1. Authorization: Bearer <token>
    2. X-API-Key: <token>

    Returns True if authenticated, raises HTTPException otherwise.
    """
    import hmac

    client_ip = get_client_ip(request)
    token = None
    auth_method = None

    # Check Bearer token first
    if credentials and credentials.credentials:
        token = credentials.credentials
        auth_method = "Bearer"

    # Fall back to X-API-Key header
    if not token:
        token = request.headers.get("X-API-Key")
        if token:
            auth_method = "X-API-Key"

    # No token provided
    if not token:
        log.warning(
            f"AUTH_FAILURE: Missing token for {request.method} {request.url.path} "
            f"from IP {client_ip}"
        )
        raise HTTPException(
            status_code=401,
            detail={
                "error": "unauthorized",
                "message": "Missing authentication. Provide 'Authorization: Bearer <token>' or 'X-API-Key: <token>' header.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Validate token using constant-time comparison
    if not hmac.compare_digest(token.encode(), API_TOKEN.encode()):
        log.warning(
            f"AUTH_FAILURE: Invalid {auth_method} token for {request.method} {request.url.path} "
            f"from IP {client_ip} (token prefix: {token[:8] if len(token) >= 8 else token}...)"
        )
        raise HTTPException(
            status_code=401,
            detail={
                "error": "unauthorized",
                "message": "Invalid authentication token.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )

    log.debug(
        f"AUTH_SUCCESS: {auth_method} token verified for {request.url.path} from IP {client_ip}"
    )
    return True


# Graceful shutdown configuration
GRACEFUL_SHUTDOWN_TIMEOUT = 30  # Maximum seconds to wait for calls to complete
SHUTDOWN_POLL_INTERVAL = 1  # Seconds between active call checks

# Server state for graceful shutdown
_accepting_new_calls = True

# Global HTTP client with connection pooling
_http_client: Optional[httpx.AsyncClient] = None
_http_client_lock = asyncio.Lock()

# Connection pool configuration
HTTP_POOL_MAX_CONNECTIONS = 100
HTTP_POOL_MAX_KEEPALIVE = 20
HTTP_CONNECT_TIMEOUT = 5.0  # seconds
HTTP_READ_TIMEOUT = 30.0  # seconds


async def get_http_client() -> httpx.AsyncClient:
    """
    Get or create the global HTTP client with connection pooling.

    Returns a shared httpx.AsyncClient configured with:
    - Connection pooling (max 100 connections)
    - Timeout configuration (connect=5s, read=30s)
    - Keep-alive connections for reuse
    """
    global _http_client

    if _http_client is None:
        async with _http_client_lock:
            # Double-check after acquiring lock
            if _http_client is None:
                _http_client = httpx.AsyncClient(
                    limits=httpx.Limits(
                        max_connections=HTTP_POOL_MAX_CONNECTIONS,
                        max_keepalive_connections=HTTP_POOL_MAX_KEEPALIVE,
                    ),
                    timeout=httpx.Timeout(
                        connect=HTTP_CONNECT_TIMEOUT,
                        read=HTTP_READ_TIMEOUT,
                        write=HTTP_READ_TIMEOUT,
                        pool=HTTP_CONNECT_TIMEOUT,
                    ),
                    http2=True,  # Enable HTTP/2 for better performance
                )
                log.info(
                    f"Created global HTTP client with pool: "
                    f"max_connections={HTTP_POOL_MAX_CONNECTIONS}, "
                    f"connect_timeout={HTTP_CONNECT_TIMEOUT}s, "
                    f"read_timeout={HTTP_READ_TIMEOUT}s"
                )

    return _http_client


async def close_http_client() -> None:
    """Close the global HTTP client and release all connections."""
    global _http_client

    if _http_client is not None:
        async with _http_client_lock:
            if _http_client is not None:
                await _http_client.aclose()
                log.info("Closed global HTTP client")
                _http_client = None


def get_http_client_stats() -> dict:
    """
    Get connection pool statistics for the global HTTP client.

    Returns stats about pool usage, active connections, etc.
    """
    if _http_client is None:
        return {"initialized": False, "message": "HTTP client not initialized"}

    stats = {
        "initialized": True,
        "config": {
            "max_connections": HTTP_POOL_MAX_CONNECTIONS,
            "max_keepalive": HTTP_POOL_MAX_KEEPALIVE,
            "connect_timeout_s": HTTP_CONNECT_TIMEOUT,
            "read_timeout_s": HTTP_READ_TIMEOUT,
            "http2_enabled": True,
        },
    }

    # Try to get detailed pool stats if available
    try:
        transport = getattr(_http_client, "_transport", None)
        if transport is not None:
            pool = getattr(transport, "_pool", None)
            if pool is not None:
                connections = getattr(pool, "_connections", [])
                stats["pool"] = {
                    "active_connections": len(connections),
                }
    except Exception as e:
        stats["pool"] = {"error": str(e)}

    return stats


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

    # Initialize Prometheus metrics
    init_metrics()
    log.info("Prometheus metrics initialized")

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

    # Initialize global HTTP client with connection pooling
    try:
        await get_http_client()
        log.info("Global HTTP client with connection pooling initialized")
    except Exception as e:
        log.warning(f"HTTP client initialization failed (non-critical): {e}")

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

    # Step 5: Close global HTTP client
    try:
        await close_http_client()
        log.info("HTTP client connection pool closed")
    except Exception as e:
        log.error(f"Error closing HTTP client: {e}")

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
app.include_router(metrics_router, tags=["metrics"])  # /metrics endpoint


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "Sonus AI API", "version": "1.0.0"}


def get_combined_active_call_count() -> dict:
    """
    Get combined active call count from both media stream and dialer.

    Returns dict with:
        - total: Combined unique active calls
        - media_stream: Calls with active audio streams
        - dialer: Calls in dialing/ringing/talking states (may overlap with media_stream)
    """
    from api.media_stream import get_active_call_count

    media_stream_count = get_active_call_count()
    dialer_count = 0

    try:
        from core.dialer import get_dialer, BotState

        dialer = get_dialer()
        dialer_count = sum(
            1
            for bot in dialer.bots.values()
            if bot.state in [BotState.DIALING, BotState.RINGING, BotState.TALKING]
        )
    except ImportError:
        pass
    except Exception:
        pass

    # Total is the max of the two (since dialer calls eventually become media stream calls)
    # In practice, dialer count is usually >= media_stream count
    return {
        "total": max(media_stream_count, dialer_count),
        "media_stream": media_stream_count,
        "dialer": dialer_count,
    }


@app.get("/health")
async def health():
    """Detailed health check with system metrics."""
    import psutil

    broadcaster = EventBroadcaster.get_instance_sync()

    # System metrics
    cpu_percent = psutil.cpu_percent(interval=None)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    # Process metrics
    process = psutil.Process()
    process_memory = process.memory_info()

    # Get combined active call counts
    call_counts = get_combined_active_call_count()

    return {
        "status": "healthy",
        "accepting_calls": _accepting_new_calls,
        "active_calls": call_counts["total"],
        "active_calls_detail": call_counts,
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
        "http_pool": get_http_client_stats(),
    }


@app.get("/health/live")
async def health_live():
    """Kubernetes liveness probe - is the server running?"""
    return {"status": "alive"}


@app.get("/health/ready")
async def health_ready():
    """Kubernetes readiness probe - is the server ready to accept traffic?"""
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

    # Get combined active call count
    call_counts = get_combined_active_call_count()

    return {
        "status": "ready",
        "active_calls": call_counts["total"],
        "active_calls_detail": call_counts,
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
    """
    Get list of all active calls with their status.

    Combines calls from:
    1. Media stream manager (calls with active audio streams)
    2. Dialer bot instances (calls in DIALING, RINGING, TALKING states)

    This ensures the dashboard shows accurate counts even for calls
    that haven't yet established audio streams.
    """
    from api.media_stream import active_calls_manager

    result = []
    seen_call_sids = set()

    # 1. Get calls with active media streams (most detailed info)
    calls = active_calls_manager.get_all_sync()
    for call_sid, bot in calls.items():
        seen_call_sids.add(call_sid)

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
                "source": "media_stream",
                "is_speaking": bot.is_speaking,
                "takeover_active": getattr(bot, "takeover_active", False),
                "transcript_snippet": transcript_snippet,
                "caller_phone": getattr(bot, "caller_phone", None),
                "caller_name": getattr(bot, "caller_name", None),
            }
        )

    # 2. Get calls from dialer that aren't yet in media stream
    try:
        from core.dialer import get_dialer, BotState

        dialer = get_dialer()
        for bot_id, bot in dialer.bots.items():
            # Only include actively calling bots
            if bot.state not in [BotState.DIALING, BotState.RINGING, BotState.TALKING]:
                continue

            # Skip if we already have this call from media stream
            call_sid = bot.channel_id
            if call_sid and call_sid in seen_call_sids:
                continue

            # Map dialer bot state to string
            state_map = {
                BotState.DIALING: "dialing",
                BotState.RINGING: "ringing",
                BotState.TALKING: "talking",
            }

            result.append(
                {
                    "call_sid": call_sid or f"dialer-{bot_id}",
                    "state": state_map.get(bot.state, "unknown"),
                    "source": "dialer",
                    "is_speaking": False,
                    "takeover_active": False,
                    "transcript_snippet": "",
                    "caller_phone": bot.current_lead.phone_number
                    if bot.current_lead
                    else None,
                    "caller_name": bot.current_lead.name if bot.current_lead else None,
                    "campaign_id": bot.campaign_id,
                    "bot_id": bot_id,
                }
            )

            if call_sid:
                seen_call_sids.add(call_sid)

    except ImportError:
        log.debug("Dialer not available for active calls")
    except Exception as e:
        log.warning(f"Error getting dialer active calls: {e}")

    return {"calls": result, "count": len(result)}


# =============================================================================
# RECORDING PROXY ENDPOINT
# =============================================================================


@app.get("/recordings/{recording_sid}")
async def get_recording(recording_sid: str):
    """
    Proxy endpoint to fetch SignalWire recordings with authentication.

    This allows the UI to play recordings without exposing SignalWire credentials.
    Uses the global HTTP client with connection pooling for efficient resource usage.
    """
    from fastapi.responses import StreamingResponse

    config = get_config()

    # Build the SignalWire recording URL
    recording_url = (
        f"https://{config.SIGNALWIRE_SPACE}.signalwire.com/api/laml/2010-04-01/"
        f"Accounts/{config.SIGNALWIRE_PROJECT_ID}/Recordings/{recording_sid}.mp3"
    )

    try:
        # Use the global pooled HTTP client instead of creating a new one
        client = await get_http_client()
        response = await client.get(
            recording_url,
            auth=(config.SIGNALWIRE_PROJECT_ID, config.SIGNALWIRE_TOKEN),
            follow_redirects=True,
        )

        if response.status_code == 200:
            return StreamingResponse(
                iter([response.content]),
                media_type="audio/mpeg",
                headers={
                    "Content-Disposition": f"inline; filename={recording_sid}.mp3"
                },
            )
        else:
            return JSONResponse(
                status_code=response.status_code,
                content={"error": f"Failed to fetch recording: {response.status_code}"},
            )
    except Exception as e:
        log.error(f"Error fetching recording {recording_sid}: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})


# =============================================================================
# CAMPAIGN MANAGEMENT ENDPOINTS (Protected by API Token)
# =============================================================================


@app.post("/dialer/campaigns/{campaign_id}/start")
async def start_campaign(campaign_id: int, _auth: bool = Depends(verify_api_token)):
    """
    Start a campaign - loads from database and starts dialing.

    This endpoint:
    1. Loads campaign config from database
    2. Creates campaign in dialer if not exists
    3. Loads pending leads into the queue
    4. Starts the dialing loop
    """
    from core.dialer import get_dialer, init_dialer
    from utils.storage import get_db

    db = get_db()

    # Get campaign from database
    campaign = db.get_campaign(campaign_id)
    if not campaign:
        return JSONResponse(
            status_code=404, content={"error": f"Campaign {campaign_id} not found"}
        )

    # Get or initialize dialer
    dialer = get_dialer()
    if dialer.dialer_task is None:
        await dialer.initialize()

    campaign_id_str = str(campaign_id)

    # Create campaign in dialer if not exists
    if campaign_id_str not in dialer.campaigns:
        await dialer.create_campaign(
            campaign_id=campaign_id_str,
            name=campaign.get("name", f"Campaign {campaign_id}"),
            agent_id=campaign.get("agent_id"),
            caller_id=campaign.get("caller_id", ""),
        )

    # Load leads from database
    leads = db.get_all_leads(campaign_id=campaign_id)
    pending_leads = [l for l in leads if l.get("status") in ("pending", "new")]

    if pending_leads:
        lead_dicts = [
            {
                "phone_number": l.get("phone"),
                "name": l.get("firstname")
                or l.get("name", ""),  # Use firstname column, fallback to name
                "lead_id": l.get("id"),
                "metadata": {
                    "business_name": l.get(
                        "company", ""
                    ),  # Pass company as business_name
                    "email": l.get("email", ""),
                    "city": l.get("city", ""),
                    "state": l.get("state", ""),
                },
            }
            for l in pending_leads
        ]
        added = await dialer.add_leads(campaign_id_str, lead_dicts)
        log.info(f"Loaded {added} leads for campaign {campaign_id}")

    # Create bots for the campaign if none exist
    # Use max_bots setting to determine how many bots to create
    bots_for_campaign = [
        b for b in dialer.bots.values() if b.campaign_id == campaign_id_str
    ]
    if not bots_for_campaign:
        # Create bots up to max_bots limit assigned to this campaign
        num_bots_to_create = min(dialer.max_bots, 20)  # Cap at 20 per campaign
        log.info(f"Creating {num_bots_to_create} bots for campaign {campaign_id}")
        for _ in range(num_bots_to_create):
            try:
                bot_id = await dialer.add_bot()
                # Assign bot to campaign
                dialer.bots[bot_id].campaign_id = campaign_id_str
            except ValueError as e:
                log.warning(f"Could not create more bots: {e}")
                break

    # Start the campaign
    success = await dialer.start_campaign(campaign_id_str)

    if success:
        # Update database status
        db.update_campaign(campaign_id, status="running")
        return {
            "success": True,
            "message": f"Campaign {campaign_id} started",
            "leads_loaded": len(pending_leads),
        }
    else:
        return JSONResponse(
            status_code=500,
            content={"error": f"Failed to start campaign {campaign_id}"},
        )


@app.post("/dialer/campaigns/{campaign_id}/pause")
async def pause_campaign(campaign_id: int, _auth: bool = Depends(verify_api_token)):
    """Pause a running campaign."""
    from core.dialer import get_dialer
    from utils.storage import get_db

    dialer = get_dialer()
    campaign_id_str = str(campaign_id)

    success = await dialer.pause_campaign(campaign_id_str)

    if success:
        db = get_db()
        db.update_campaign(campaign_id, status="paused")
        return {"success": True, "message": f"Campaign {campaign_id} paused"}
    else:
        return JSONResponse(
            status_code=400,
            content={"error": f"Campaign {campaign_id} not running or not found"},
        )


@app.post("/dialer/campaigns/{campaign_id}/stop")
async def stop_campaign(campaign_id: int, _auth: bool = Depends(verify_api_token)):
    """Stop a campaign completely."""
    from core.dialer import get_dialer
    from utils.storage import get_db

    dialer = get_dialer()
    campaign_id_str = str(campaign_id)

    success = await dialer.stop_campaign(campaign_id_str)

    if success:
        db = get_db()
        db.update_campaign(campaign_id, status="stopped")
        return {"success": True, "message": f"Campaign {campaign_id} stopped"}
    else:
        # Update DB anyway
        db = get_db()
        db.update_campaign(campaign_id, status="stopped")
        return {
            "success": True,
            "message": f"Campaign {campaign_id} stopped (was not in dialer)",
        }


@app.get("/dialer/status")
async def get_dialer_status(_auth: bool = Depends(verify_api_token)):
    """Get dialer status including campaigns and bots."""
    from core.dialer import get_dialer

    dialer = get_dialer()

    campaigns_info = {}
    for cid, campaign in dialer.campaigns.items():
        campaigns_info[cid] = {
            "name": campaign.name,
            "state": campaign.state.value
            if hasattr(campaign.state, "value")
            else str(campaign.state),
            "agent_id": campaign.agent_id,
            "leads_in_queue": len(dialer.lead_queues.get(cid, [])),
            "concurrency": dialer.campaign_concurrency.get(cid, 0),
            "max_concurrent": campaign.max_concurrent_calls,
        }

    return {
        "initialized": dialer.dialer_task is not None,
        "max_bots": dialer.max_bots,
        "active_bots": len(dialer.bots),
        "campaigns": campaigns_info,
        "leads_in_progress": len(dialer.leads_in_progress),
    }

    return {
        "initialized": dialer._initialized,
        "max_bots": dialer.max_bots,
        "active_bots": len(dialer.bots),
        "campaigns": campaigns_info,
        "leads_in_progress": len(dialer.leads_in_progress),
    }


@app.post("/dialer/settings")
async def update_dialer_settings(
    max_bots: Optional[int] = None,
    ratio: Optional[float] = None,
    _auth: bool = Depends(verify_api_token),
):
    """Update dialer settings like max concurrent bots."""
    from core.dialer import get_dialer

    dialer = get_dialer()

    updated = {}
    if max_bots is not None:
        dialer.max_bots = min(max(max_bots, 1), 200)  # Clamp between 1-200
        updated["max_bots"] = dialer.max_bots

    if ratio is not None:
        dialer.ratio = max(ratio, 1.0)
        updated["ratio"] = dialer.ratio

    return {"success": True, "updated": updated}


@app.get("/dialer/settings")
async def get_dialer_settings(_auth: bool = Depends(verify_api_token)):
    """Get current dialer settings."""
    from core.dialer import get_dialer

    dialer = get_dialer()

    return {
        "max_bots": dialer.max_bots,
        "min_bots": dialer.min_bots,
        "ratio": dialer.ratio,
        "initialized": dialer.dialer_task is not None,
    }


@app.post("/dialer/reset-circuit-breakers")
async def reset_circuit_breakers(_auth: bool = Depends(verify_api_token)):
    """Reset all circuit breakers to closed state."""
    from core.dialer import get_dialer

    dialer = get_dialer()

    reset_count = 0
    if hasattr(dialer, "_cb_originate") and dialer._cb_originate:
        dialer._cb_originate.reset()
        reset_count += 1
    if hasattr(dialer, "_cb_hangup") and dialer._cb_hangup:
        dialer._cb_hangup.reset()
        reset_count += 1
    if hasattr(dialer, "_cb_database") and dialer._cb_database:
        dialer._cb_database.reset()
        reset_count += 1

    return {
        "success": True,
        "message": f"Reset {reset_count} circuit breakers",
        "circuit_breakers": dialer.get_circuit_breaker_metrics()
        if hasattr(dialer, "get_circuit_breaker_metrics")
        else {},
    }


# =============================================================================
# AVR BOT INTEGRATION ENDPOINTS
# =============================================================================


@app.get("/avr/config/{call_id}")
async def get_avr_config(call_id: str):
    """
    Get agent configuration for an AVR call.

    This endpoint is called by AVR provider services (LLM, TTS) to fetch
    per-call agent configuration like system prompt, voice settings, etc.

    Args:
        call_id: The unique call identifier (from AudioSocket UUID)

    Returns:
        Agent configuration including systemPrompt, voice settings, etc.
    """
    from core.avr_config_store import get_call_config

    config = await get_call_config(call_id)

    if config:
        return {
            "call_id": call_id,
            "found": True,
            "agent_id": config.agent_id,
            "agent_name": config.agent_name,
            "systemPrompt": config.system_prompt,
            "voice": config.voice_model,
            "rate": config.voice_rate,
            "pitch": config.voice_pitch,
            "temperature": config.temperature,
            "llm_model": config.llm_model,
            "llm_provider": config.llm_provider,
            "initial_greeting": config.initial_greeting,
            "variables": config.variables,
        }

    # Check webphone bot settings (set via /api/avr/bot endpoint)
    for ext, settings in _webphone_bot_settings.items():
        return {
            "call_id": call_id,
            "found": True,
            "agent_name": f"Webphone Bot {ext}",
            "systemPrompt": settings.get(
                "system_prompt", "You are a helpful AI assistant."
            ),
            "voice": settings.get("voice", "aura-asteria-en"),
            "rate": "+10%",
            "pitch": "+0Hz",
            "temperature": settings.get("temperature", 0.7),
        }

    # Return default config if not found
    return {
        "call_id": call_id,
        "found": False,
        "systemPrompt": "You are Ava, a friendly AI voice assistant. Be helpful, concise, and conversational.",
        "voice": "en-US-AvaMultilingualNeural",
        "rate": "+10%",
        "pitch": "+0Hz",
        "temperature": 0.7,
    }


@app.get("/avr/pool/stats")
async def get_avr_pool_stats():
    """Get AVR bot pool statistics."""
    from core.avr_pool import get_avr_pool

    pool = get_avr_pool()
    return await pool.get_stats()


@app.post("/avr/call/originate")
async def originate_avr_call(
    destination: str,
    caller_id: str,
    agent_id: Optional[int] = None,
    lead_name: Optional[str] = None,
    business_name: Optional[str] = None,
):
    """
    Originate an outbound call through Asterisk to an AVR bot.

    This allocates an AVR bot, stores the agent config, and originates
    the call through Asterisk's SIP trunk.

    Args:
        destination: Phone number to call (e.g., "15551234567")
        caller_id: Caller ID to display
        agent_id: Optional agent ID to load configuration from
        lead_name: Optional lead name for prompt variables
        business_name: Optional business name for prompt variables

    Returns:
        Call origination result with allocated bot port
    """
    from core.avr_pool import get_avr_pool
    from core.avr_config_store import store_call_config, AgentConfig
    from core.asterisk_ami import get_ami_client
    from utils.storage import get_db
    import uuid as uuid_lib

    # Generate unique call ID
    call_id = str(uuid_lib.uuid4())

    # Allocate an AVR bot
    pool = get_avr_pool()
    allocation = await pool.allocate(
        call_id=call_id,
        agent_id=agent_id,
        metadata={"destination": destination, "caller_id": caller_id},
    )

    if not allocation:
        return JSONResponse(
            status_code=503,
            content={
                "error": "No AVR bots available",
                "pool_stats": await pool.get_stats(),
            },
        )

    # Load agent configuration if agent_id provided
    system_prompt = "You are a helpful AI assistant. Be concise and friendly."
    voice_model = "en-US-AvaMultilingualNeural"
    temperature = 0.7
    initial_greeting = None
    agent_name = "Default Agent"

    if agent_id:
        try:
            db = get_db()
            agent = db.get_agent(agent_id)
            if agent:
                agent_name = agent.get("name", f"Agent {agent_id}")
                system_prompt = agent.get("prompt", system_prompt)
                voice_model = agent.get("voice_model", voice_model)
                temperature = agent.get("temperature", temperature)

                # Variable substitution
                first_name = lead_name.split()[0] if lead_name else "there"
                system_prompt = system_prompt.replace("{{first_name}}", first_name)
                system_prompt = system_prompt.replace(
                    "{{lead_name}}", lead_name or "there"
                )
                system_prompt = system_prompt.replace(
                    "{{business_name}}", business_name or "your business"
                )

                # Extract greeting if present
                import re

                greeting_match = re.search(
                    r'GREETING:\s*["\']([^"\']+)["\']', system_prompt, re.IGNORECASE
                )
                if greeting_match:
                    initial_greeting = greeting_match.group(1)
                    initial_greeting = initial_greeting.replace(
                        "{{first_name}}", first_name
                    )

        except Exception as e:
            log.error(f"Error loading agent {agent_id}: {e}")

    # Store call config for AVR providers to fetch
    await store_call_config(
        call_id=call_id,
        agent_id=agent_id,
        agent_name=agent_name,
        system_prompt=system_prompt,
        voice_model=voice_model,
        temperature=temperature,
        initial_greeting=initial_greeting,
        variables={"lead_name": lead_name or "", "business_name": business_name or ""},
        metadata={
            "destination": destination,
            "caller_id": caller_id,
            "bot_port": allocation.port,
        },
    )

    # Originate call through Asterisk AMI
    try:
        ami = await get_ami_client()
        if not ami.is_connected:
            # Release allocation on failure
            await pool.release(call_id)
            return JSONResponse(
                status_code=503,
                content={"error": "Asterisk AMI not connected"},
            )

        result = await ami.originate_call(
            destination=destination,
            caller_id=caller_id,
            extension=str(allocation.port),  # Route to bot extension (9092-9111)
            variables={"CALL_ID": call_id, "AGENT_ID": str(agent_id or "")},
        )

        if result.get("Response") == "Success":
            return {
                "success": True,
                "call_id": call_id,
                "bot_port": allocation.port,
                "destination": destination,
                "agent_id": agent_id,
                "agent_name": agent_name,
            }
        else:
            # Release allocation on failure
            await pool.release(call_id)
            return JSONResponse(
                status_code=500,
                content={"error": "Call origination failed", "ami_response": result},
            )

    except Exception as e:
        # Release allocation on failure
        await pool.release(call_id)
        log.error(f"AVR call origination error: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": str(e)},
        )


@app.post("/avr/call/{call_id}/end")
async def end_avr_call(call_id: str):
    """
    End an AVR call and release resources.

    This releases the AVR bot allocation and removes the call config.
    """
    from core.avr_pool import get_avr_pool
    from core.avr_config_store import remove_call_config

    pool = get_avr_pool()

    # Release bot allocation
    allocation = await pool.release(call_id)

    # Remove call config
    config = await remove_call_config(call_id)

    return {
        "success": True,
        "call_id": call_id,
        "released_port": allocation.port if allocation else None,
        "had_config": config is not None,
    }


@app.get("/avr/config/store/stats")
async def get_avr_config_store_stats():
    """Get AVR config store statistics."""
    from core.avr_config_store import get_avr_config_store

    store = get_avr_config_store()
    return await store.get_stats()


# =============================================================================
# WEBPHONE TEST CALL ENDPOINT
# =============================================================================


@app.post("/avr/webphone/test")
async def webphone_test_call(
    agent_id: int,
    extension: Optional[str] = None,
):
    """
    Set up a test call configuration for WebPhone.

    This stores the agent config so when the WebPhone calls the specified
    extension, the AVR bot uses the correct agent configuration.

    Args:
        agent_id: Agent ID to test
        extension: Target extension (default: 9092)

    Returns:
        Configuration for WebPhone to dial
    """
    from core.avr_pool import get_avr_pool
    from core.avr_config_store import store_call_config
    from utils.storage import get_db
    import uuid as uuid_lib

    target_extension = extension or "9092"

    # Load agent configuration
    db = get_db()
    agent = db.get_agent(agent_id)

    if not agent:
        return JSONResponse(
            status_code=404,
            content={"error": f"Agent {agent_id} not found"},
        )

    # Generate a call ID (will be replaced by actual UUID from AudioSocket)
    # For WebPhone, we use the extension as a pseudo-call-id initially
    call_id = f"webphone-{target_extension}-{uuid_lib.uuid4().hex[:8]}"

    # Extract agent settings
    system_prompt = agent.get("prompt", "You are a helpful AI assistant.")
    voice_model = agent.get("voice_model", "en-US-AvaMultilingualNeural")
    temperature = agent.get("temperature", 0.7)

    # Store config (the actual AudioSocket UUID will be different, but
    # we'll set up the LLM provider to check for webphone prefix too)
    await store_call_config(
        call_id=call_id,
        agent_id=agent_id,
        agent_name=agent.get("name", f"Agent {agent_id}"),
        system_prompt=system_prompt,
        voice_model=voice_model,
        temperature=temperature,
        metadata={"source": "webphone", "extension": target_extension},
    )

    return {
        "success": True,
        "call_id": call_id,
        "agent_id": agent_id,
        "agent_name": agent.get("name"),
        "extension": target_extension,
        "dial_string": f"sip:{target_extension}@asterisk",
        "instructions": f"Call extension {target_extension} from WebPhone to test agent",
    }


# In-memory storage for webphone bot settings
_webphone_bot_settings = {}


@app.post("/api/avr/bot")
async def configure_avr_bot(request: Request):
    """
    Configure an AVR bot with voice and system prompt settings.

    This stores the configuration which the LLM provider will use for calls.
    """
    data = await request.json()
    voice = data.get("voice", "aura-asteria-en")
    extension = data.get("extension", "9092")
    system_prompt = data.get("systemPrompt", "You are a helpful AI assistant.")
    temperature = data.get("temperature", 0.7)

    # Validate voice
    valid_voices = [
        "aura-asteria-en",
        "aura-luna-en",
        "aura-stella-en",
        "aura-orion-en",
        "aura-arcas-en",
        "aura-perseus-en",
        "aura-angus-en",
        "aura-orpheus-en",
        "aura-helios-en",
        "aura-zeus-en",
        "aura-athena-en",
        "aura-hera-en",
    ]

    if voice not in valid_voices:
        return JSONResponse(
            status_code=400,
            content={"error": f"Invalid voice. Must be one of: {valid_voices}"},
        )

    # Store settings for this extension
    _webphone_bot_settings[extension] = {
        "voice": voice,
        "system_prompt": system_prompt,
        "temperature": temperature,
    }

    log.info(
        f"Configured bot {extension}: voice={voice}, prompt_len={len(system_prompt)}"
    )

    return {
        "success": True,
        "voice": voice,
        "extension": extension,
        "message": f"Bot {extension} configured with voice {voice}",
    }


@app.get("/api/avr/bot/{extension}")
async def get_avr_bot_config(extension: str):
    """Get the current configuration for a bot extension."""
    config = _webphone_bot_settings.get(
        extension,
        {
            "voice": "aura-asteria-en",
            "system_prompt": "You are a helpful AI assistant.",
            "temperature": 0.7,
        },
    )
    return config


@app.post("/api/avr/voice")
async def change_avr_voice(request: Request):
    """
    Change the voice for an AVR bot.

    This updates the stored configuration for the specified extension.
    """
    data = await request.json()
    voice = data.get("voice", "aura-asteria-en")
    extension = data.get("extension", "9092")

    # Validate voice
    valid_voices = [
        "aura-asteria-en",
        "aura-luna-en",
        "aura-stella-en",
        "aura-orion-en",
        "aura-arcas-en",
        "aura-perseus-en",
        "aura-angus-en",
        "aura-orpheus-en",
        "aura-helios-en",
        "aura-zeus-en",
        "aura-athena-en",
        "aura-hera-en",
    ]

    if voice not in valid_voices:
        return JSONResponse(
            status_code=400,
            content={"error": f"Invalid voice. Must be one of: {valid_voices}"},
        )

    # Update settings for this extension
    if extension not in _webphone_bot_settings:
        _webphone_bot_settings[extension] = {
            "system_prompt": "You are a helpful AI assistant.",
            "temperature": 0.7,
        }

    _webphone_bot_settings[extension]["voice"] = voice
    log.info(f"Changed voice for bot {extension} to {voice}")

    return {
        "success": True,
        "voice": voice,
        "extension": extension,
        "message": f"Voice changed to {voice}",
    }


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
