"""
Sonus AI API Server
FastAPI server for SignalWire webhooks and WebSocket media streams.
"""

import asyncio
import uvicorn
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.webhooks import router as voice_router
from api.media_stream import router as media_router
from api.browser_test import router as browser_test_router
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

    yield  # Server is running

    # === SHUTDOWN ===
    log.info("=" * 50)
    log.info("Sonus AI API Server shutting down - starting graceful shutdown")
    log.info("=" * 50)

    # Step 1: Stop accepting new calls
    _accepting_new_calls = False
    log.info("Stopped accepting new calls")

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

    log.info("Graceful shutdown complete")
    log.info("=" * 50)


# Create FastAPI app with lifespan
app = FastAPI(
    title="Sonus AI API",
    description="SignalWire voice webhooks and media streaming for AI dialer",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    """Detailed health check."""
    from api.media_stream import get_active_call_count

    return {
        "status": "healthy",
        "active_calls": get_active_call_count(),
        "signalwire_configured": bool(get_config().SIGNALWIRE_PROJECT_ID),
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
