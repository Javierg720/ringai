"""
Redis client with connection pooling and graceful fallback.

This module provides Redis connectivity for persisting critical dialer state:
- call_frequency: Per-phone call attempt tracking for TCPA compliance
- leads_in_progress: Set of leads currently being processed

Features:
- Connection pooling for efficient Redis connections
- REDIS_URL environment variable support (default: redis://localhost:6379)
- Graceful fallback to in-memory storage if Redis unavailable
- REDIS_ENABLED env var to toggle (default: false for backward compatibility)
"""

import os
import json
import time
from typing import Any, Dict, List, Optional, Set, Tuple, Union, TYPE_CHECKING
from collections import deque

from utils.logging import get_logger

log = get_logger(__name__)

# Configuration from environment
REDIS_ENABLED = os.getenv("REDIS_ENABLED", "false").lower() == "true"
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

# TTL for call frequency entries (24 hours)
CALL_FREQ_TTL_SECONDS = 86400  # 24 hours

# Try to import redis, but don't fail if not available
REDIS_AVAILABLE = False
try:
    import redis
    from redis import ConnectionPool, Redis
    from redis.exceptions import RedisError, ConnectionError as RedisConnectionError

    REDIS_AVAILABLE = True
except ImportError:
    log.warning("redis package not installed - Redis persistence disabled")
    # Create dummy types for type checking when redis is not installed
    ConnectionPool = None  # type: ignore
    Redis = None  # type: ignore


class InMemoryFallback:
    """In-memory fallback when Redis is unavailable.

    This provides the same interface as RedisClient but stores data
    in memory. Data will be lost on restart.
    """

    def __init__(self):
        self._call_frequency: Dict[str, deque] = {}
        self._leads_in_progress: Dict[str, Set[str]] = {}
        log.info("Using in-memory fallback for state persistence")

    def is_connected(self) -> bool:
        """Always returns True for in-memory."""
        return True

    # ==================== Call Frequency ====================

    def get_call_frequency(self, phone: str) -> List[Tuple[float, str]]:
        """Get call history for a phone number."""
        if phone not in self._call_frequency:
            return []
        return list(self._call_frequency[phone])

    def add_call_attempt(self, phone: str, campaign_id: str) -> bool:
        """Record a call attempt."""
        if phone not in self._call_frequency:
            self._call_frequency[phone] = deque(maxlen=100)
        self._call_frequency[phone].append((time.time(), campaign_id))
        return True

    def cleanup_old_entries(self, phone: str, cutoff_timestamp: float) -> int:
        """Remove entries older than cutoff."""
        if phone not in self._call_frequency:
            return 0

        old_len = len(self._call_frequency[phone])
        # Filter to only keep entries newer than cutoff
        self._call_frequency[phone] = deque(
            (ts, cid)
            for ts, cid in self._call_frequency[phone]
            if ts >= cutoff_timestamp
        )
        return old_len - len(self._call_frequency[phone])

    def get_all_call_frequency_phones(self) -> List[str]:
        """Get all phones with call frequency data."""
        return list(self._call_frequency.keys())

    def load_call_frequency_to_memory(self) -> Dict[str, deque]:
        """Return in-memory call frequency dict."""
        return {k: deque(v, maxlen=100) for k, v in self._call_frequency.items()}

    # ==================== Leads In Progress ====================

    def add_lead_in_progress(self, campaign_id: str, lead_id: str) -> bool:
        """Add a lead to in-progress set."""
        if campaign_id not in self._leads_in_progress:
            self._leads_in_progress[campaign_id] = set()
        self._leads_in_progress[campaign_id].add(lead_id)
        return True

    def remove_lead_in_progress(self, campaign_id: str, lead_id: str) -> bool:
        """Remove a lead from in-progress set."""
        if campaign_id in self._leads_in_progress:
            self._leads_in_progress[campaign_id].discard(lead_id)
            return True
        return False

    def get_leads_in_progress(self, campaign_id: str) -> Set[str]:
        """Get all leads in progress for a campaign."""
        return self._leads_in_progress.get(campaign_id, set()).copy()

    def get_all_leads_in_progress(self) -> Set[str]:
        """Get all leads in progress across all campaigns."""
        result = set()
        for leads in self._leads_in_progress.values():
            result.update(leads)
        return result

    def clear_leads_in_progress(self, campaign_id: str) -> int:
        """Clear all leads in progress for a campaign."""
        if campaign_id in self._leads_in_progress:
            count = len(self._leads_in_progress[campaign_id])
            self._leads_in_progress[campaign_id] = set()
            return count
        return 0

    def load_leads_in_progress_to_memory(self) -> Set[str]:
        """Return in-memory leads in progress set."""
        return self.get_all_leads_in_progress()

    def close(self) -> None:
        """No-op for in-memory."""
        pass


class RedisClient:
    """Redis client with connection pooling for dialer state persistence.

    Provides methods for:
    - Call frequency tracking (per-phone call attempts)
    - Leads in progress tracking (per-campaign)

    Uses connection pooling for efficient Redis connections.
    Automatically falls back to in-memory on connection errors.
    """

    def __init__(self, redis_url: str = REDIS_URL):
        """Initialize Redis client with connection pool.

        Args:
            redis_url: Redis connection URL (default from REDIS_URL env var)
        """
        self._redis_url = redis_url
        self._pool: Any = None
        self._client: Any = None
        self._connected = False
        self._fallback = InMemoryFallback()

        self._connect()

    def _connect(self) -> bool:
        """Establish Redis connection with pooling."""
        if not REDIS_AVAILABLE:
            log.warning("Redis package not available, using in-memory fallback")
            return False

        try:
            # Import here to avoid issues when redis is not installed
            from redis import ConnectionPool as CP, Redis as R

            self._pool = CP.from_url(
                self._redis_url,
                max_connections=10,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
            )
            self._client = R(connection_pool=self._pool)

            # Test connection
            self._client.ping()
            self._connected = True
            log.info(f"Redis connected successfully: {self._redis_url}")
            return True

        except Exception as e:
            log.warning(f"Redis connection failed: {e} - using in-memory fallback")
            self._connected = False
            return False

    def is_connected(self) -> bool:
        """Check if Redis is connected."""
        if not self._connected or self._client is None:
            return False

        try:
            self._client.ping()
            return True
        except Exception:
            self._connected = False
            return False

    def _ensure_connected(self) -> bool:
        """Ensure Redis is connected, attempt reconnect if needed."""
        if self.is_connected():
            return True

        # Try to reconnect
        return self._connect()

    # ==================== Call Frequency ====================

    def _call_freq_key(self, phone: str) -> str:
        """Generate Redis key for call frequency."""
        return f"call_freq:{phone}"

    def get_call_frequency(self, phone: str) -> List[Tuple[float, str]]:
        """Get call history for a phone number.

        Args:
            phone: Normalized phone number

        Returns:
            List of (timestamp, campaign_id) tuples
        """
        if not self._ensure_connected() or self._client is None:
            return self._fallback.get_call_frequency(phone)

        try:
            key = self._call_freq_key(phone)
            data = self._client.lrange(key, 0, -1)

            result = []
            for item in data:
                try:
                    entry = json.loads(item)
                    result.append((entry["ts"], entry["cid"]))
                except (json.JSONDecodeError, KeyError):
                    continue

            return result

        except Exception as e:
            log.warning(f"Redis get_call_frequency error for {phone}: {e}")
            return self._fallback.get_call_frequency(phone)

    def add_call_attempt(self, phone: str, campaign_id: str) -> bool:
        """Record a call attempt for a phone number.

        Args:
            phone: Normalized phone number
            campaign_id: Campaign identifier

        Returns:
            True if successful
        """
        if not self._ensure_connected() or self._client is None:
            return self._fallback.add_call_attempt(phone, campaign_id)

        try:
            key = self._call_freq_key(phone)
            entry = json.dumps({"ts": time.time(), "cid": campaign_id})

            # Use pipeline for atomic operations
            pipe = self._client.pipeline()
            pipe.rpush(key, entry)
            pipe.expire(key, CALL_FREQ_TTL_SECONDS)
            pipe.execute()

            # Also update fallback for consistency
            self._fallback.add_call_attempt(phone, campaign_id)
            return True

        except Exception as e:
            log.warning(f"Redis add_call_attempt error for {phone}: {e}")
            return self._fallback.add_call_attempt(phone, campaign_id)

    def cleanup_old_entries(self, phone: str, cutoff_timestamp: float) -> int:
        """Remove entries older than cutoff timestamp.

        Args:
            phone: Normalized phone number
            cutoff_timestamp: Unix timestamp cutoff

        Returns:
            Number of entries removed
        """
        if not self._ensure_connected() or self._client is None:
            return self._fallback.cleanup_old_entries(phone, cutoff_timestamp)

        try:
            key = self._call_freq_key(phone)

            # Get all entries
            data = self._client.lrange(key, 0, -1)

            # Filter to keep only entries newer than cutoff
            keep_entries = []
            removed_count = 0

            for item in data:
                try:
                    entry = json.loads(item)
                    if entry["ts"] >= cutoff_timestamp:
                        keep_entries.append(item)
                    else:
                        removed_count += 1
                except (json.JSONDecodeError, KeyError):
                    removed_count += 1

            if removed_count > 0:
                # Replace list with filtered entries
                pipe = self._client.pipeline()
                pipe.delete(key)
                if keep_entries:
                    pipe.rpush(key, *keep_entries)
                    pipe.expire(key, CALL_FREQ_TTL_SECONDS)
                pipe.execute()

            return removed_count

        except Exception as e:
            log.warning(f"Redis cleanup_old_entries error for {phone}: {e}")
            return self._fallback.cleanup_old_entries(phone, cutoff_timestamp)

    def get_all_call_frequency_phones(self) -> List[str]:
        """Get all phone numbers with call frequency data.

        Returns:
            List of phone numbers
        """
        if not self._ensure_connected() or self._client is None:
            return self._fallback.get_all_call_frequency_phones()

        try:
            # Scan for all call_freq:* keys
            cursor = 0
            phones = []

            while True:
                cursor, keys = self._client.scan(cursor, match="call_freq:*", count=100)
                for key in keys:
                    # Extract phone from key
                    if isinstance(key, bytes):
                        key = key.decode()
                    phone = key.replace("call_freq:", "")
                    phones.append(phone)

                if cursor == 0:
                    break

            return phones

        except Exception as e:
            log.warning(f"Redis get_all_call_frequency_phones error: {e}")
            return self._fallback.get_all_call_frequency_phones()

    def load_call_frequency_to_memory(self) -> Dict[str, deque]:
        """Load all call frequency data from Redis into memory dict.

        Used during startup to populate in-memory call_frequency dict.

        Returns:
            Dict mapping phone -> deque of (timestamp, campaign_id) tuples
        """
        result: Dict[str, deque] = {}

        if not self._ensure_connected():
            log.warning("Redis not connected, cannot load call frequency data")
            return result

        try:
            phones = self.get_all_call_frequency_phones()
            loaded = 0

            for phone in phones:
                history = self.get_call_frequency(phone)
                if history:
                    result[phone] = deque(history, maxlen=100)
                    loaded += 1

            log.info(f"Loaded call frequency data for {loaded} phone(s) from Redis")
            return result

        except Exception as e:
            log.warning(f"Error loading call frequency from Redis: {e}")
            return result

    # ==================== Leads In Progress ====================

    def _leads_key(self, campaign_id: str) -> str:
        """Generate Redis key for leads in progress."""
        return f"leads_in_progress:{campaign_id}"

    def add_lead_in_progress(self, campaign_id: str, lead_id: str) -> bool:
        """Add a lead to the in-progress set for a campaign.

        Args:
            campaign_id: Campaign identifier
            lead_id: Lead identifier

        Returns:
            True if successful
        """
        if not self._ensure_connected() or self._client is None:
            return self._fallback.add_lead_in_progress(campaign_id, lead_id)

        try:
            key = self._leads_key(campaign_id)
            self._client.sadd(key, lead_id)
            # Also update fallback
            self._fallback.add_lead_in_progress(campaign_id, lead_id)
            return True

        except Exception as e:
            log.warning(f"Redis add_lead_in_progress error: {e}")
            return self._fallback.add_lead_in_progress(campaign_id, lead_id)

    def remove_lead_in_progress(self, campaign_id: str, lead_id: str) -> bool:
        """Remove a lead from the in-progress set for a campaign.

        Args:
            campaign_id: Campaign identifier
            lead_id: Lead identifier

        Returns:
            True if successful
        """
        if not self._ensure_connected() or self._client is None:
            return self._fallback.remove_lead_in_progress(campaign_id, lead_id)

        try:
            key = self._leads_key(campaign_id)
            self._client.srem(key, lead_id)
            # Also update fallback
            self._fallback.remove_lead_in_progress(campaign_id, lead_id)
            return True

        except Exception as e:
            log.warning(f"Redis remove_lead_in_progress error: {e}")
            return self._fallback.remove_lead_in_progress(campaign_id, lead_id)

    def get_leads_in_progress(self, campaign_id: str) -> Set[str]:
        """Get all leads in progress for a campaign.

        Args:
            campaign_id: Campaign identifier

        Returns:
            Set of lead IDs
        """
        if not self._ensure_connected() or self._client is None:
            return self._fallback.get_leads_in_progress(campaign_id)

        try:
            key = self._leads_key(campaign_id)
            members = self._client.smembers(key)

            # Convert bytes to strings if needed
            result = set()
            for m in members:
                if isinstance(m, bytes):
                    result.add(m.decode())
                else:
                    result.add(m)

            return result

        except Exception as e:
            log.warning(f"Redis get_leads_in_progress error: {e}")
            return self._fallback.get_leads_in_progress(campaign_id)

    def get_all_leads_in_progress(self) -> Set[str]:
        """Get all leads in progress across all campaigns.

        Returns:
            Set of all lead IDs currently in progress
        """
        if not self._ensure_connected() or self._client is None:
            return self._fallback.get_all_leads_in_progress()

        try:
            result = set()
            cursor = 0

            while True:
                cursor, keys = self._client.scan(
                    cursor, match="leads_in_progress:*", count=100
                )
                for key in keys:
                    members = self._client.smembers(key)
                    for m in members:
                        if isinstance(m, bytes):
                            result.add(m.decode())
                        else:
                            result.add(m)

                if cursor == 0:
                    break

            return result

        except Exception as e:
            log.warning(f"Redis get_all_leads_in_progress error: {e}")
            return self._fallback.get_all_leads_in_progress()

    def clear_leads_in_progress(self, campaign_id: str) -> int:
        """Clear all leads in progress for a campaign.

        Args:
            campaign_id: Campaign identifier

        Returns:
            Number of leads cleared
        """
        if not self._ensure_connected() or self._client is None:
            return self._fallback.clear_leads_in_progress(campaign_id)

        try:
            key = self._leads_key(campaign_id)
            count = self._client.scard(key)
            self._client.delete(key)
            # Also clear fallback
            self._fallback.clear_leads_in_progress(campaign_id)
            return count

        except Exception as e:
            log.warning(f"Redis clear_leads_in_progress error: {e}")
            return self._fallback.clear_leads_in_progress(campaign_id)

    def load_leads_in_progress_to_memory(self) -> Set[str]:
        """Load all leads in progress from Redis.

        Used during startup to populate in-memory leads_in_progress set.

        Returns:
            Set of all lead IDs currently in progress
        """
        if not self._ensure_connected():
            log.warning("Redis not connected, cannot load leads in progress")
            return set()

        try:
            leads = self.get_all_leads_in_progress()
            log.info(f"Loaded {len(leads)} lead(s) in progress from Redis")
            return leads

        except Exception as e:
            log.warning(f"Error loading leads in progress from Redis: {e}")
            return set()

    def close(self) -> None:
        """Close Redis connection."""
        if self._pool:
            try:
                self._pool.disconnect()
            except Exception:
                pass
        self._connected = False
        log.info("Redis connection closed")


# Type alias for the client (can be either RedisClient or InMemoryFallback)
RedisClientType = Union[RedisClient, InMemoryFallback]

# Singleton instance
_redis_client: Optional[RedisClientType] = None


def get_redis_client() -> RedisClientType:
    """Get or create Redis client singleton.

    Returns:
        RedisClient instance (or InMemoryFallback if Redis unavailable)
    """
    global _redis_client

    if _redis_client is None:
        if REDIS_ENABLED and REDIS_AVAILABLE:
            _redis_client = RedisClient()
        else:
            if not REDIS_ENABLED:
                log.info(
                    "Redis disabled (REDIS_ENABLED=false), using in-memory storage"
                )
            _redis_client = InMemoryFallback()

    return _redis_client


def close_redis_client() -> None:
    """Close the Redis client singleton."""
    global _redis_client

    if _redis_client is not None:
        _redis_client.close()
        _redis_client = None
