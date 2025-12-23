"""
Prometheus Metrics for Sonus AI.

Exposes key metrics for monitoring 500+ concurrent call performance:
- Active calls (gauge)
- Call duration histogram
- API latency
- Error rates
- TTS/STT latency
- Memory usage per worker
- Compliance blocks
- Campaign-specific metrics
"""

import os
import time
import functools
from typing import Callable, Optional
from contextlib import contextmanager

from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    Info,
    Summary,
    generate_latest,
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    multiprocess,
    REGISTRY,
)
from fastapi import APIRouter, Response

# =============================================================================
# REGISTRY SETUP FOR MULTI-PROCESS (Gunicorn/Uvicorn workers)
# =============================================================================

# Check if running in multiprocess mode
MULTIPROCESS_MODE = "PROMETHEUS_MULTIPROC_DIR" in os.environ

if MULTIPROCESS_MODE:
    # Use a new registry that supports multiprocess
    registry = CollectorRegistry()
    multiprocess.MultiProcessCollector(registry)
else:
    registry = REGISTRY

# Worker identification
WORKER_ID = os.getenv("WORKER_ID", f"worker-{os.getpid()}")

# =============================================================================
# METRIC DEFINITIONS
# =============================================================================

# Build info
build_info = Info(
    "sonus_ai_build",
    "Sonus AI build information",
    registry=registry if not MULTIPROCESS_MODE else None,
)

# -----------------------------------------------------------------------------
# CALL METRICS (with campaign_id labels)
# -----------------------------------------------------------------------------

# Active calls gauge (most important metric)
active_calls = Gauge(
    "sonus_ai_active_calls",
    "Number of currently active calls",
    ["worker_id", "campaign_id"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Total calls counter (legacy - for backward compatibility)
calls_total = Counter(
    "sonus_ai_calls_total",
    "Total number of calls processed",
    ["worker_id", "disposition"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Calls started counter (with campaign_id)
calls_started = Counter(
    "sonus_ai_calls_started_total",
    "Total number of calls started",
    ["worker_id", "campaign_id"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Calls completed counter (with campaign_id)
calls_completed = Counter(
    "sonus_ai_calls_completed_total",
    "Total number of calls completed successfully",
    ["worker_id", "campaign_id", "disposition"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Calls failed counter (with campaign_id)
calls_failed = Counter(
    "sonus_ai_calls_failed_total",
    "Total number of failed calls",
    ["worker_id", "campaign_id", "reason"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Compliance blocks counter (with campaign_id)
compliance_blocks = Counter(
    "sonus_ai_compliance_blocks_total",
    "Total number of calls blocked by compliance (DNC, time restrictions, etc.)",
    ["worker_id", "campaign_id", "block_type"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Call duration histogram (buckets for voice calls: 5s to 30min)
call_duration_seconds = Histogram(
    "sonus_ai_call_duration_seconds",
    "Call duration in seconds",
    ["worker_id", "campaign_id", "disposition"],
    buckets=[5, 10, 30, 60, 120, 300, 600, 1200, 1800],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# -----------------------------------------------------------------------------
# API METRICS
# -----------------------------------------------------------------------------

# API request latency
api_request_duration = Histogram(
    "sonus_ai_api_request_duration_seconds",
    "API request duration in seconds",
    ["method", "endpoint", "status"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# API requests total counter
api_requests_total = Counter(
    "sonus_ai_api_requests_total",
    "Total number of API requests",
    ["method", "endpoint", "status"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# -----------------------------------------------------------------------------
# WEBSOCKET METRICS
# -----------------------------------------------------------------------------

# WebSocket connection gauge
websocket_connections = Gauge(
    "sonus_ai_websocket_connections",
    "Number of active WebSocket connections",
    ["worker_id"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# -----------------------------------------------------------------------------
# TTS/STT/LLM LATENCY METRICS
# -----------------------------------------------------------------------------

# TTS latency histogram
tts_latency_seconds = Histogram(
    "sonus_ai_tts_latency_seconds",
    "TTS synthesis latency in seconds",
    ["worker_id", "voice"],
    buckets=[0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# STT latency histogram
stt_latency_seconds = Histogram(
    "sonus_ai_stt_latency_seconds",
    "STT transcription latency in seconds",
    ["worker_id"],
    buckets=[0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# LLM latency histogram
llm_latency_seconds = Histogram(
    "sonus_ai_llm_latency_seconds",
    "LLM response latency in seconds",
    ["worker_id", "model"],
    buckets=[0.1, 0.2, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# -----------------------------------------------------------------------------
# ERROR AND SYSTEM METRICS
# -----------------------------------------------------------------------------

# Error counter
errors_total = Counter(
    "sonus_ai_errors_total",
    "Total number of errors",
    ["worker_id", "error_type", "component"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Memory usage gauge (in MB)
memory_usage_mb = Gauge(
    "sonus_ai_memory_usage_mb",
    "Process memory usage in megabytes",
    ["worker_id"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Database query latency
db_query_duration = Histogram(
    "sonus_ai_db_query_duration_seconds",
    "Database query duration in seconds",
    ["operation", "table"],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# SignalWire webhook counter
webhook_requests_total = Counter(
    "sonus_ai_webhook_requests_total",
    "Total webhook requests received",
    ["worker_id", "endpoint", "status"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# -----------------------------------------------------------------------------
# CAMPAIGN METRICS
# -----------------------------------------------------------------------------

# Campaign metrics
campaign_calls_active = Gauge(
    "sonus_ai_campaign_calls_active",
    "Active calls per campaign",
    ["campaign_id", "campaign_name"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Campaign leads processed
campaign_leads_processed = Counter(
    "sonus_ai_campaign_leads_processed_total",
    "Total leads processed per campaign",
    ["campaign_id", "status"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# =============================================================================
# METRIC HELPERS
# =============================================================================


def track_call_started(campaign_id: str = "unknown"):
    """
    Increment active calls counter and record call started.

    Args:
        campaign_id: Campaign identifier for the call
    """
    active_calls.labels(worker_id=WORKER_ID, campaign_id=campaign_id).inc()
    calls_started.labels(worker_id=WORKER_ID, campaign_id=campaign_id).inc()
    websocket_connections.labels(worker_id=WORKER_ID).inc()


def track_call_ended(disposition: str, duration: float, campaign_id: str = "unknown"):
    """
    Record call completion metrics.

    Args:
        disposition: Call outcome (answered, voicemail, no_answer, etc.)
        duration: Call duration in seconds
        campaign_id: Campaign identifier for the call
    """
    active_calls.labels(worker_id=WORKER_ID, campaign_id=campaign_id).dec()
    websocket_connections.labels(worker_id=WORKER_ID).dec()
    calls_total.labels(worker_id=WORKER_ID, disposition=disposition).inc()
    calls_completed.labels(
        worker_id=WORKER_ID, campaign_id=campaign_id, disposition=disposition
    ).inc()
    call_duration_seconds.labels(
        worker_id=WORKER_ID, campaign_id=campaign_id, disposition=disposition
    ).observe(duration)


def track_call_failed(reason: str, campaign_id: str = "unknown"):
    """
    Record a failed call.

    Args:
        reason: Failure reason (timeout, error, busy, etc.)
        campaign_id: Campaign identifier for the call
    """
    active_calls.labels(worker_id=WORKER_ID, campaign_id=campaign_id).dec()
    websocket_connections.labels(worker_id=WORKER_ID).dec()
    calls_failed.labels(
        worker_id=WORKER_ID, campaign_id=campaign_id, reason=reason
    ).inc()


def track_compliance_block(block_type: str, campaign_id: str = "unknown"):
    """
    Record a compliance block event.

    Args:
        block_type: Type of block (dnc, time_restriction, state_restriction, etc.)
        campaign_id: Campaign identifier for the call
    """
    compliance_blocks.labels(
        worker_id=WORKER_ID, campaign_id=campaign_id, block_type=block_type
    ).inc()


def track_tts_latency(latency: float, voice: str = "default"):
    """Record TTS synthesis latency."""
    tts_latency_seconds.labels(worker_id=WORKER_ID, voice=voice).observe(latency)


def track_stt_latency(latency: float):
    """Record STT transcription latency."""
    stt_latency_seconds.labels(worker_id=WORKER_ID).observe(latency)


def track_llm_latency(latency: float, model: str = "qwen-32b"):
    """Record LLM response latency."""
    llm_latency_seconds.labels(worker_id=WORKER_ID, model=model).observe(latency)


def track_error(error_type: str, component: str):
    """Increment error counter."""
    errors_total.labels(
        worker_id=WORKER_ID,
        error_type=error_type,
        component=component,
    ).inc()


def track_webhook(endpoint: str, status: int):
    """Record webhook request."""
    webhook_requests_total.labels(
        worker_id=WORKER_ID,
        endpoint=endpoint,
        status=str(status),
    ).inc()


def track_api_request(method: str, endpoint: str, status: int, duration: float):
    """
    Record API request metrics.

    Args:
        method: HTTP method (GET, POST, etc.)
        endpoint: API endpoint path
        status: HTTP status code
        duration: Request duration in seconds
    """
    api_request_duration.labels(
        method=method, endpoint=endpoint, status=str(status)
    ).observe(duration)
    api_requests_total.labels(
        method=method, endpoint=endpoint, status=str(status)
    ).inc()


def update_memory_usage():
    """Update memory usage metric."""
    try:
        import psutil

        process = psutil.Process(os.getpid())
        memory_mb = process.memory_info().rss / 1024 / 1024
        memory_usage_mb.labels(worker_id=WORKER_ID).set(memory_mb)
    except ImportError:
        pass  # psutil not installed


def update_campaign_active_calls(campaign_id: str, campaign_name: str, count: int):
    """
    Update the active calls count for a campaign.

    Args:
        campaign_id: Campaign identifier
        campaign_name: Human-readable campaign name
        count: Current number of active calls
    """
    campaign_calls_active.labels(
        campaign_id=campaign_id, campaign_name=campaign_name
    ).set(count)


# =============================================================================
# TIMING DECORATORS AND CONTEXT MANAGERS
# =============================================================================


def timed_api_endpoint(endpoint: str, method: str = "POST"):
    """
    Decorator to time API endpoint execution.

    Args:
        endpoint: API endpoint path
        method: HTTP method (default: POST)
    """

    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start = time.perf_counter()
            status = "200"  # Default status
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception:
                status = "500"
                raise
            finally:
                duration = time.perf_counter() - start
                track_api_request(method, endpoint, int(status), duration)

        return wrapper

    return decorator


def timed_db_operation(operation: str, table: str):
    """Context manager to time database operations."""

    class Timer:
        def __enter__(self):
            self.start = time.perf_counter()
            return self

        def __exit__(self, *args):
            duration = time.perf_counter() - self.start
            db_query_duration.labels(operation=operation, table=table).observe(duration)

    return Timer()


@contextmanager
def track_call_duration(campaign_id: str = "unknown"):
    """
    Context manager to track call duration.

    Usage:
        with track_call_duration(campaign_id="123") as tracker:
            # ... call happens ...
            tracker.set_disposition("answered")
    """

    class CallTracker:
        def __init__(self):
            self.start = time.perf_counter()
            self.disposition = "unknown"
            self.campaign_id = campaign_id

        def set_disposition(self, disposition: str):
            self.disposition = disposition

        def get_duration(self) -> float:
            return time.perf_counter() - self.start

    tracker = CallTracker()
    track_call_started(campaign_id)
    try:
        yield tracker
    except Exception:
        track_call_failed("error", campaign_id)
        raise
    else:
        track_call_ended(tracker.disposition, tracker.get_duration(), campaign_id)


# =============================================================================
# FASTAPI ROUTER
# =============================================================================

router = APIRouter()


@router.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    # Update memory usage before generating metrics
    update_memory_usage()

    if MULTIPROCESS_MODE:
        # Multiprocess mode - generate from multiprocess registry
        output = generate_latest(registry)
    else:
        output = generate_latest(REGISTRY)

    return Response(
        content=output,
        media_type=CONTENT_TYPE_LATEST,
    )


@router.get("/metrics/json")
async def metrics_json():
    """JSON metrics endpoint for quick dashboards."""
    from api.media_stream import get_active_call_count

    update_memory_usage()

    return {
        "worker_id": WORKER_ID,
        "active_calls": get_active_call_count(),
        "memory_mb": memory_usage_mb.labels(worker_id=WORKER_ID)._value.get()
        if hasattr(memory_usage_mb.labels(worker_id=WORKER_ID), "_value")
        else 0,
    }


@router.get("/metrics/calls")
async def metrics_calls():
    """Get current call metrics summary."""
    from api.media_stream import get_active_call_count

    try:
        from core.dialer import get_dialer

        dialer = get_dialer()
        campaign_stats = {}
        for cid, campaign in dialer.campaigns.items():
            campaign_stats[cid] = {
                "name": campaign.name,
                "active_calls": dialer.campaign_concurrency.get(cid, 0),
                "leads_queued": len(dialer.lead_queues.get(cid, [])),
            }
    except Exception:
        campaign_stats = {}

    return {
        "worker_id": WORKER_ID,
        "total_active_calls": get_active_call_count(),
        "campaigns": campaign_stats,
    }


# =============================================================================
# INITIALIZATION
# =============================================================================


def init_metrics():
    """Initialize metrics on startup."""
    try:
        build_info.info(
            {
                "version": "1.0.0",
                "worker_id": WORKER_ID,
            }
        )
    except Exception:
        pass  # Info metric may fail in multiprocess mode

    # Initialize gauges to 0 with default campaign
    active_calls.labels(worker_id=WORKER_ID, campaign_id="unknown").set(0)
    websocket_connections.labels(worker_id=WORKER_ID).set(0)

    # Initial memory reading
    update_memory_usage()


# =============================================================================
# EXPORTED METRICS AND HELPERS
# =============================================================================

__all__ = [
    # Metrics
    "active_calls",
    "calls_total",
    "calls_started",
    "calls_completed",
    "calls_failed",
    "compliance_blocks",
    "call_duration_seconds",
    "api_request_duration",
    "api_requests_total",
    "websocket_connections",
    "tts_latency_seconds",
    "stt_latency_seconds",
    "llm_latency_seconds",
    "errors_total",
    "memory_usage_mb",
    "db_query_duration",
    "webhook_requests_total",
    "campaign_calls_active",
    "campaign_leads_processed",
    # Helpers
    "track_call_started",
    "track_call_ended",
    "track_call_failed",
    "track_compliance_block",
    "track_tts_latency",
    "track_stt_latency",
    "track_llm_latency",
    "track_error",
    "track_webhook",
    "track_api_request",
    "update_memory_usage",
    "update_campaign_active_calls",
    "track_call_duration",
    # Decorators
    "timed_api_endpoint",
    "timed_db_operation",
    # Router
    "router",
    "init_metrics",
    # Constants
    "WORKER_ID",
]
