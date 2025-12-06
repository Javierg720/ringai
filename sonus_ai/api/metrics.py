"""
Prometheus Metrics for RingAI.

Exposes key metrics for monitoring 500+ concurrent call performance:
- Active calls (gauge)
- Call duration histogram
- API latency
- Error rates
- TTS/STT latency
- Memory usage per worker
"""

import os
import time
import functools
from typing import Callable, Optional

from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    Info,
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
    "Sonus AI_build",
    "RingAI build information",
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Active calls gauge (most important metric)
active_calls = Gauge(
    "Sonus AI_active_calls",
    "Number of currently active calls",
    ["worker_id"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Total calls counter
calls_total = Counter(
    "Sonus AI_calls_total",
    "Total number of calls processed",
    ["worker_id", "disposition"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Call duration histogram (buckets for voice calls: 5s to 30min)
call_duration_seconds = Histogram(
    "Sonus AI_call_duration_seconds",
    "Call duration in seconds",
    ["worker_id", "disposition"],
    buckets=[5, 10, 30, 60, 120, 300, 600, 1200, 1800],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# API request latency
api_request_duration = Histogram(
    "Sonus AI_api_request_duration_seconds",
    "API request duration in seconds",
    ["method", "endpoint", "status"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# WebSocket connection gauge
websocket_connections = Gauge(
    "Sonus AI_websocket_connections",
    "Number of active WebSocket connections",
    ["worker_id"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# TTS latency histogram
tts_latency_seconds = Histogram(
    "Sonus AI_tts_latency_seconds",
    "TTS synthesis latency in seconds",
    ["worker_id", "voice"],
    buckets=[0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# STT latency histogram
stt_latency_seconds = Histogram(
    "Sonus AI_stt_latency_seconds",
    "STT transcription latency in seconds",
    ["worker_id"],
    buckets=[0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# LLM latency histogram
llm_latency_seconds = Histogram(
    "Sonus AI_llm_latency_seconds",
    "LLM response latency in seconds",
    ["worker_id", "model"],
    buckets=[0.1, 0.2, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Error counter
errors_total = Counter(
    "Sonus AI_errors_total",
    "Total number of errors",
    ["worker_id", "error_type", "component"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Memory usage gauge (in MB)
memory_usage_mb = Gauge(
    "Sonus AI_memory_usage_mb",
    "Process memory usage in megabytes",
    ["worker_id"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Database query latency
db_query_duration = Histogram(
    "Sonus AI_db_query_duration_seconds",
    "Database query duration in seconds",
    ["operation", "table"],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# SignalWire webhook counter
webhook_requests_total = Counter(
    "Sonus AI_webhook_requests_total",
    "Total webhook requests received",
    ["worker_id", "endpoint", "status"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# Campaign metrics
campaign_calls_active = Gauge(
    "Sonus AI_campaign_calls_active",
    "Active calls per campaign",
    ["campaign_id", "campaign_name"],
    registry=registry if not MULTIPROCESS_MODE else None,
)

# =============================================================================
# METRIC HELPERS
# =============================================================================


def track_call_started():
    """Increment active calls counter."""
    active_calls.labels(worker_id=WORKER_ID).inc()
    websocket_connections.labels(worker_id=WORKER_ID).inc()


def track_call_ended(disposition: str, duration: float):
    """Record call completion metrics."""
    active_calls.labels(worker_id=WORKER_ID).dec()
    websocket_connections.labels(worker_id=WORKER_ID).dec()
    calls_total.labels(worker_id=WORKER_ID, disposition=disposition).inc()
    call_duration_seconds.labels(worker_id=WORKER_ID, disposition=disposition).observe(
        duration
    )


def track_tts_latency(latency: float, voice: str = "default"):
    """Record TTS synthesis latency."""
    tts_latency_seconds.labels(worker_id=WORKER_ID, voice=voice).observe(latency)


def track_stt_latency(latency: float):
    """Record STT transcription latency."""
    stt_latency_seconds.labels(worker_id=WORKER_ID).observe(latency)


def track_llm_latency(latency: float, model: str = "llama-3.3-70b"):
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


def update_memory_usage():
    """Update memory usage metric."""
    try:
        import psutil

        process = psutil.Process(os.getpid())
        memory_mb = process.memory_info().rss / 1024 / 1024
        memory_usage_mb.labels(worker_id=WORKER_ID).set(memory_mb)
    except ImportError:
        pass  # psutil not installed


# =============================================================================
# TIMING DECORATORS
# =============================================================================


def timed_api_endpoint(endpoint: str):
    """Decorator to time API endpoint execution."""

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
                api_request_duration.labels(
                    method="POST",
                    endpoint=endpoint,
                    status=status,
                ).observe(duration)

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

    # Initialize gauges to 0
    active_calls.labels(worker_id=WORKER_ID).set(0)
    websocket_connections.labels(worker_id=WORKER_ID).set(0)

    # Initial memory reading
    update_memory_usage()
