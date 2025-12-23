"""
Sonus AI - Predictive Dialer
Bot pool management with ratio-based predictive dialing
Handles configurable concurrent bots, campaigns, lead queues, and compliance

Features:
- Campaign-level concurrency limits
- Daily/hourly call caps per number (TCPA compliance)
- Exponential backoff retry logic
- Timezone-aware calling hours enforcement
"""

import asyncio
import heapq
import random
import re
from typing import Dict, List, Optional, Set, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, time as dt_time
from enum import Enum
from collections import defaultdict, deque
import time

import pytz

from utils.logging import get_logger, bind_context, clear_context

# ========== Input Validation Constants (WHITELIST APPROACH) ==========
PHONE_MIN_DIGITS = 10
PHONE_MAX_DIGITS = 15

# Whitelist patterns - ONLY these formats are allowed (prevents command injection)
# Phone number: optional + prefix followed by 10-15 digits only
PHONE_WHITELIST_PATTERN = re.compile(r"^\+?[0-9]{10,15}$")
# E.164 format: + followed by 10-15 digits
E164_WHITELIST_PATTERN = re.compile(r"^\+[0-9]{10,15}$")
# Alphanumeric caller ID (for internal names): letters, numbers, max 32 chars
ALPHANUMERIC_CALLER_ID_PATTERN = re.compile(r"^[a-zA-Z0-9]{1,32}$")
# Extension whitelist: alphanumeric with underscore/hyphen, 1-32 chars
EXTENSION_WHITELIST_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")
# Context whitelist: alphanumeric with underscore/hyphen, 1-64 chars
CONTEXT_WHITELIST_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
# Trunk name whitelist: alphanumeric with underscore/hyphen, 1-32 chars
TRUNK_WHITELIST_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")


class InputValidationError(ValueError):
    """Raised when input validation fails."""

    pass


def validate_phone_number(phone: str) -> Tuple[bool, str, str]:
    """
    Validate and normalize a phone number using WHITELIST approach.

    Only allows digits 0-9 and optional + prefix, length 10-15 digits.
    This prevents command injection by rejecting any non-whitelisted characters.

    Args:
        phone: Raw phone number string

    Returns:
        Tuple of (is_valid, normalized_number, error_message)
    """
    if not phone:
        return False, "", "Phone number cannot be empty"

    if not isinstance(phone, str):
        return False, "", f"Phone number must be a string, got {type(phone).__name__}"

    # Strip whitespace only
    phone = phone.strip()

    # WHITELIST CHECK FIRST: Reject if contains ANY non-whitelisted characters
    # Only allow: digits, +, and common separators (-, space, parens, dots) for flexibility
    # Then we extract just digits for the normalized form
    allowed_chars_pattern = re.compile(r"^[\+0-9()\-\.\s]+$")
    if not allowed_chars_pattern.match(phone):
        return (
            False,
            "",
            "Phone number rejected: contains invalid characters. Only digits, +, -, (), ., and spaces allowed.",
        )

    # Extract only digits for normalization
    digits_only = re.sub(r"[^0-9]", "", phone)

    # Handle US numbers with country code (11 digits starting with 1)
    if len(digits_only) == 11 and digits_only.startswith("1"):
        digits_only = digits_only[1:]

    # Build normalized form
    normalized = digits_only

    # WHITELIST CHECK: Must match strict digit pattern
    if not PHONE_WHITELIST_PATTERN.match(normalized):
        return (
            False,
            "",
            f"Phone number rejected: must be 10-15 digits only (got {len(digits_only)} digits)",
        )

    # Validate length explicitly
    if len(normalized) < PHONE_MIN_DIGITS:
        return (
            False,
            "",
            f"Phone number too short: {len(normalized)} digits (minimum {PHONE_MIN_DIGITS})",
        )

    if len(normalized) > PHONE_MAX_DIGITS:
        return (
            False,
            "",
            f"Phone number too long: {len(normalized)} digits (maximum {PHONE_MAX_DIGITS})",
        )

    return True, normalized, "OK"


def validate_caller_id(caller_id: str) -> Tuple[bool, str]:
    """
    Validate caller ID format using WHITELIST approach.

    Allowed formats:
    - E.164: + followed by 10-15 digits
    - Alphanumeric: letters and numbers only, max 32 chars (for internal names)
    - Empty string (uses default)

    This prevents command injection by rejecting any non-whitelisted characters.

    Args:
        caller_id: Caller ID string

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not caller_id:
        return True, "OK"

    if not isinstance(caller_id, str):
        return False, f"Caller ID must be a string, got {type(caller_id).__name__}"

    # Strip whitespace
    caller_id = caller_id.strip()

    # WHITELIST CHECK 1: E.164 format (+ followed by 10-15 digits)
    if E164_WHITELIST_PATTERN.match(caller_id):
        return True, "OK"

    # WHITELIST CHECK 2: Alphanumeric internal name (letters/numbers only, max 32 chars)
    if ALPHANUMERIC_CALLER_ID_PATTERN.match(caller_id):
        return True, "OK"

    return (
        False,
        f"Invalid caller_id format: '{caller_id}'. Must be E.164 format (+XXXXXXXXXXX with 10-15 digits) or alphanumeric (max 32 chars)",
    )


def sanitize_for_asterisk(value: str, value_type: str = "phone") -> str:
    """
    Validate a string value for Asterisk CLI using WHITELIST approach.

    REJECTS (does not sanitize) any value that doesn't match the whitelist.
    This prevents command injection by only allowing known-safe patterns.

    Args:
        value: Raw string value
        value_type: Type of value - "phone", "extension", or "context"

    Returns:
        The original value if it passes whitelist validation

    Raises:
        InputValidationError: If value doesn't match the whitelist pattern
    """
    if not value:
        return ""

    if not isinstance(value, str):
        raise InputValidationError(
            f"Value must be a string, got {type(value).__name__}"
        )

    # Strip whitespace
    value = value.strip()

    # WHITELIST VALIDATION based on type - REJECT if no match
    if value_type == "phone":
        # Phone numbers: optional + followed by 10-15 digits only
        if not PHONE_WHITELIST_PATTERN.match(value):
            raise InputValidationError(
                f"Phone number rejected: must match pattern +?[0-9]{{10,15}}, got '{value}'"
            )
    elif value_type == "extension":
        # Extensions: alphanumeric with underscore/hyphen, 1-32 chars
        if not EXTENSION_WHITELIST_PATTERN.match(value):
            raise InputValidationError(
                f"Extension rejected: must match pattern [a-zA-Z0-9_-]{{1,32}}, got '{value}'"
            )
    elif value_type == "context":
        # Contexts: alphanumeric with underscore/hyphen, 1-64 chars
        if not CONTEXT_WHITELIST_PATTERN.match(value):
            raise InputValidationError(
                f"Context rejected: must match pattern [a-zA-Z0-9_-]{{1,64}}, got '{value}'"
            )
    elif value_type == "trunk":
        # Trunk names: alphanumeric with underscore/hyphen, 1-32 chars
        if not TRUNK_WHITELIST_PATTERN.match(value):
            raise InputValidationError(
                f"Trunk name rejected: must match pattern [a-zA-Z0-9_-]{{1,32}}, got '{value}'"
            )
    else:
        raise InputValidationError(f"Unknown value_type: {value_type}")

    # Value passed whitelist - return as-is (no sanitization needed)
    return value


def validate_extension(extension: str) -> Tuple[bool, str]:
    """
    Validate Asterisk extension format using WHITELIST approach.

    Only allows alphanumeric characters, underscore, and hyphen.
    Maximum 32 characters.

    Args:
        extension: Extension string

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not extension:
        return False, "Extension cannot be empty"

    if not isinstance(extension, str):
        return False, f"Extension must be a string, got {type(extension).__name__}"

    # Strip whitespace
    extension = extension.strip()

    # WHITELIST CHECK: alphanumeric with underscore/hyphen, 1-32 chars
    if not EXTENSION_WHITELIST_PATTERN.match(extension):
        return (
            False,
            f"Extension rejected: must be alphanumeric with _/- only, 1-32 chars. Got: '{extension}'",
        )

    return True, "OK"


def validate_context(context: str) -> Tuple[bool, str]:
    """
    Validate Asterisk context format using WHITELIST approach.

    Only allows alphanumeric characters, underscore, and hyphen.
    Maximum 64 characters.

    Args:
        context: Context string

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not context:
        return False, "Context cannot be empty"

    if not isinstance(context, str):
        return False, f"Context must be a string, got {type(context).__name__}"

    # Strip whitespace
    context = context.strip()

    # WHITELIST CHECK: alphanumeric with underscore/hyphen, 1-64 chars
    if not CONTEXT_WHITELIST_PATTERN.match(context):
        return (
            False,
            f"Context rejected: must be alphanumeric with _/- only, 1-64 chars. Got: '{context}'",
        )

    return True, "OK"


def validate_trunk_name(trunk: str) -> Tuple[bool, str]:
    """
    Validate Asterisk trunk name using WHITELIST approach.

    Only allows alphanumeric characters, underscore, and hyphen.
    Maximum 32 characters.

    Args:
        trunk: Trunk name string

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not trunk:
        return False, "Trunk name cannot be empty"

    if not isinstance(trunk, str):
        return False, f"Trunk name must be a string, got {type(trunk).__name__}"

    # Strip whitespace
    trunk = trunk.strip()

    # WHITELIST CHECK: alphanumeric with underscore/hyphen, 1-32 chars
    if not TRUNK_WHITELIST_PATTERN.match(trunk):
        return (
            False,
            f"Trunk name rejected: must be alphanumeric with _/- only, 1-32 chars. Got: '{trunk}'",
        )

    return True, "OK"


# Memory management constants
MAX_CALL_TIMESTAMPS = 7200  # Keep 2 hours of timestamps (assuming ~1 call/second max)
MAX_CALL_DURATIONS = 1000  # Keep last 1000 call durations
MAX_CALL_FREQUENCY_ENTRIES = 100  # Max entries per phone in frequency tracker
MAX_CALL_FREQUENCY_PHONES = 10000  # Max unique phone numbers to track
MAX_LEADS_IN_PROGRESS = 500  # Max leads in progress at once
MAX_CALL_STATUS_CALLBACKS = 1000  # Max pending call status callbacks
CLEANUP_INTERVAL_SECONDS = 60  # Run cleanup every 60 seconds
STALE_LEAD_TIMEOUT_SECONDS = 3600  # Consider leads stale after 1 hour
STALE_CALLBACK_TIMEOUT_SECONDS = 300  # Consider callbacks stale after 5 minutes
DB_SYNC_INTERVAL_SECONDS = 30  # Sync in-memory state to DB every 30 seconds
STATS_CACHE_TTL_SECONDS = 5.0  # Stats cache time-to-live in seconds

# Retry configuration
DEFAULT_MAX_RETRY_ATTEMPTS = 2
RETRY_BASE_SECONDS = 60  # 1 minute base for exponential backoff
RETRY_MAX_SECONDS = 3600  # 1 hour max backoff

# TCPA compliance defaults
DEFAULT_MAX_CALLS_PER_DAY = 3
DEFAULT_MAX_CALLS_PER_HOUR = 1
CALLING_HOURS_START = dt_time(8, 0)  # 8:00 AM local
CALLING_HOURS_END = dt_time(21, 0)  # 9:00 PM local

# Telephony manager - supports both SignalWire Cloud and Asterisk/VoIP Studio
import os

# Redis persistence (optional - toggle with REDIS_ENABLED env var)
REDIS_ENABLED = os.getenv("REDIS_ENABLED", "false").lower() == "true"

# Bot pool configuration - configurable via environment variable
DEFAULT_MAX_BOTS = int(
    os.getenv("MAX_BOTS", "100")
)  # Default 100, configurable via MAX_BOTS env var
MIN_ALLOWED_BOTS = 1  # Minimum allowed value for max_bots
MAX_ALLOWED_BOTS = 1000  # Maximum allowed value for max_bots
BOT_LIMIT_WARNING_THRESHOLD = 0.9  # Warn when at 90% of max_bots

# Check which telephony backend to use
USE_SIGNALWIRE = os.getenv("USE_SIGNALWIRE", "false").lower() == "true"

if USE_SIGNALWIRE:
    from core.signalwire_manager import get_signalwire_manager as get_telephony_manager
else:
    # Use Asterisk AMI for VoIP Studio
    from core.asterisk_ami import get_ami_client as get_telephony_manager

# Placeholder imports - these modules will be implemented separately
# from core.bot import Bot

# Compliance checker for DNC/TCPA enforcement
from core.compliance import get_compliance_checker
from utils.storage import get_db

# Redis client for optional state persistence
from utils.redis_client import get_redis_client, REDIS_ENABLED

log = get_logger(__name__)


# ========== Circuit Breaker Pattern ==========


class CircuitState(Enum):
    """Circuit breaker states"""

    CLOSED = "closed"  # Normal operation - requests pass through
    OPEN = "open"  # Failing - requests blocked
    HALF_OPEN = "half_open"  # Testing - limited requests allowed


class CircuitBreakerOpenError(Exception):
    """Raised when circuit breaker is open and blocks an operation."""

    pass


class CircuitBreaker:
    """
    Circuit breaker pattern implementation for resilient external service calls.

    States:
    - CLOSED: Normal operation, all requests pass through
    - OPEN: Circuit tripped due to failures, all requests fail fast
    - HALF_OPEN: Testing if service recovered, limited requests allowed

    Transitions:
    - CLOSED -> OPEN: After failure_threshold consecutive failures
    - OPEN -> HALF_OPEN: After recovery_timeout seconds
    - HALF_OPEN -> CLOSED: After success_threshold consecutive successes
    - HALF_OPEN -> OPEN: On any failure
    """

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        success_threshold: int = 2,
        backoff_base: float = 1.0,
        backoff_max: float = 30.0,
    ):
        """
        Initialize circuit breaker.

        Args:
            name: Circuit breaker name for logging/metrics
            failure_threshold: Consecutive failures to trip circuit (default: 5)
            recovery_timeout: Seconds before testing recovery (default: 30)
            success_threshold: Successes in HALF_OPEN to close circuit (default: 2)
            backoff_base: Base seconds for exponential backoff (default: 1)
            backoff_max: Maximum backoff seconds (default: 30)
        """
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max

        # State tracking
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time: Optional[float] = None
        self._last_state_change: float = time.time()

        # Metrics
        self._trip_count = 0
        self._total_failures = 0
        self._total_successes = 0
        self._total_blocked = 0

        # Lock for thread safety
        self._lock = asyncio.Lock()

        log.info(
            "circuit_breaker_created",
            name=name,
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
            success_threshold=success_threshold,
        )

    @property
    def state(self) -> CircuitState:
        """Get current circuit state."""
        return self._state

    @property
    def is_closed(self) -> bool:
        """Check if circuit is closed (normal operation)."""
        return self._state == CircuitState.CLOSED

    @property
    def is_open(self) -> bool:
        """Check if circuit is open (failing)."""
        return self._state == CircuitState.OPEN

    @property
    def is_half_open(self) -> bool:
        """Check if circuit is half-open (testing)."""
        return self._state == CircuitState.HALF_OPEN

    @property
    def trip_count(self) -> int:
        """Number of times circuit has tripped."""
        return self._trip_count

    def get_metrics(self) -> Dict[str, Any]:
        """Get circuit breaker metrics."""
        return {
            "name": self.name,
            "state": self._state.value,
            "failure_count": self._failure_count,
            "success_count": self._success_count,
            "trip_count": self._trip_count,
            "total_failures": self._total_failures,
            "total_successes": self._total_successes,
            "total_blocked": self._total_blocked,
            "last_failure_time": self._last_failure_time,
            "seconds_since_state_change": time.time() - self._last_state_change,
        }

    def _calculate_backoff(self, attempt: int) -> float:
        """
        Calculate exponential backoff delay.

        Backoff schedule: 1s, 2s, 4s, 8s, ... up to max (default 30s)

        Args:
            attempt: Attempt number (0-based)

        Returns:
            Backoff delay in seconds
        """
        delay = self.backoff_base * (2**attempt)
        return min(delay, self.backoff_max)

    async def _check_state_transition(self) -> None:
        """Check and perform state transitions based on timeouts."""
        if self._state == CircuitState.OPEN:
            # Check if recovery timeout has elapsed
            if self._last_failure_time:
                elapsed = time.time() - self._last_failure_time
                if elapsed >= self.recovery_timeout:
                    self._state = CircuitState.HALF_OPEN
                    self._success_count = 0
                    self._last_state_change = time.time()
                    log.info(
                        "circuit_breaker_half_open",
                        name=self.name,
                        elapsed_seconds=elapsed,
                    )

    async def can_execute(self) -> bool:
        """
        Check if request can be executed.

        Returns:
            True if request can proceed, False if blocked
        """
        async with self._lock:
            await self._check_state_transition()

            if self._state == CircuitState.CLOSED:
                return True
            elif self._state == CircuitState.HALF_OPEN:
                # Allow limited requests in half-open state
                return True
            else:  # OPEN
                self._total_blocked += 1
                return False

    async def record_success(self) -> None:
        """Record a successful operation."""
        async with self._lock:
            self._total_successes += 1
            self._failure_count = 0  # Reset consecutive failures

            if self._state == CircuitState.HALF_OPEN:
                self._success_count += 1
                if self._success_count >= self.success_threshold:
                    # Transition to CLOSED
                    self._state = CircuitState.CLOSED
                    self._success_count = 0
                    self._last_state_change = time.time()
                    log.info(
                        "circuit_breaker_closed",
                        name=self.name,
                        reason="success_threshold_reached",
                    )

    async def record_failure(self) -> None:
        """Record a failed operation."""
        async with self._lock:
            self._total_failures += 1
            self._failure_count += 1
            self._last_failure_time = time.time()

            if self._state == CircuitState.HALF_OPEN:
                # Any failure in half-open trips back to open
                self._state = CircuitState.OPEN
                self._trip_count += 1
                self._last_state_change = time.time()
                log.warning(
                    "circuit_breaker_tripped",
                    name=self.name,
                    reason="failure_in_half_open",
                    trip_count=self._trip_count,
                )
            elif self._state == CircuitState.CLOSED:
                if self._failure_count >= self.failure_threshold:
                    # Trip the circuit
                    self._state = CircuitState.OPEN
                    self._trip_count += 1
                    self._last_state_change = time.time()
                    log.warning(
                        "circuit_breaker_tripped",
                        name=self.name,
                        reason="failure_threshold_reached",
                        failure_count=self._failure_count,
                        trip_count=self._trip_count,
                    )

    async def execute(
        self,
        func,
        *args,
        fallback=None,
        **kwargs,
    ):
        """
        Execute a function with circuit breaker protection.

        Args:
            func: Async function to execute
            *args: Function arguments
            fallback: Value to return if circuit is open (default: None)
            **kwargs: Function keyword arguments

        Returns:
            Function result or fallback value

        Raises:
            CircuitBreakerOpenError: If circuit is open and no fallback provided
        """
        if not await self.can_execute():
            log.warning(
                "circuit_breaker_blocked",
                name=self.name,
                state=self._state.value,
                total_blocked=self._total_blocked,
            )
            if fallback is not None:
                return fallback
            raise CircuitBreakerOpenError(
                f"Circuit breaker '{self.name}' is OPEN - operation blocked"
            )

        try:
            result = await func(*args, **kwargs)
            await self.record_success()
            return result
        except Exception as e:
            await self.record_failure()
            log.warning(
                "circuit_breaker_failure",
                name=self.name,
                error=str(e),
                failure_count=self._failure_count,
            )
            raise

    async def execute_with_retry(
        self,
        func,
        *args,
        max_retries: int = 3,
        fallback=None,
        **kwargs,
    ):
        """
        Execute a function with circuit breaker and exponential backoff retry.

        Args:
            func: Async function to execute
            *args: Function arguments
            max_retries: Maximum retry attempts (default: 3)
            fallback: Value to return if all retries fail (default: None)
            **kwargs: Function keyword arguments

        Returns:
            Function result or fallback value
        """
        last_exception = None

        for attempt in range(max_retries + 1):
            if not await self.can_execute():
                log.warning(
                    "circuit_breaker_blocked",
                    name=self.name,
                    state=self._state.value,
                    attempt=attempt,
                )
                if fallback is not None:
                    return fallback
                raise CircuitBreakerOpenError(
                    f"Circuit breaker '{self.name}' is OPEN - operation blocked"
                )

            try:
                result = await func(*args, **kwargs)
                await self.record_success()
                return result
            except Exception as e:
                last_exception = e
                await self.record_failure()

                if attempt < max_retries:
                    backoff = self._calculate_backoff(attempt)
                    log.warning(
                        "circuit_breaker_retry",
                        name=self.name,
                        attempt=attempt + 1,
                        max_retries=max_retries,
                        backoff_seconds=backoff,
                        error=str(e),
                    )
                    await asyncio.sleep(backoff)
                else:
                    log.error(
                        "circuit_breaker_exhausted",
                        name=self.name,
                        max_retries=max_retries,
                        error=str(e),
                    )

        # All retries exhausted
        if fallback is not None:
            return fallback
        if last_exception:
            raise last_exception
        return None

    def reset(self) -> None:
        """Manually reset circuit breaker to CLOSED state."""
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_state_change = time.time()
        log.info("circuit_breaker_reset", name=self.name)


class CampaignState(Enum):
    """Campaign states"""

    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"


class BotState(Enum):
    """Bot states"""

    IDLE = "idle"
    DIALING = "dialing"
    RINGING = "ringing"
    TALKING = "talking"
    WRAPUP = "wrapup"
    ERROR = "error"


@dataclass
class Lead:
    """Represents a lead to be dialed"""

    lead_id: str
    phone_number: str
    campaign_id: str
    priority: int = 0
    attempts: int = 0
    last_attempt: Optional[datetime] = None
    next_attempt_time: Optional[float] = (
        None  # Unix timestamp when lead can be dialed again
    )
    name: str = ""  # Lead name for prompt variable substitution
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __lt__(self, other):
        """For priority queue sorting (higher priority first, then by lead_id for stability)"""
        if self.priority != other.priority:
            return self.priority > other.priority
        return self.lead_id < other.lead_id


@dataclass
class BotInstance:
    """Represents a bot instance"""

    bot_id: str
    state: BotState = BotState.IDLE
    task: Optional[asyncio.Task] = None
    current_lead: Optional[Lead] = None
    campaign_id: Optional[str] = None
    channel_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    crash_count: int = 0


@dataclass
class Campaign:
    """Represents a dialing campaign"""

    campaign_id: str
    name: str
    state: CampaignState = CampaignState.IDLE
    leads: List[Lead] = field(default_factory=list)
    assigned_bots: Set[str] = field(default_factory=set)
    start_time: Optional[datetime] = None
    pause_time: Optional[datetime] = None
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    context: str = "sonus-bot"
    extension: str = "1000"
    caller_id: str = ""
    agent_id: Optional[int] = None  # ID of the AI agent to use for this campaign
    # Campaign-level limits
    max_concurrent_calls: int = 10  # Max simultaneous calls for this campaign
    max_calls_per_day_per_number: int = DEFAULT_MAX_CALLS_PER_DAY  # TCPA compliance
    max_calls_per_hour_per_number: int = DEFAULT_MAX_CALLS_PER_HOUR  # Anti-harassment


@dataclass
class DialerStats:
    """Real-time dialer statistics"""

    active_bots: int = 0
    idle_bots: int = 0
    active_calls: int = 0
    calls_per_hour: float = 0.0
    total_calls_today: int = 0
    successful_calls_today: int = 0
    failed_calls_today: int = 0
    conversion_rate: float = 0.0
    average_call_duration: float = 0.0
    bots_crashed: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    # Compliance metrics
    dnc_blocks: int = 0  # Count of DNC blocked calls
    timezone_violations: int = 0  # Count of timezone blocked calls
    frequency_violations: int = 0  # Count of frequency blocked calls
    compliance_errors: int = 0  # Count of compliance check errors


@dataclass
class StatsCache:
    """Cache for dialer statistics with TTL-based invalidation.

    Provides O(1) stats retrieval when data hasn't changed.
    Cache is invalidated when:
    - TTL expires (STATS_CACHE_TTL_SECONDS)
    - Key counters change (total_calls, successful_calls, failed_calls, bots_crashed)
    - Bot or campaign count changes
    """

    data: Dict[str, Any] = field(default_factory=dict)
    last_updated: float = 0.0
    # Snapshot of counters for change detection
    _snapshot_total_calls: int = 0
    _snapshot_successful_calls: int = 0
    _snapshot_failed_calls: int = 0
    _snapshot_bots_crashed: int = 0
    _snapshot_bot_count: int = 0
    _snapshot_campaign_count: int = 0

    def needs_refresh(
        self, stats: DialerStats, bot_count: int, campaign_count: int
    ) -> bool:
        """Check if cache needs refresh based on TTL and counter changes.

        Args:
            stats: Current DialerStats object
            bot_count: Current number of bots
            campaign_count: Current number of campaigns

        Returns:
            True if cache should be refreshed, False otherwise
        """
        # Check TTL
        if time.time() - self.last_updated > STATS_CACHE_TTL_SECONDS:
            return True

        # Check if key counters changed
        if (
            stats.total_calls_today != self._snapshot_total_calls
            or stats.successful_calls_today != self._snapshot_successful_calls
            or stats.failed_calls_today != self._snapshot_failed_calls
            or stats.bots_crashed != self._snapshot_bots_crashed
            or bot_count != self._snapshot_bot_count
            or campaign_count != self._snapshot_campaign_count
        ):
            return True

        return False

    def update_snapshot(
        self, stats: DialerStats, bot_count: int, campaign_count: int
    ) -> None:
        """Update snapshot values after cache refresh.

        Args:
            stats: Current DialerStats object
            bot_count: Current number of bots
            campaign_count: Current number of campaigns
        """
        self.last_updated = time.time()
        self._snapshot_total_calls = stats.total_calls_today
        self._snapshot_successful_calls = stats.successful_calls_today
        self._snapshot_failed_calls = stats.failed_calls_today
        self._snapshot_bots_crashed = stats.bots_crashed
        self._snapshot_bot_count = bot_count
        self._snapshot_campaign_count = campaign_count


class PredictiveDialer:
    """
    Predictive dialer with bot pool management
    Handles configurable concurrent bots with ratio-based dialing

    Max bots can be configured via MAX_BOTS environment variable (default: 100, range: 1-1000)
    """

    def __init__(self, max_bots: int = DEFAULT_MAX_BOTS, min_bots: int = 1):
        """
        Initialize dialer

        Args:
            max_bots: Maximum concurrent bots (1-1000, default from MAX_BOTS env var or 100)
            min_bots: Minimum concurrent bots
        """
        # Validate max_bots within allowed range
        if max_bots < MIN_ALLOWED_BOTS or max_bots > MAX_ALLOWED_BOTS:
            log.warning(
                f"max_bots={max_bots} outside valid range ({MIN_ALLOWED_BOTS}-{MAX_ALLOWED_BOTS}), "
                f"clamping to valid range"
            )
        self.max_bots = min(max(max_bots, MIN_ALLOWED_BOTS), MAX_ALLOWED_BOTS)
        self.min_bots = max(min_bots, 1)

        # Bot pool
        self.bots: Dict[str, BotInstance] = {}
        self.bot_counter = 0

        # Campaigns
        self.campaigns: Dict[str, Campaign] = {}

        # Lead queue - per-campaign heaps for O(log n) insert/remove
        # Each heap contains tuples: (-priority, counter, lead)
        # Negative priority for max-heap behavior (heapq is min-heap)
        self.lead_queues: Dict[str, List[Tuple[int, int, Lead]]] = defaultdict(list)
        self._lead_counter: int = 0  # For stable sort tiebreaker
        self.leads_in_progress: Set[str] = set()
        self._leads_in_progress_timestamps: Dict[
            str, float
        ] = {}  # Track when leads were added
        # Delayed leads queue - min-heap keyed by next_attempt_time for cooldown handling
        # Format: (next_attempt_time, counter, lead)
        self.delayed_leads: List[Tuple[float, int, Lead]] = []

        # Dialing configuration
        self.ratio: float = 2.0  # Lines per available agent (1.0-5.0)
        self.max_ratio: float = 5.0
        self.min_ratio: float = 1.0

        # Statistics - use deques with maxlen for automatic eviction
        self.stats = DialerStats()
        self.stats_cache = (
            StatsCache()
        )  # Cache for get_stats() with TTL-based invalidation
        self.call_timestamps: deque[float] = deque(maxlen=MAX_CALL_TIMESTAMPS)
        self.call_durations: deque[float] = deque(maxlen=MAX_CALL_DURATIONS)

        # Campaign concurrency tracking
        self.campaign_concurrency: Dict[str, int] = defaultdict(
            int
        )  # Active calls per campaign

        # Call frequency tracking for TCPA compliance (phone -> [(timestamp, campaign_id), ...])
        self.call_frequency: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=MAX_CALL_FREQUENCY_ENTRIES)
        )

        # Retry configuration
        self.max_retry_attempts: int = DEFAULT_MAX_RETRY_ATTEMPTS

        # Compliance checker for DNC/TCPA enforcement
        self.compliance = get_compliance_checker()

        # Telephony Manager (SignalWire or Asterisk AMI)
        self.telephony_manager = None
        self.use_signalwire = USE_SIGNALWIRE

        # Background tasks
        self.dialer_task: Optional[asyncio.Task] = None
        self.stats_task: Optional[asyncio.Task] = None
        self.monitor_task: Optional[asyncio.Task] = None
        self.cleanup_task: Optional[asyncio.Task] = None  # Dedicated cleanup task

        # Shutdown flag
        self.shutdown_event = asyncio.Event()

        # Lock for thread-safe operations (campaign/bot management)
        self.lock = asyncio.Lock()

        # Per-campaign locks for fine-grained concurrency control
        self._campaign_locks: Dict[str, asyncio.Lock] = {}

        # Lock for shared state (leads_in_progress, campaign_concurrency)
        # This is a lightweight lock for frequently-accessed shared state
        self._shared_state_lock = asyncio.Lock()

        # Redis client for optional state persistence
        self._redis_enabled = REDIS_ENABLED
        self._redis_client = None
        if self._redis_enabled:
            try:
                self._redis_client = get_redis_client()
                log.info("Redis persistence enabled")
            except Exception as e:
                log.warning(
                    f"Failed to initialize Redis client: {e} - continuing without Redis"
                )
                self._redis_enabled = False

        # Circuit breakers for resilient external service calls
        # Each circuit breaker tracks failures independently
        self._cb_originate = CircuitBreaker(
            name="telephony_originate",
            failure_threshold=5,
            recovery_timeout=30.0,
            success_threshold=2,
            backoff_base=1.0,
            backoff_max=30.0,
        )
        self._cb_hangup = CircuitBreaker(
            name="telephony_hangup",
            failure_threshold=5,
            recovery_timeout=30.0,
            success_threshold=2,
            backoff_base=1.0,
            backoff_max=30.0,
        )
        self._cb_database = CircuitBreaker(
            name="database_sync",
            failure_threshold=5,
            recovery_timeout=30.0,
            success_threshold=2,
            backoff_base=1.0,
            backoff_max=30.0,
        )

        # Circuit breaker trip counter for metrics
        self._circuit_breaker_trips = 0

        log.info(
            "dialer_initialized",
            max_bots=self.max_bots,
            ratio=self.ratio,
            redis_enabled=self._redis_enabled,
        )

    def _get_campaign_lock(self, campaign_id: str) -> asyncio.Lock:
        """Get or create a lock for a specific campaign.

        This enables fine-grained locking per campaign instead of a single global lock.
        """
        if campaign_id not in self._campaign_locks:
            self._campaign_locks[campaign_id] = asyncio.Lock()
        return self._campaign_locks[campaign_id]

    async def initialize(self):
        """Initialize dialer and dependencies"""
        try:
            # Get telephony manager - async for Asterisk AMI, sync for SignalWire
            if self.use_signalwire:
                self.telephony_manager = get_telephony_manager()
                log.info("Using SignalWire cloud telephony")
            else:
                # Asterisk AMI is async
                self.telephony_manager = await get_telephony_manager()
                if not self.telephony_manager.connected:
                    log.warning("AMI not connected, attempting connection...")
                    await self.telephony_manager.connect()

            # Recover leads from DB that were in 'dialing' status (crash recovery)
            await self._recover_leads_from_db()

            # Load state from Redis if enabled
            await self._load_state_from_redis()

            # Start background tasks
            self.dialer_task = asyncio.create_task(self._dialer_loop())
            self.stats_task = asyncio.create_task(self._stats_loop())
            self.monitor_task = asyncio.create_task(self._monitor_loop())
            self.db_sync_task = asyncio.create_task(self._db_sync_loop())

            log.info("Dialer initialized successfully")
        except Exception as e:
            log.error(f"Failed to initialize dialer: {e}")
            raise

    # ========== Lead Persistence for Crash Recovery ==========

    async def _recover_leads_from_db(self) -> int:
        """Recover leads that were in 'dialing' status from a previous crash.

        On startup, reset any leads marked as 'dialing' back to 'retry' status
        so they can be re-queued for another attempt.

        Returns:
            Number of leads recovered/reset
        """
        try:
            db = get_db()
            # Reset stale leads that were left in 'dialing' status
            # Use 60 second threshold - if lead has been 'dialing' for over a minute,
            # it's from a previous crash
            recovered = db.reset_stale_dialing_leads(
                stale_threshold_seconds=60, new_status="retry"
            )
            if recovered > 0:
                log.info(
                    f"CRASH RECOVERY: Reset {recovered} leads from 'dialing' to 'retry' status"
                )
            return recovered
        except Exception as e:
            log.error(f"Error recovering leads from DB: {e}")
            return 0

    async def _load_state_from_redis(self) -> None:
        """Load persisted state from Redis on startup.

        Loads:
        - call_frequency: Per-phone call attempt history for TCPA compliance
        - leads_in_progress: Set of leads currently being processed

        This provides crash recovery and state persistence across restarts.
        """
        if not self._redis_enabled or not self._redis_client:
            log.info("Redis disabled, skipping state load from Redis")
            return

        try:
            # Load call frequency data from Redis
            call_freq_data = self._redis_client.load_call_frequency_to_memory()
            if call_freq_data:
                # Merge with existing in-memory data (Redis takes precedence)
                for phone, history in call_freq_data.items():
                    self.call_frequency[phone] = history
                log.info(
                    f"Loaded call frequency data for {len(call_freq_data)} phone(s) from Redis"
                )

            # Load leads in progress from Redis
            leads_from_redis = self._redis_client.load_leads_in_progress_to_memory()
            if leads_from_redis:
                # These leads may have been orphaned from a crash - add to in-progress set
                # The _recover_leads_from_db method will have already reset their DB status
                for lead_id in leads_from_redis:
                    # Don't add to in-progress - they need to be re-dispatched
                    # Just log for visibility
                    pass
                log.info(
                    f"Found {len(leads_from_redis)} lead(s) in Redis that may need recovery"
                )

                # Clear orphaned leads from Redis since they're being reset
                # Each campaign's leads will be cleared
                for campaign_id in self.campaigns:
                    self._redis_client.clear_leads_in_progress(campaign_id)
                log.info("Cleared orphaned leads from Redis")

        except Exception as e:
            log.warning(
                f"Error loading state from Redis: {e} - continuing with empty state"
            )

    def _persist_lead_dialing(self, lead: Lead, bot_id: str) -> None:
        """Persist lead as 'dialing' in the database and Redis.

        Called when a lead is dispatched to a bot. This enables crash recovery
        by tracking which leads are currently being processed.

        Args:
            lead: Lead being dialed
            bot_id: ID of the bot handling this lead
        """
        try:
            # Only persist if lead_id is a database ID (numeric)
            if str(lead.lead_id).isdigit():
                db = get_db()
                campaign_id_int = (
                    int(lead.campaign_id) if str(lead.campaign_id).isdigit() else None
                )
                if campaign_id_int:
                    db.set_lead_dialing(
                        lead_id=int(lead.lead_id),
                        campaign_id=campaign_id_int,
                        bot_id=bot_id,
                    )
        except Exception as e:
            # Log but don't fail - persistence is best-effort
            log.warning(f"Failed to persist lead {lead.lead_id} as dialing: {e}")

        # Also persist to Redis for fast recovery
        if self._redis_enabled and self._redis_client:
            try:
                self._redis_client.add_lead_in_progress(lead.campaign_id, lead.lead_id)
            except Exception as e:
                log.warning(f"Failed to persist lead {lead.lead_id} to Redis: {e}")

    def _persist_lead_completed(self, lead: Lead, disposition: str) -> None:
        """Persist lead call completion in the database and remove from Redis.

        Called when a call completes (success or failure). Updates the lead
        status based on the disposition.

        Args:
            lead: Lead that was called
            disposition: Call outcome (answered, no_answer, busy, failed, etc.)
        """
        try:
            # Only persist if lead_id is a database ID (numeric)
            if str(lead.lead_id).isdigit():
                db = get_db()
                db.complete_lead_call(
                    lead_id=int(lead.lead_id),
                    disposition=disposition,
                    increment_attempts=True,
                )
        except Exception as e:
            # Log but don't fail - persistence is best-effort
            log.warning(
                f"Failed to persist lead {lead.lead_id} completion ({disposition}): {e}"
            )

        # Also remove from Redis
        if self._redis_enabled and self._redis_client:
            try:
                self._redis_client.remove_lead_in_progress(
                    lead.campaign_id, lead.lead_id
                )
            except Exception as e:
                log.warning(f"Failed to remove lead {lead.lead_id} from Redis: {e}")

    async def _db_sync_loop(self):
        """Background task to periodically sync in-memory state to database.

        This ensures the database accurately reflects which leads are being
        processed, enabling accurate crash recovery.

        Uses circuit breaker for resilience against database failures.
        """
        log.info("DB sync loop started")

        while not self.shutdown_event.is_set():
            try:
                await asyncio.sleep(DB_SYNC_INTERVAL_SECONDS)

                # Get lead IDs currently in progress (only numeric IDs)
                lead_ids_in_memory = [
                    int(lid) for lid in self.leads_in_progress if str(lid).isdigit()
                ]

                if lead_ids_in_memory:
                    # Use circuit breaker for resilient database sync
                    result = await self._db_sync_with_circuit_breaker(
                        lead_ids_in_memory
                    )
                    if result.get("circuit_open"):
                        log.warning("DB sync skipped - circuit breaker is OPEN")
                    elif result.get("error"):
                        log.warning(f"DB sync failed: {result['error']}")
                    elif result["synced"] > 0 or result["reset"] > 0:
                        log.debug(
                            f"DB sync: {result['synced']} synced, {result['reset']} reset"
                        )

            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Error in DB sync loop: {e}")
                await asyncio.sleep(DB_SYNC_INTERVAL_SECONDS)

        log.info("DB sync loop stopped")

    # ========== Campaign Management ==========

    async def create_campaign(
        self,
        campaign_id: str,
        name: str,
        context: str = "sonus-bot",
        extension: str = "1000",
        caller_id: str = "",
        agent_id: Optional[int] = None,
    ) -> Campaign:
        """
        Create a new campaign

        Args:
            campaign_id: Unique campaign identifier
            name: Campaign name
            context: Asterisk context for calls
            extension: Extension to dial
            caller_id: Caller ID to use
            agent_id: ID of the AI agent to use for this campaign

        Returns:
            Created campaign
        """
        async with self.lock:
            if campaign_id in self.campaigns:
                raise ValueError(f"Campaign {campaign_id} already exists")

            # Validate caller_id format (E.164 or 10-digit US)
            if caller_id:
                valid, reason = validate_caller_id(caller_id)
                if not valid:
                    raise ValueError(f"Invalid caller_id: {reason}")

            # Validate context format (alphanumeric with hyphens/underscores)
            valid, reason = validate_context(context)
            if not valid:
                raise ValueError(f"Invalid context: {reason}")

            # Validate extension format (alphanumeric)
            valid, reason = validate_extension(extension)
            if not valid:
                raise ValueError(f"Invalid extension: {reason}")

            campaign = Campaign(
                campaign_id=campaign_id,
                name=name,
                context=context,
                extension=extension,
                caller_id=caller_id,
                agent_id=agent_id,
            )
            self.campaigns[campaign_id] = campaign
            log.info(
                "campaign_created",
                campaign_id=campaign_id,
                name=name,
                agent_id=agent_id,
            )
            return campaign

    async def start_campaign(self, campaign_id: str) -> bool:
        """
        Start a campaign

        Args:
            campaign_id: Campaign identifier

        Returns:
            True if started successfully
        """
        async with self.lock:
            if campaign_id not in self.campaigns:
                log.error(f"Campaign not found: {campaign_id}")
                return False

            campaign = self.campaigns[campaign_id]

            if campaign.state == CampaignState.RUNNING:
                log.warning(f"Campaign already running: {campaign_id}")
                return True

            campaign.state = CampaignState.RUNNING
            campaign.start_time = datetime.now()
            campaign.pause_time = None

            log.info("campaign_started", campaign_id=campaign_id)
            return True

    async def pause_campaign(self, campaign_id: str) -> bool:
        """
        Pause a campaign

        Args:
            campaign_id: Campaign identifier

        Returns:
            True if paused successfully
        """
        async with self.lock:
            if campaign_id not in self.campaigns:
                log.error(f"Campaign not found: {campaign_id}")
                return False

            campaign = self.campaigns[campaign_id]

            if campaign.state != CampaignState.RUNNING:
                log.warning(f"Campaign not running: {campaign_id}")
                return False

            campaign.state = CampaignState.PAUSED
            campaign.pause_time = datetime.now()

            log.info("campaign_paused", campaign_id=campaign_id)
            return True

    async def stop_campaign(self, campaign_id: str) -> bool:
        """
        Stop a campaign completely

        Args:
            campaign_id: Campaign identifier

        Returns:
            True if stopped successfully
        """
        async with self.lock:
            if campaign_id not in self.campaigns:
                log.error(f"Campaign not found: {campaign_id}")
                return False

            campaign = self.campaigns[campaign_id]
            campaign.state = CampaignState.STOPPED

            # Remove bots from campaign
            for bot_id in list(campaign.assigned_bots):
                if bot_id in self.bots:
                    self.bots[bot_id].campaign_id = None
            campaign.assigned_bots.clear()

            log.info("campaign_stopped", campaign_id=campaign_id)
            return True

    async def add_leads(self, campaign_id: str, leads: List[Dict[str, Any]]) -> int:
        """
        Add leads to a campaign with phone number validation.

        Args:
            campaign_id: Campaign identifier
            leads: List of lead dictionaries with phone_number, priority, etc.

        Returns:
            Number of leads added (invalid leads are skipped with warning)
        """
        async with self.lock:
            if campaign_id not in self.campaigns:
                log.error(f"Campaign not found: {campaign_id}")
                return 0

            campaign = self.campaigns[campaign_id]
            added = 0
            skipped = 0

            for lead_data in leads:
                # Validate phone number before adding
                raw_phone = lead_data.get("phone_number", "")
                is_valid, normalized_phone, error_msg = validate_phone_number(raw_phone)

                if not is_valid:
                    log.warning(
                        "lead_skipped_invalid_phone",
                        phone=raw_phone[:20]
                        if raw_phone
                        else "empty",  # Truncate for logging
                        error=error_msg,
                        campaign_id=campaign_id,
                    )
                    skipped += 1
                    continue

                lead = Lead(
                    lead_id=str(
                        lead_data.get("lead_id", f"{campaign_id}-{len(campaign.leads)}")
                    ),
                    phone_number=normalized_phone,  # Use normalized phone
                    campaign_id=campaign_id,
                    priority=lead_data.get("priority", 0),
                    name=lead_data.get("name", ""),  # Lead name for prompt variables
                    metadata=lead_data.get("metadata", {}),
                )
                campaign.leads.append(lead)
                # O(log n) insert using heapq
                # Use (-priority, counter, lead) for max-heap behavior with stable ordering
                self._lead_counter += 1
                heapq.heappush(
                    self.lead_queues[campaign_id],
                    (-lead.priority, self._lead_counter, lead),
                )
                added += 1

            log.info(
                "leads_added", campaign_id=campaign_id, count=added, skipped=skipped
            )
            return added

    # ========== Bot Management ==========

    async def add_bot(self, bot_config: Optional[Dict[str, Any]] = None) -> str:
        """
        Add a bot to the pool

        Args:
            bot_config: Bot configuration dictionary

        Returns:
            Bot ID
        """
        async with self.lock:
            if len(self.bots) >= self.max_bots:
                raise ValueError(f"Maximum bot limit reached: {self.max_bots}")

            # Warn when approaching bot limit (at 90% capacity)
            current_count = len(self.bots)
            warning_threshold = int(self.max_bots * BOT_LIMIT_WARNING_THRESHOLD)
            if current_count >= warning_threshold:
                log.warning(
                    f"Approaching bot limit: {current_count + 1}/{self.max_bots} bots "
                    f"({((current_count + 1) / self.max_bots * 100):.0f}% capacity). "
                    f"Consider increasing MAX_BOTS environment variable."
                )

            self.bot_counter += 1
            bot_id = f"bot-{self.bot_counter}"

            bot = BotInstance(bot_id=bot_id)
            self.bots[bot_id] = bot

            # Start bot task
            bot.task = asyncio.create_task(self._bot_worker(bot_id))

            log.info("bot_added", bot_id=bot_id, total_bots=len(self.bots))
            return bot_id

    async def remove_bot(self, bot_id: str) -> bool:
        """
        Remove a bot from the pool

        Args:
            bot_id: Bot identifier

        Returns:
            True if removed successfully
        """
        async with self.lock:
            if bot_id not in self.bots:
                log.error(f"Bot not found: {bot_id}")
                return False

            bot = self.bots[bot_id]

            # Cancel bot task
            if bot.task and not bot.task.done():
                bot.task.cancel()
                try:
                    await bot.task
                except asyncio.CancelledError:
                    pass

            # Remove from campaign assignment
            if bot.campaign_id and bot.campaign_id in self.campaigns:
                self.campaigns[bot.campaign_id].assigned_bots.discard(bot_id)

            # Remove from pool
            del self.bots[bot_id]

            log.info("bot_removed", bot_id=bot_id, total_bots=len(self.bots))
            return True

    async def assign_bot_to_campaign(self, bot_id: str, campaign_id: str) -> bool:
        """
        Assign a bot to a campaign

        Args:
            bot_id: Bot identifier
            campaign_id: Campaign identifier

        Returns:
            True if assigned successfully
        """
        async with self.lock:
            if bot_id not in self.bots:
                log.error(f"Bot not found: {bot_id}")
                return False

            if campaign_id not in self.campaigns:
                log.error(f"Campaign not found: {campaign_id}")
                return False

            bot = self.bots[bot_id]
            campaign = self.campaigns[campaign_id]

            # Remove from previous campaign
            if bot.campaign_id and bot.campaign_id in self.campaigns:
                self.campaigns[bot.campaign_id].assigned_bots.discard(bot_id)

            # Assign to new campaign
            bot.campaign_id = campaign_id
            campaign.assigned_bots.add(bot_id)

            log.info("bot_assigned_to_campaign", bot_id=bot_id, campaign_id=campaign_id)
            return True

    # ========== Ratio Management ==========

    async def set_ratio(self, ratio: float) -> bool:
        """
        Set dialing ratio (lines per available agent)

        Args:
            ratio: Ratio value (1.0-5.0)

        Returns:
            True if set successfully
        """
        if ratio < self.min_ratio or ratio > self.max_ratio:
            log.error(
                f"Invalid ratio: {ratio} (must be {self.min_ratio}-{self.max_ratio})"
            )
            return False

        self.ratio = ratio
        log.info(f"Dialing ratio set to: {ratio}")
        return True

    def get_ratio(self) -> float:
        """Get current dialing ratio"""
        return self.ratio

    # ========== Circuit Breaker Methods ==========

    def get_circuit_breaker_metrics(self) -> Dict[str, Any]:
        """
        Get circuit breaker metrics for monitoring.

        Returns:
            Dictionary with metrics for all circuit breakers
        """
        return {
            "originate": self._cb_originate.get_metrics(),
            "hangup": self._cb_hangup.get_metrics(),
            "database": self._cb_database.get_metrics(),
            "total_trips": (
                self._cb_originate.trip_count
                + self._cb_hangup.trip_count
                + self._cb_database.trip_count
            ),
        }

    async def _originate_with_circuit_breaker(
        self,
        endpoint: str,
        caller_id: Optional[str],
        variables: Dict[str, Any],
        timeout_ms: int,
        context: Optional[str] = None,
        extension: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Originate a call with circuit breaker protection.

        Returns graceful failure response if circuit is open.

        Args:
            endpoint: Phone number to dial
            caller_id: Caller ID to use
            variables: Call variables
            timeout_ms: Timeout in milliseconds
            context: Asterisk context (for non-SignalWire)
            extension: Extension to dial (for non-SignalWire)

        Returns:
            Response dict with status or graceful failure
        """
        if not await self._cb_originate.can_execute():
            log.warning(
                "circuit_breaker_originate_blocked",
                endpoint=endpoint,
                state=self._cb_originate.state.value,
            )
            self._circuit_breaker_trips += 1
            return {
                "status": "circuit_open",
                "error": "Originate circuit breaker is OPEN",
            }

        try:
            if self.use_signalwire:
                response = await self.telephony_manager.originate(
                    endpoint=endpoint,
                    caller_id=caller_id,
                    variables=variables,
                    timeout_ms=timeout_ms,
                )
            else:
                response = await self.telephony_manager.originate(
                    endpoint=endpoint,
                    exten=extension,
                    context=context,
                    caller_id=caller_id or "Sonus AI",
                    variables=variables,
                    timeout_ms=timeout_ms,
                )
            await self._cb_originate.record_success()
            return response
        except Exception as e:
            await self._cb_originate.record_failure()
            log.error(f"Originate call failed with circuit breaker: {e}")
            return {"status": "error", "error": str(e)}

    async def _hangup_with_circuit_breaker(self, channel_id: str) -> bool:
        """
        Hangup a call with circuit breaker protection.

        Returns graceful failure if circuit is open.

        Args:
            channel_id: Channel/call SID to hangup

        Returns:
            True if successful, False otherwise
        """
        if not await self._cb_hangup.can_execute():
            log.warning(
                "circuit_breaker_hangup_blocked",
                channel_id=channel_id,
                state=self._cb_hangup.state.value,
            )
            self._circuit_breaker_trips += 1
            return False

        try:
            await self.telephony_manager.hangup(channel_id)
            await self._cb_hangup.record_success()
            return True
        except Exception as e:
            await self._cb_hangup.record_failure()
            log.error(f"Hangup failed with circuit breaker: {e}")
            return False

    async def _db_sync_with_circuit_breaker(
        self, lead_ids: List[int]
    ) -> Dict[str, int]:
        """
        Sync leads to database with circuit breaker protection.

        Returns graceful failure if circuit is open.

        Args:
            lead_ids: List of lead IDs to sync

        Returns:
            Result dict with synced/reset counts, or empty on failure
        """
        if not await self._cb_database.can_execute():
            log.warning(
                "circuit_breaker_db_sync_blocked",
                lead_count=len(lead_ids),
                state=self._cb_database.state.value,
            )
            self._circuit_breaker_trips += 1
            return {"synced": 0, "reset": 0, "circuit_open": True}

        try:
            db = get_db()
            result = db.sync_leads_in_progress(lead_ids)
            await self._cb_database.record_success()
            return result
        except Exception as e:
            await self._cb_database.record_failure()
            log.error(f"DB sync failed with circuit breaker: {e}")
            return {"synced": 0, "reset": 0, "error": str(e)}

    # ========== DNC/TCPA Compliance Helpers ==========

    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number for DNC lookups.

        Removes all non-numeric characters and handles US country code.

        Args:
            phone: Raw phone number string

        Returns:
            Normalized 10-digit phone number
        """
        # Remove all non-numeric characters
        cleaned = re.sub(r"\D", "", phone)

        # Handle US numbers with country code
        if len(cleaned) == 11 and cleaned.startswith("1"):
            return cleaned[1:]  # Remove country code

        return cleaned

    async def _check_dnc(
        self,
        phone_number: str,
        campaign_id: Optional[str] = None,
        lead_id: Optional[str] = None,
    ) -> bool:
        """Check if number is on Do Not Call list.

        Performs DNC lookup and logs the check for compliance audit trail.
        This is the primary pre-dial DNC check method.

        Args:
            phone_number: Phone number to check
            campaign_id: Optional campaign ID for audit logging
            lead_id: Optional lead ID for audit logging

        Returns:
            True if number is blocked (should NOT call), False if OK to call
        """
        # Normalize phone number for consistent lookups
        normalized = self._normalize_phone(phone_number)

        try:
            # Get database for DNC lookup
            db = get_db()

            # Check internal DNC list
            is_blocked, reason = db.is_on_dnc_list(normalized)

            # Log the DNC check for compliance audit trail
            db.log_dnc_check(
                phone=normalized,
                is_blocked=is_blocked,
                reason=reason,
                campaign_id=int(campaign_id)
                if campaign_id and str(campaign_id).isdigit()
                else None,
                lead_id=int(lead_id) if lead_id and str(lead_id).isdigit() else None,
            )

            if is_blocked:
                self.stats.dnc_blocks += 1
                log.info("dnc_blocked", phone_number=normalized, reason=reason)
                return True

            return False

        except Exception as e:
            # Fail-safe: log error but don't block calls on DB errors
            # The compliance.check_number will also check DNC and has fail-safe
            self.stats.compliance_errors += 1
            log.error(f"Error checking DNC for {normalized}: {e}")
            return False

    async def _mark_lead_dnc_blocked(self, lead: Lead) -> None:
        """Mark a lead as blocked due to DNC list.

        Updates the lead status to 'dnc_blocked' in the database.

        Args:
            lead: Lead to mark as DNC blocked
        """
        try:
            db = get_db()

            # Find lead ID by phone if we have a string lead_id
            lead_db_id = None
            if str(lead.lead_id).isdigit():
                lead_db_id = int(lead.lead_id)
            else:
                # Look up by phone number
                lead_db_id = db.get_lead_id_by_phone(
                    self._normalize_phone(lead.phone_number)
                )

            if lead_db_id:
                db.update_lead_status(
                    lead_db_id, "dnc_blocked", "Number is on DNC list"
                )
                log.info(f"Marked lead {lead.lead_id} as dnc_blocked")
            else:
                log.warning(
                    f"Could not find lead in database to mark as dnc_blocked: {lead.lead_id}"
                )

        except Exception as e:
            log.error(f"Error marking lead {lead.lead_id} as dnc_blocked: {e}")

    # ========== TCPA Compliance Helpers ==========

    def _validate_caller_id(self, caller_id: str) -> Tuple[bool, str]:
        """Validate caller ID format (E.164 or empty for default)."""
        if not caller_id:
            return True, "OK"

        # E.164: +[country][number] where number is 1-14 digits
        e164_pattern = r"^\+[1-9]\d{1,14}$"
        if re.match(e164_pattern, caller_id):
            return True, "OK"

        # US 10-digit
        us_pattern = r"^\d{10}$"
        if re.match(us_pattern, caller_id):
            return True, "OK"

        return False, f"Invalid caller_id format: {caller_id}"

    def _check_call_frequency(
        self, phone: str, campaign: "Campaign"
    ) -> Tuple[bool, str]:
        """
        Check if we can call this number based on frequency limits.
        TCPA limits: Generally 3 calls per day, 1 per hour to avoid harassment.

        Args:
            phone: Normalized phone number
            campaign: Campaign with configured limits

        Returns:
            (allowed, reason) tuple
        """
        now = time.time()
        history = self.call_frequency.get(phone, deque())

        # Count calls in last hour
        hour_ago = now - 3600
        calls_last_hour = sum(1 for ts, _ in history if ts > hour_ago)
        max_hourly = campaign.max_calls_per_hour_per_number
        if calls_last_hour >= max_hourly:
            self.stats.frequency_violations += 1
            return False, f"Exceeded hourly limit ({calls_last_hour}/{max_hourly})"

        # Count calls today (midnight to now in local time)
        # Use UTC midnight as cutoff for simplicity
        today_start = (
            datetime.now()
            .replace(hour=0, minute=0, second=0, microsecond=0)
            .timestamp()
        )
        calls_today = sum(1 for ts, _ in history if ts > today_start)
        max_daily = campaign.max_calls_per_day_per_number
        if calls_today >= max_daily:
            self.stats.frequency_violations += 1
            return False, f"Exceeded daily limit ({calls_today}/{max_daily})"

        return True, "OK"

    def _record_call_attempt(self, phone: str, campaign_id: str):
        """Record a call attempt for frequency tracking.

        Persists to both in-memory dict and Redis for durability.
        Redis entries have 24-hour TTL for automatic cleanup.
        """
        self.call_frequency[phone].append((time.time(), campaign_id))

        # Also persist to Redis for durability
        if self._redis_enabled and self._redis_client:
            try:
                self._redis_client.add_call_attempt(phone, campaign_id)
            except Exception as e:
                log.warning(f"Failed to persist call attempt to Redis for {phone}: {e}")

    def _check_timezone_calling_hours(self, phone: str) -> Tuple[bool, str]:
        """
        Check if current time is within TCPA calling hours (8am-9pm local time)
        for the phone number's timezone.

        Uses area code to determine timezone (US numbers only).
        Non-US numbers default to allowing the call.

        Args:
            phone: Phone number to check

        Returns:
            (allowed, reason) tuple
        """
        # Use compliance checker's timezone logic
        try:
            tz_name = self.compliance.get_timezone_for_number(phone)
            tz = pytz.timezone(tz_name)
            local_time = datetime.now(tz).time()

            if local_time < CALLING_HOURS_START:
                self.stats.timezone_violations += 1
                return (
                    False,
                    f"Before calling hours (local time: {local_time.strftime('%I:%M %p')}, starts at 8:00 AM)",
                )
            if local_time > CALLING_HOURS_END:
                self.stats.timezone_violations += 1
                return (
                    False,
                    f"After calling hours (local time: {local_time.strftime('%I:%M %p')}, ends at 9:00 PM)",
                )

            return True, "OK"
        except Exception as e:
            self.stats.compliance_errors += 1
            log.warning(f"Timezone check failed for {phone}: {e}, allowing call")
            return True, "OK"

    def _get_retry_cooldown(self, attempts: int) -> float:
        """
        Calculate exponential backoff delay for retries.

        Backoff schedule:
        - Attempt 1: 60 seconds (1 minute)
        - Attempt 2: 180 seconds (3 minutes)
        - Attempt 3: 540 seconds (9 minutes)
        - Capped at 3600 seconds (1 hour)

        Args:
            attempts: Number of previous attempts

        Returns:
            Cooldown in seconds before next attempt
        """
        return min(RETRY_BASE_SECONDS * (3**attempts), RETRY_MAX_SECONDS)

    def _requeue_lead_with_backoff(self, lead: "Lead", reason: str):
        """
        Re-queue a lead for later retry with updated attempt count.

        Uses a separate delayed_leads queue to track leads in cooldown.
        Leads are not popped from the delayed queue until their cooldown expires.

        Args:
            lead: Lead to re-queue
            reason: Reason for re-queue (for logging)
        """
        lead.attempts += 1
        lead.last_attempt = datetime.now()

        if lead.attempts < self.max_retry_attempts:
            # Calculate when this lead can be dialed again
            cooldown = self._get_retry_cooldown(lead.attempts)
            lead.next_attempt_time = time.time() + cooldown

            # Add to delayed_leads queue (min-heap by next_attempt_time)
            self._lead_counter += 1
            heapq.heappush(
                self.delayed_leads,
                (lead.next_attempt_time, self._lead_counter, lead),
            )
            log.info(
                f"Re-queued lead {lead.lead_id} to delayed queue for retry #{lead.attempts} "
                f"(reason: {reason}, cooldown: {cooldown}s, next_attempt: {datetime.fromtimestamp(lead.next_attempt_time).isoformat()})"
            )
        else:
            log.warning(
                f"Lead {lead.lead_id} exceeded max retry attempts ({self.max_retry_attempts}), "
                f"final reason: {reason}"
            )

    def _cleanup_bot_after_block(self, bot: "BotInstance"):
        """Clean up bot state after a blocked call attempt."""
        if bot.current_lead:
            lead_id = bot.current_lead.lead_id
            campaign_id = bot.current_lead.campaign_id
            self.leads_in_progress.discard(lead_id)
            self._leads_in_progress_timestamps.pop(lead_id, None)  # Clean up timestamp
            # Decrement campaign concurrency if we incremented it
            if campaign_id in self.campaign_concurrency:
                self.campaign_concurrency[campaign_id] = max(
                    0, self.campaign_concurrency[campaign_id] - 1
                )
            # Also remove from Redis
            if self._redis_enabled and self._redis_client:
                try:
                    self._redis_client.remove_lead_in_progress(campaign_id, lead_id)
                except Exception as e:
                    log.warning(f"Failed to remove lead {lead_id} from Redis: {e}")
            bot.current_lead = None
        bot.state = BotState.IDLE

    async def _cleanup_call_frequency(self):
        """Remove stale entries from call_frequency dict (called from stats loop)."""
        now = time.time()
        cutoff = now - 86400  # 24 hours

        stale_phones = []
        for phone, history in self.call_frequency.items():
            # Remove entries older than 24 hours
            while history and history[0][0] < cutoff:
                history.popleft()
            # Mark empty histories for removal
            if not history:
                stale_phones.append(phone)

        for phone in stale_phones:
            del self.call_frequency[phone]

        if stale_phones:
            log.debug(f"Cleaned up {len(stale_phones)} stale call frequency entries")

    def _calculate_lines_needed(self) -> int:
        """
        Calculate how many lines should be dialing based on ratio

        Returns:
            Number of lines to dial
        """
        # Count available agents (idle or near-idle bots)
        available_agents = sum(
            1
            for bot in self.bots.values()
            if bot.state in [BotState.IDLE, BotState.WRAPUP]
        )

        # Calculate lines needed
        lines_needed = int(available_agents * self.ratio)

        # Don't exceed bot pool size
        lines_needed = min(lines_needed, len(self.bots))

        return lines_needed

    # ========== Statistics ==========

    async def get_stats(self) -> Dict[str, Any]:
        """
        Get real-time dialer statistics with caching.

        Uses StatsCache for O(1) retrieval when data hasn't changed.
        Cache is invalidated when:
        - TTL expires (5 seconds)
        - Key counters change (total_calls, successful_calls, failed_calls, bot_count, bots_crashed)

        Returns:
            Statistics dictionary with last_updated timestamp
        """
        # Quick check without lock - if cache is fresh, return it
        bot_count = len(self.bots)
        campaign_count = len(self.campaigns)

        if not self.stats_cache.needs_refresh(self.stats, bot_count, campaign_count):
            # Return cached data with updated last_updated timestamp
            cached = self.stats_cache.data.copy()
            cached["last_updated"] = self.stats_cache.last_updated
            return cached

        # Cache needs refresh - calculate stats (O(n) operation)
        async with self.lock:
            # Double-check after acquiring lock
            bot_count = len(self.bots)
            campaign_count = len(self.campaigns)

            if not self.stats_cache.needs_refresh(
                self.stats, bot_count, campaign_count
            ):
                cached = self.stats_cache.data.copy()
                cached["last_updated"] = self.stats_cache.last_updated
                return cached

            # Count bot states - O(n) over bots
            idle_bots = sum(
                1 for bot in self.bots.values() if bot.state == BotState.IDLE
            )
            active_bots = bot_count - idle_bots
            active_calls = sum(
                1
                for bot in self.bots.values()
                if bot.state in [BotState.TALKING, BotState.RINGING]
            )

            # Calculate calls per hour (based on last hour)
            current_time = time.time()
            hour_ago = current_time - 3600
            calls_per_hour = sum(1 for ts in self.call_timestamps if ts > hour_ago)

            # Calculate conversion rate
            total_calls = self.stats.total_calls_today
            successful_calls = self.stats.successful_calls_today
            conversion_rate = (
                (successful_calls / total_calls * 100) if total_calls > 0 else 0.0
            )

            # Calculate average call duration
            avg_duration = (
                sum(self.call_durations) / len(self.call_durations)
                if self.call_durations
                else 0.0
            )

            # Count running campaigns - O(n) over campaigns
            campaigns_running = sum(
                1 for c in self.campaigns.values() if c.state == CampaignState.RUNNING
            )

            # Count leads in queue - O(n) over lead queues
            leads_in_queue = sum(len(h) for h in self.lead_queues.values())

            # Update internal stats object
            self.stats.active_bots = active_bots
            self.stats.idle_bots = idle_bots
            self.stats.active_calls = active_calls
            self.stats.calls_per_hour = calls_per_hour
            self.stats.conversion_rate = conversion_rate
            self.stats.average_call_duration = avg_duration
            self.stats.timestamp = datetime.now()

            # Build stats dictionary
            stats_data = {
                "active_bots": active_bots,
                "idle_bots": idle_bots,
                "total_bots": bot_count,
                "active_calls": active_calls,
                "calls_per_hour": calls_per_hour,
                "total_calls_today": total_calls,
                "successful_calls_today": successful_calls,
                "failed_calls_today": self.stats.failed_calls_today,
                "conversion_rate": conversion_rate,
                "average_call_duration": avg_duration,
                "bots_crashed": self.stats.bots_crashed,
                "ratio": self.ratio,
                "campaigns_running": campaigns_running,
                "leads_in_queue": leads_in_queue,
                "leads_in_cooldown": len(self.delayed_leads),
                "leads_in_progress": len(self.leads_in_progress),
                "timestamp": self.stats.timestamp.isoformat(),
                # Circuit breaker metrics
                "circuit_breaker_trips": self._circuit_breaker_trips,
                "circuit_breakers": self.get_circuit_breaker_metrics(),
            }

            # Update cache
            self.stats_cache.data = stats_data.copy()
            self.stats_cache.update_snapshot(self.stats, bot_count, campaign_count)

            # Add last_updated to returned data
            stats_data["last_updated"] = self.stats_cache.last_updated
            return stats_data

    # ========== Core Dialing Logic ==========

    async def _dialer_loop(self):
        """Main dialer loop - assigns leads to bots based on ratio.

        Uses jitter to prevent thundering herd when multiple dialers are running.
        """
        log.info("Dialer loop started")

        # Random initial jitter 0-200ms to desync from other processes
        initial_jitter = random.uniform(0, 0.2)
        await asyncio.sleep(initial_jitter)

        while not self.shutdown_event.is_set():
            try:
                # Add jitter to each cycle: 400-600ms instead of fixed 500ms
                # This prevents synchronized polling that causes thundering herd
                jitter = random.uniform(-0.1, 0.1)
                await asyncio.sleep(0.5 + jitter)

                # Promote ready leads from delayed_leads queue to main queues
                self._promote_ready_leads()

                # Calculate how many lines should be dialing
                lines_needed = self._calculate_lines_needed()

                # Count currently dialing
                currently_dialing = sum(
                    1
                    for bot in self.bots.values()
                    if bot.state
                    in [BotState.DIALING, BotState.RINGING, BotState.TALKING]
                )

                # Determine if we need more lines
                lines_to_add = lines_needed - currently_dialing

                if lines_to_add > 0:
                    # We need to dial more lines
                    await self._dispatch_leads(lines_to_add)

            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Error in dialer loop: {e}")
                await asyncio.sleep(1)

        log.info("Dialer loop stopped")

    async def _dispatch_leads(self, count: int):
        """
        Dispatch leads to idle bots with campaign concurrency enforcement.

        Uses fine-grained locking for shared state modifications.

        Args:
            count: Number of leads to dispatch
        """
        async with self.lock:
            dispatched = 0

            # Find idle bots assigned to running campaigns
            idle_bots = [
                bot
                for bot in self.bots.values()
                if bot.state == BotState.IDLE and bot.campaign_id
            ]

            for bot in idle_bots:
                if dispatched >= count:
                    break

                # Double-check state inside the loop to prevent race conditions
                # State may have changed since we built the idle_bots list
                if bot.state != BotState.IDLE:
                    continue

                campaign_id = bot.campaign_id
                if not campaign_id:
                    continue

                campaign = self.campaigns.get(campaign_id)
                if not campaign or campaign.state != CampaignState.RUNNING:
                    continue

                # CHECK CAMPAIGN CONCURRENCY LIMIT (read under shared lock)
                async with self._shared_state_lock:
                    current_concurrent = self.campaign_concurrency.get(campaign_id, 0)
                    max_concurrent = campaign.max_concurrent_calls
                    if current_concurrent >= max_concurrent:
                        log.debug(
                            f"Campaign {campaign_id} at concurrency limit "
                            f"({current_concurrent}/{max_concurrent}), skipping bot {bot.bot_id}"
                        )
                        continue

                    # Get next lead from queue for this bot's campaign
                    lead = self._get_next_lead(campaign_id)

                    if lead:
                        # Atomic state transition and shared state update
                        bot.current_lead = lead
                        bot.state = BotState.DIALING
                        self.leads_in_progress.add(lead.lead_id)
                        # Track timestamp for stale lead detection
                        self._leads_in_progress_timestamps[lead.lead_id] = time.time()
                        # Persist to DB for crash recovery
                        self._persist_lead_dialing(lead, bot.bot_id)
                        self.campaign_concurrency[campaign_id] += (
                            1  # INCREMENT CONCURRENCY
                        )
                        dispatched += 1
                        log.debug(
                            f"Dispatched lead {lead.lead_id} to bot {bot.bot_id} "
                            f"(campaign concurrency: {current_concurrent + 1}/{max_concurrent})"
                        )

    def _promote_ready_leads(self) -> int:
        """
        Move leads from delayed_leads queue to main lead_queues when their cooldown expires.

        This is called every dialer loop cycle to ensure leads in cooldown are
        re-queued at the appropriate time without repeatedly scanning the main queue.

        Returns:
            Number of leads promoted
        """
        now = time.time()
        promoted = 0

        # Pop leads from delayed_leads that are ready (next_attempt_time <= now)
        while self.delayed_leads:
            # Peek at the next lead without removing it
            next_attempt_time, counter, lead = self.delayed_leads[0]

            if next_attempt_time > now:
                # Lead is not ready yet, stop processing
                break

            # Pop the lead - its cooldown has expired
            heapq.heappop(self.delayed_leads)

            # Skip if already in progress (shouldn't happen but be safe)
            if lead.lead_id in self.leads_in_progress:
                log.debug(
                    f"Skipping promotion of lead {lead.lead_id} - already in progress"
                )
                continue

            # Check if lead exceeded max retry attempts (shouldn't be in delayed queue but be safe)
            if lead.attempts >= self.max_retry_attempts:
                log.debug(
                    f"Lead {lead.lead_id} exceeded max attempts ({lead.attempts}), not promoting"
                )
                continue

            # Move to main lead queue for the campaign
            self._lead_counter += 1
            heapq.heappush(
                self.lead_queues[lead.campaign_id],
                (-lead.priority, self._lead_counter, lead),
            )
            promoted += 1
            log.debug(
                f"Promoted lead {lead.lead_id} from delayed queue to main queue "
                f"(attempt #{lead.attempts})"
            )

        if promoted > 0:
            log.info(f"Promoted {promoted} lead(s) from delayed queue to main queues")

        return promoted

    def _get_next_lead(self, campaign_id: str) -> Optional[Lead]:
        """
        Get next lead for a campaign from priority queue.

        Cooldown handling is now done by _promote_ready_leads, so this method
        only needs to check for leads in progress and max retry attempts.

        Args:
            campaign_id: Campaign identifier

        Returns:
            Next lead or None (O(log n) operation using heapq)
        """
        heap = self.lead_queues.get(campaign_id)
        if not heap:
            return None

        result = None

        # Pop leads until we find an eligible one
        while heap:
            neg_priority, counter, lead = heapq.heappop(heap)

            # Skip if already in progress
            if lead.lead_id in self.leads_in_progress:
                continue

            # Check if lead exceeded max retry attempts
            if lead.attempts >= self.max_retry_attempts:
                log.debug(
                    f"Lead {lead.lead_id} exceeded max attempts ({lead.attempts}), skipping permanently"
                )
                continue

            # Found an eligible lead
            result = lead
            break

        return result

    async def _bot_worker(self, bot_id: str):
        """
        Bot worker task - handles individual bot lifecycle

        Args:
            bot_id: Bot identifier
        """
        log.info(f"Bot worker started: {bot_id}")

        while not self.shutdown_event.is_set():
            try:
                bot = self.bots.get(bot_id)
                if not bot:
                    break

                # Update last activity
                bot.last_activity = datetime.now()

                # Handle bot state
                if bot.state == BotState.IDLE:
                    # Wait for lead assignment
                    await asyncio.sleep(1)

                elif bot.state == BotState.DIALING:
                    # Initiate call
                    await self._initiate_call(bot)

                elif bot.state == BotState.RINGING:
                    # Wait for answer or timeout
                    await asyncio.sleep(1)
                    # TODO: Check call status

                elif bot.state == BotState.TALKING:
                    # Bot is on call
                    await asyncio.sleep(1)
                    # TODO: Monitor call, handle conversation

                elif bot.state == BotState.WRAPUP:
                    # Wrap-up after call
                    await self._wrapup_call(bot)

                elif bot.state == BotState.ERROR:
                    # Handle error state
                    await self._handle_bot_error(bot)

            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Error in bot worker {bot_id}: {e}")
                if bot_id in self.bots:
                    self.bots[bot_id].state = BotState.ERROR
                await asyncio.sleep(5)

        log.info(f"Bot worker stopped: {bot_id}")

    async def _initiate_call(self, bot: BotInstance):
        """
        Initiate outbound call for bot with full TCPA compliance checks.

        Compliance checks performed (in order):
        1. Campaign validity check
        2. **PRE-DIAL DNC CHECK** - Check internal DNC list first
        3. Call frequency limits (daily/hourly per number)
        4. Timezone calling hours (8am-9pm local)
        5. Full compliance check (DNC + TCPA time via compliance checker)

        Args:
            bot: Bot instance
        """
        try:
            lead = bot.current_lead
            if not lead:
                bot.state = BotState.IDLE
                return

            if lead.campaign_id not in self.campaigns:
                log.warning(
                    f"Campaign {lead.campaign_id} deleted - blocking call to {lead.phone_number}"
                )
                self._cleanup_bot_after_block(bot)
                return

            campaign = self.campaigns[lead.campaign_id]

            # CHECK 1: PRE-DIAL DNC CHECK - Check internal DNC list first
            # This is the primary DNC check with audit logging
            if await self._check_dnc(lead.phone_number, lead.campaign_id, lead.lead_id):
                log.warning(
                    f"DNC BLOCK: {lead.phone_number} - Number is on DNC list "
                    f"(campaign={campaign.campaign_id}, lead={lead.lead_id})"
                )
                # Mark lead as dnc_blocked in database
                await self._mark_lead_dnc_blocked(lead)

                # Record the blocked call attempt for compliance audit trail
                self.stats.failed_calls_today += 1
                campaign.failed_calls += 1
                bot.failed_calls += 1

                # DNC blocks are permanent - don't re-queue
                self._cleanup_bot_after_block(bot)
                return

            # CHECK 2: Call frequency limits (TCPA - max calls per day/hour)
            freq_allowed, freq_reason = self._check_call_frequency(
                lead.phone_number, campaign
            )
            if not freq_allowed:
                log.warning(
                    f"FREQUENCY BLOCK: {lead.phone_number} - {freq_reason} "
                    f"(campaign={campaign.campaign_id}, lead={lead.lead_id})"
                )
                self._requeue_lead_with_backoff(lead, f"frequency_limit: {freq_reason}")
                self._cleanup_bot_after_block(bot)
                return

            # CHECK 3: Timezone calling hours (8am-9pm local time)
            tz_allowed, tz_reason = self._check_timezone_calling_hours(
                lead.phone_number
            )
            if not tz_allowed:
                log.warning(
                    f"TIMEZONE BLOCK: {lead.phone_number} - {tz_reason} "
                    f"(campaign={campaign.campaign_id}, lead={lead.lead_id})"
                )
                # Re-queue with backoff - will be retried when in calling hours
                self._requeue_lead_with_backoff(lead, f"timezone: {tz_reason}")
                self._cleanup_bot_after_block(bot)
                return

            # CHECK 4: Full compliance check (DNC + TCPA time via compliance checker)
            # This is a secondary check that also verifies calling hours
            # Violations can result in $500-$1500 fines per call under TCPA
            try:
                allowed, reason = self.compliance.check_number(lead.phone_number)
                if not allowed:
                    log.warning(
                        f"COMPLIANCE BLOCK: {lead.phone_number} - {reason} "
                        f"(campaign={campaign.campaign_id}, lead={lead.lead_id})"
                    )
                    # Check if this is a DNC block and mark lead accordingly
                    if "DNC" in reason.upper():
                        await self._mark_lead_dnc_blocked(lead)

                    # Record the blocked call attempt for compliance audit trail
                    self.stats.failed_calls_today += 1
                    campaign.failed_calls += 1
                    bot.failed_calls += 1

                    # DNC blocks are permanent - don't re-queue
                    self._cleanup_bot_after_block(bot)
                    return
            except Exception as compliance_error:
                # Fail-safe: if compliance check errors, DO NOT dial
                # This prevents accidental violations if database is unavailable
                log.error(
                    f"COMPLIANCE ERROR for {lead.phone_number}: {compliance_error} - "
                    f"Blocking call as fail-safe"
                )
                self._cleanup_bot_after_block(bot)
                bot.state = BotState.ERROR  # Override to ERROR for monitoring
                return

            # Originate call via Telephony Manager (SignalWire or Asterisk)
            # Uses circuit breaker for resilience against telephony failures
            can_dial = self.telephony_manager is not None
            if not self.use_signalwire:
                can_dial = can_dial and self.telephony_manager.connected

            if can_dial:
                # Extract first_name from lead.name (first word) for personalized voicemails
                lead_name = lead.name if hasattr(lead, "name") and lead.name else ""
                first_name = lead_name.split()[0] if lead_name else ""

                # Get business_name from lead metadata if available
                business_name = ""
                if hasattr(lead, "metadata") and lead.metadata:
                    business_name = lead.metadata.get("business_name", "")

                # Check if recording is enabled
                from utils.storage import get_db

                _db = get_db()
                recording_enabled = _db.get_setting("recording_enabled", False)

                variables = {
                    "BOT_ID": bot.bot_id,
                    "LEAD_ID": lead.lead_id,
                    "CAMPAIGN_ID": campaign.campaign_id,
                    "agent_id": str(campaign.agent_id)
                    if hasattr(campaign, "agent_id") and campaign.agent_id
                    else "",
                    "lead_name": lead_name,
                    "first_name": first_name,
                    "business_name": business_name,
                    "record": recording_enabled,
                }

                # Use circuit breaker for resilient originate
                response = await self._originate_with_circuit_breaker(
                    endpoint=lead.phone_number,
                    caller_id=campaign.caller_id or None,
                    variables=variables,
                    timeout_ms=30000,
                    context=campaign.context,
                    extension=campaign.extension,
                )

                # Check for circuit breaker open
                if response.get("status") == "circuit_open":
                    log.warning(
                        f"Originate blocked by circuit breaker for {lead.phone_number}"
                    )
                    # Re-queue lead for retry when circuit recovers
                    self._requeue_lead_with_backoff(lead, "circuit_breaker_open")
                    self._cleanup_bot_after_block(bot)
                    return

                if self.use_signalwire:
                    call_success = response.get("status") in [
                        "queued",
                        "initiated",
                        "ringing",
                    ]
                    if call_success:
                        bot.channel_id = response.get(
                            "call_sid"
                        )  # Store call_sid for hangup
                else:
                    call_success = response.get("Response") == "Success"

                if call_success:
                    bot.state = BotState.RINGING
                    lead.attempts += 1
                    lead.last_attempt = datetime.now()

                    # Track call for statistics
                    self.call_timestamps.append(time.time())
                    self.stats.total_calls_today += 1
                    bot.total_calls += 1
                    campaign.total_calls += 1

                    # Record call attempt for TCPA frequency tracking
                    self._record_call_attempt(lead.phone_number, campaign.campaign_id)

                    # Register callback for webhook status updates
                    call_sid = bot.channel_id
                    if call_sid:
                        register_call_status_callback(
                            call_sid,
                            {
                                "bot_id": bot.bot_id,
                                "campaign_id": campaign.campaign_id,
                                "lead_id": lead.lead_id,
                            },
                        )

                    log.info(
                        "call_initiated",
                        bot_id=bot.bot_id,
                        phone_number=lead.phone_number,
                        campaign_id=campaign.campaign_id,
                        lead_id=lead.lead_id,
                        call_sid=call_sid,
                    )
                else:
                    log.warning(f"Call failed to initiate: {response}")
                    bot.state = BotState.WRAPUP
                    bot.failed_calls += 1
                    self.stats.failed_calls_today += 1
                    campaign.failed_calls += 1
            else:
                log.error("SIP Manager not available")
                bot.state = BotState.ERROR

        except Exception as e:
            log.error(f"Error initiating call: {e}")
            bot.state = BotState.ERROR

    async def _wrapup_call(self, bot: BotInstance, call_disposition: str = "unknown"):
        """
        Wrap up after call completion with disposition-aware delays.

        Thread-safe cleanup with proper locking for shared state.

        Args:
            bot: Bot instance
            call_disposition: Call outcome (answered, no_answer, busy, voicemail, failed)
        """
        try:
            # Clean up and decrement campaign concurrency with lock
            async with self._shared_state_lock:
                if bot.current_lead:
                    campaign_id = bot.current_lead.campaign_id
                    self.leads_in_progress.discard(bot.current_lead.lead_id)
                    # Also remove from timestamps tracking
                    self._leads_in_progress_timestamps.pop(
                        bot.current_lead.lead_id, None
                    )

                    # Persist completion to DB for crash recovery
                    self._persist_lead_completed(bot.current_lead, call_disposition)

                    # DECREMENT CAMPAIGN CONCURRENCY
                    if campaign_id in self.campaign_concurrency:
                        self.campaign_concurrency[campaign_id] = max(
                            0, self.campaign_concurrency[campaign_id] - 1
                        )

                    # Handle retry for failed calls
                    if call_disposition in ("no_answer", "busy", "failed"):
                        self._requeue_lead_with_backoff(
                            bot.current_lead, call_disposition
                        )

                    bot.current_lead = None

            bot.channel_id = None

            # Disposition-aware delay for optimal throughput:
            # - no_answer/busy: 0.5s (quick retry to next lead)
            # - answered: 2.0s (agent needs mental break after conversation)
            # - voicemail: 1.0s (moderate pause)
            # - failed/error: 3.0s (backoff for system issues)
            delays = {
                "no_answer": 0.5,
                "busy": 0.5,
                "answered": 2.0,
                "voicemail": 1.0,
                "failed": 3.0,
                "unknown": 1.0,
            }
            delay = delays.get(call_disposition, 1.0)
            await asyncio.sleep(delay)

            # Return to idle
            bot.state = BotState.IDLE

        except Exception as e:
            log.error(f"Error in wrapup: {e}")
            bot.state = BotState.ERROR

    async def _handle_bot_error(self, bot: BotInstance):
        """
        Handle bot error state and attempt recovery.

        Thread-safe cleanup with proper locking for shared state.

        Args:
            bot: Bot instance
        """
        try:
            bot.crash_count += 1
            self.stats.bots_crashed += 1

            log.warning(f"Bot {bot.bot_id} crashed (count: {bot.crash_count})")

            # Clean up current lead with lock
            async with self._shared_state_lock:
                if bot.current_lead:
                    lead_id = bot.current_lead.lead_id
                    campaign_id = bot.current_lead.campaign_id
                    self.leads_in_progress.discard(lead_id)
                    # Also remove from timestamps tracking
                    self._leads_in_progress_timestamps.pop(lead_id, None)

                    # Remove from Redis
                    if self._redis_enabled and self._redis_client:
                        try:
                            self._redis_client.remove_lead_in_progress(
                                campaign_id, lead_id
                            )
                        except Exception as e:
                            log.warning(
                                f"Failed to remove lead {lead_id} from Redis: {e}"
                            )

                    # Re-queue lead using O(log n) heappush
                    lead = bot.current_lead
                    self._lead_counter += 1
                    heapq.heappush(
                        self.lead_queues[lead.campaign_id],
                        (-lead.priority, self._lead_counter, lead),
                    )
                    bot.current_lead = None

            # Hangup any active channel using circuit breaker
            if bot.channel_id and self.telephony_manager:
                await self._hangup_with_circuit_breaker(bot.channel_id)
                bot.channel_id = None

            # Wait before restart
            await asyncio.sleep(5)

            # Auto-restart (max 3 crashes before giving up)
            if bot.crash_count < 3:
                bot.state = BotState.IDLE
                log.info(f"Bot {bot.bot_id} restarted")
            else:
                log.error(f"Bot {bot.bot_id} exceeded crash limit, removing")
                await self.remove_bot(bot.bot_id)

                # Send notification (TODO: implement notification system)
                # await self._send_crash_notification(bot)

        except Exception as e:
            log.error(f"Error handling bot error: {e}")

    # ========== Monitoring ==========

    async def _stats_loop(self):
        """Background task to update statistics and clean up stale data."""
        log.info("Stats loop started")
        cleanup_counter = 0

        while not self.shutdown_event.is_set():
            try:
                cleanup_counter += 1

                # Every 60 cycles (10 minutes), clean up call frequency tracking
                # This prevents unbounded memory growth from phone number tracking
                if cleanup_counter >= 60:
                    cleanup_counter = 0
                    await self._cleanup_call_frequency()

                # Note: call_timestamps and call_durations are now deques with maxlen,
                # so they automatically evict old entries when full. No manual cleanup needed.
                # The deque maxlen handles memory bounds automatically.

                await asyncio.sleep(10)  # Update every 10 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Error in stats loop: {e}")
                await asyncio.sleep(10)

        log.info("Stats loop stopped")

    async def _monitor_loop(self):
        """Background task to monitor bot health and sync with actual call status from SignalWire.

        This loop is CRITICAL for preventing bots from getting stuck in RINGING/TALKING states
        when SignalWire calls complete but webhooks fail to fire.
        """
        log.info("Monitor loop started")

        while not self.shutdown_event.is_set():
            try:
                current_time = datetime.now()

                # Get actual active calls from SignalWire API
                active_call_sids = set()
                try:
                    from core.signalwire_manager import get_signalwire_manager

                    sw_manager = get_signalwire_manager()
                    active_call_sids = set(await sw_manager.list_active_calls())
                    log.debug(f"SignalWire active calls: {len(active_call_sids)}")
                except Exception as e:
                    log.warning(f"Could not get active calls from SignalWire: {e}")
                    # Continue with empty set - will use time-based fallback
                    active_call_sids = set()

                # Check for stuck bots and sync state with SignalWire
                # Use lock for atomic bot state transitions
                async with self._shared_state_lock:
                    for bot in self.bots.values():
                        time_since_activity = (
                            current_time - bot.last_activity
                        ).total_seconds()

                        # If bot is in a call state, check if its call is still active in SignalWire
                        if bot.state in [
                            BotState.TALKING,
                            BotState.RINGING,
                            BotState.DIALING,
                        ]:
                            bot_call_sid = (
                                bot.channel_id
                            )  # This is the SignalWire call_sid

                            # Check if bot's specific call is still in SignalWire's active calls
                            call_still_active = (
                                bot_call_sid and bot_call_sid in active_call_sids
                            )

                            # If we got active calls from SignalWire and bot's call is NOT in the list,
                            # the call has ended - reset the bot immediately
                            if (
                                active_call_sids
                                and bot_call_sid
                                and not call_still_active
                            ):
                                log.info(
                                    f"Bot {bot.bot_id} call {bot_call_sid} not in SignalWire active calls, "
                                    f"resetting to WRAPUP (state was {bot.state.value})"
                                )
                                # Use proper wrapup to decrement counters (atomic state transition)
                                bot.state = BotState.WRAPUP
                                bot.last_activity = datetime.now()

                            # Fallback: If no call_sid or SignalWire API failed, use time-based detection
                            # Reset after 30 seconds of no activity (calls should update last_activity frequently)
                            elif time_since_activity > 30 and not call_still_active:
                                log.warning(
                                    f"Bot {bot.bot_id} stuck in {bot.state.value} for {time_since_activity:.0f}s "
                                    f"with no SignalWire activity, resetting to WRAPUP"
                                )
                                bot.state = BotState.WRAPUP
                                bot.last_activity = datetime.now()

                        # If bot hasn't had activity in 5 minutes in any state, force reset
                        elif time_since_activity > 300:
                            log.warning(
                                f"Bot {bot.bot_id} inactive for {time_since_activity:.0f}s, resetting"
                            )
                            bot.state = BotState.ERROR

                # Log summary stats
                talking = sum(
                    1 for b in self.bots.values() if b.state == BotState.TALKING
                )
                ringing = sum(
                    1 for b in self.bots.values() if b.state == BotState.RINGING
                )
                dialing = sum(
                    1 for b in self.bots.values() if b.state == BotState.DIALING
                )
                idle = sum(1 for b in self.bots.values() if b.state == BotState.IDLE)

                if talking + ringing + dialing > 0 or len(active_call_sids) > 0:
                    log.info(
                        f"Monitor: bots={len(self.bots)} (idle={idle}, dialing={dialing}, "
                        f"ringing={ringing}, talking={talking}), SignalWire active={len(active_call_sids)}, "
                        f"leads_in_progress={len(self.leads_in_progress)}"
                    )

                await asyncio.sleep(10)  # Check every 10 seconds for faster recovery

            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Error in monitor loop: {e}")
                await asyncio.sleep(10)

        log.info("Monitor loop stopped")

    # ========== Shutdown ==========

    # Graceful shutdown configuration
    GRACEFUL_SHUTDOWN_TIMEOUT = 30  # Maximum seconds to wait for TALKING calls
    SHUTDOWN_POLL_INTERVAL = 1  # Seconds between state checks

    async def shutdown(self):
        """
        Graceful shutdown of dialer.

        Shutdown sequence:
        1. Stop accepting new leads (set shutdown flag)
        2. Stop all campaigns (prevents new calls)
        3. Wait for TALKING calls to complete (with 30s timeout)
        4. Force hangup remaining calls
        5. Cancel all background tasks
        6. Clean up bot pool
        """
        log.info("=" * 50)
        log.info("Dialer graceful shutdown initiated")
        log.info("=" * 50)

        # Step 1: Set shutdown flag to stop accepting new leads
        self.shutdown_event.set()
        log.info("Step 1/6: Stopped accepting new leads")

        # Step 2: Stop all campaigns (this prevents new calls from being initiated)
        log.info("Step 2/6: Stopping all campaigns...")
        for campaign_id in list(self.campaigns.keys()):
            await self.stop_campaign(campaign_id)
        log.info(f"Stopped {len(self.campaigns)} campaign(s)")

        # Step 3: Wait for TALKING calls to complete (with timeout)
        log.info("Step 3/6: Waiting for active calls to complete...")
        start_time = time.time()

        while True:
            talking_bots = [
                bot for bot in self.bots.values() if bot.state == BotState.TALKING
            ]

            if not talking_bots:
                log.info("All active calls completed naturally")
                break

            elapsed = time.time() - start_time
            if elapsed >= self.GRACEFUL_SHUTDOWN_TIMEOUT:
                log.warning(
                    f"Graceful shutdown timeout ({self.GRACEFUL_SHUTDOWN_TIMEOUT}s) reached "
                    f"with {len(talking_bots)} call(s) still active"
                )
                break

            remaining = self.GRACEFUL_SHUTDOWN_TIMEOUT - elapsed
            log.info(
                f"Shutdown progress: {len(talking_bots)} TALKING call(s), "
                f"{remaining:.1f}s remaining before force hangup"
            )

            await asyncio.sleep(self.SHUTDOWN_POLL_INTERVAL)

        # Step 4: Force hangup any remaining active calls (using circuit breaker)
        log.info("Step 4/6: Force hanging up remaining calls...")
        hangup_count = 0
        async with self._shared_state_lock:
            for bot in list(self.bots.values()):
                if bot.state in [BotState.TALKING, BotState.RINGING, BotState.DIALING]:
                    if bot.channel_id and self.telephony_manager:
                        log.info(
                            f"Force hanging up call for bot {bot.bot_id} (channel: {bot.channel_id})"
                        )
                        if await self._hangup_with_circuit_breaker(bot.channel_id):
                            hangup_count += 1
                    bot.state = BotState.IDLE
                    bot.channel_id = None
                    if bot.current_lead:
                        self.leads_in_progress.discard(bot.current_lead.lead_id)
                        self._leads_in_progress_timestamps.pop(
                            bot.current_lead.lead_id, None
                        )
                        bot.current_lead = None

        if hangup_count > 0:
            log.info(f"Force hung up {hangup_count} call(s)")

        # Step 5: Cancel background tasks
        log.info("Step 5/6: Cancelling background tasks...")
        tasks = [
            self.dialer_task,
            self.stats_task,
            self.monitor_task,
            getattr(self, "db_sync_task", None),
        ]
        tasks_to_cancel = [t for t in tasks if t and not t.done()]

        for task in tasks_to_cancel:
            task.cancel()

        if tasks_to_cancel:
            # Wait for tasks with a short timeout
            try:
                await asyncio.wait_for(
                    asyncio.gather(*tasks_to_cancel, return_exceptions=True),
                    timeout=5.0,
                )
            except asyncio.TimeoutError:
                log.warning("Background task cancellation timed out")

        log.info(f"Cancelled {len(tasks_to_cancel)} background task(s)")

        # Step 6: Remove all bots from pool
        log.info("Step 6/6: Cleaning up bot pool...")
        bot_count = len(self.bots)
        for bot_id in list(self.bots.keys()):
            await self.remove_bot(bot_id)

        # Close Redis client if enabled
        if self._redis_enabled and self._redis_client:
            try:
                self._redis_client.close()
                log.info("Redis client closed")
            except Exception as e:
                log.warning(f"Error closing Redis client: {e}")

        log.info("=" * 50)
        log.info(f"Dialer shutdown complete - cleaned up {bot_count} bot(s)")
        log.info("=" * 50)


# Singleton instance
_dialer: Optional[PredictiveDialer] = None

# Callback registry for external call status updates (from webhooks)
_call_status_callbacks: Dict[str, Any] = {}


def register_call_status_callback(call_sid: str, callback_data: Dict[str, Any]) -> None:
    """
    Register a callback for external call status updates.

    Called by the webhook handler when a call is originated so we can
    track the call_sid -> bot_id mapping.

    Args:
        call_sid: SignalWire call SID
        callback_data: Dict with bot_id, campaign_id, lead_id
    """
    _call_status_callbacks[call_sid] = callback_data
    log.debug(f"Registered callback for call {call_sid}: {callback_data}")


async def handle_call_status_update(
    call_sid: str, status: str, duration: int = 0
) -> None:
    """
    Handle external call status update from webhook.

    Called by /voice/status webhook to update dialer state in real-time.
    Thread-safe with proper locking for shared state updates.

    Args:
        call_sid: SignalWire call SID
        status: Call status (ringing, in-progress, completed, busy, failed, no-answer)
        duration: Call duration in seconds
    """
    global _dialer

    if _dialer is None:
        log.warning(f"Call status update for {call_sid} but dialer not initialized")
        return

    callback_data = _call_status_callbacks.get(call_sid)
    if not callback_data:
        log.debug(f"No callback registered for call {call_sid}")
        return

    bot_id = callback_data.get("bot_id")
    if not bot_id or bot_id not in _dialer.bots:
        log.debug(f"Bot {bot_id} not found for call {call_sid}")
        return

    bot = _dialer.bots[bot_id]

    # Map SignalWire status to bot state with atomic state transitions
    if status == "ringing":
        async with _dialer._shared_state_lock:
            if bot.state == BotState.DIALING:
                bot.state = BotState.RINGING
                bot.last_activity = datetime.now()
                log.info(f"Bot {bot_id} state updated to RINGING (call {call_sid})")

    elif status == "in-progress":
        async with _dialer._shared_state_lock:
            if bot.state in [BotState.DIALING, BotState.RINGING]:
                bot.state = BotState.TALKING
                bot.last_activity = datetime.now()
                log.info(f"Bot {bot_id} state updated to TALKING (call {call_sid})")

    elif status in ("completed", "busy", "failed", "no-answer"):
        log.info(
            f"Bot {bot_id} call ended: {status} (call {call_sid}, duration {duration}s)"
        )

        # Record call duration for stats
        if duration > 0:
            _dialer.call_durations.append(duration)

        # Update success/failure stats
        if status == "completed" and duration > 10:
            bot.successful_calls += 1
            _dialer.stats.successful_calls_today += 1
            if bot.current_lead and bot.current_lead.campaign_id in _dialer.campaigns:
                _dialer.campaigns[bot.current_lead.campaign_id].successful_calls += 1
        elif status in ("busy", "failed", "no-answer"):
            bot.failed_calls += 1
            _dialer.stats.failed_calls_today += 1
            if bot.current_lead and bot.current_lead.campaign_id in _dialer.campaigns:
                _dialer.campaigns[bot.current_lead.campaign_id].failed_calls += 1

        # Immediately decrement campaign concurrency to prevent counter leak
        # This is critical - don't wait for bot worker loop
        # Use lock to prevent race conditions
        async with _dialer._shared_state_lock:
            if bot.current_lead:
                campaign_id = bot.current_lead.campaign_id
                if campaign_id in _dialer.campaign_concurrency:
                    _dialer.campaign_concurrency[campaign_id] = max(
                        0, _dialer.campaign_concurrency[campaign_id] - 1
                    )
                    log.debug(
                        f"Decremented campaign {campaign_id} concurrency to {_dialer.campaign_concurrency[campaign_id]}"
                    )

                # Remove from leads_in_progress
                _dialer.leads_in_progress.discard(bot.current_lead.lead_id)
                # Also remove from timestamps tracking
                _dialer._leads_in_progress_timestamps.pop(
                    bot.current_lead.lead_id, None
                )

        # Trigger wrapup (will be picked up by bot worker loop for final cleanup)
        bot.state = BotState.WRAPUP
        bot.last_activity = datetime.now()

        # Clean up callback registration
        _call_status_callbacks.pop(call_sid, None)


def get_dialer() -> PredictiveDialer:
    """Get or create dialer singleton"""
    global _dialer
    if _dialer is None:
        _dialer = PredictiveDialer()
    return _dialer


async def init_dialer(
    max_bots: int = DEFAULT_MAX_BOTS, min_bots: int = 1
) -> PredictiveDialer:
    """
    Initialize dialer singleton

    Args:
        max_bots: Maximum concurrent bots (1-1000, default from MAX_BOTS env var or 100)
        min_bots: Minimum concurrent bots

    Returns:
        Initialized dialer instance
    """
    global _dialer
    _dialer = PredictiveDialer(max_bots=max_bots, min_bots=min_bots)
    await _dialer.initialize()
    return _dialer
