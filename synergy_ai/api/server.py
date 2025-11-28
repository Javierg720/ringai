"""
RingAI API Server
FastAPI server for SignalWire webhooks and WebSocket media streams.
"""

import uvicorn
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.webhooks import router as voice_router
from api.media_stream import router as media_router
from utils.config import get_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
log = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="RingAI API",
    description="SignalWire voice webhooks and media streaming for AI dialer",
    version="1.0.0"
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


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "RingAI API",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Detailed health check."""
    from api.media_stream import get_active_call_count

    return {
        "status": "healthy",
        "active_calls": get_active_call_count(),
        "signalwire_configured": bool(get_config().SIGNALWIRE_PROJECT_ID)
    }


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    config = get_config()
    log.info("=" * 50)
    log.info("RingAI API Server Starting")
    log.info("=" * 50)
    log.info(f"SignalWire Space: {config.SIGNALWIRE_SPACE}")
    log.info(f"Webhook Base URL: {config.WEBHOOK_BASE_URL}")
    log.info(f"Master Number: {config.MASTER_NUMBER}")
    log.info("=" * 50)


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    log.info("RingAI API Server shutting down")


def run_server():
    """Run the API server."""
    config = get_config()
    uvicorn.run(
        "api.server:app",
        host=config.API_HOST,
        port=config.API_PORT,
        reload=False,
        log_level="info"
    )


if __name__ == "__main__":
    run_server()
