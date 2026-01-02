"""
Sonus AI - Predictive Dialer
Bot pool management with ratio-based predictive dialing
Handles 1-20 concurrent bots, campaigns, lead queues, and compliance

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

# Memory management constants
MAX_CALL_TIMESTAMPS = 7200  # Keep 2 hours of timestamps (assuming ~1 call/second max)
MAX_CALL_DURATIONS = 1000  # Keep last 1000 call durations
MAX_CALL_FREQUENCY_ENTRIES = 100  # Max entries per phone in frequency tracker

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

log = get_logger(__name__)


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
    context: str = "audiosocket-dial"
    extension: str = "9092"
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


class PredictiveDialer:
    """
    Predictive dialer with bot pool management
    Handles 1-20 concurrent bots with ratio-based dialing
    """

    def __init__(self, max_bots: int = 20, min_bots: int = 1):
        """
        Initialize dialer

        Args:
            max_bots: Maximum concurrent bots (1-20)
            min_bots: Minimum concurrent bots
        """
        self.max_bots = min(max(max_bots, 1), 20)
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

        # Dialing configuration
        self.ratio: float = 2.0  # Lines per available agent (1.0-5.0)
        self.max_ratio: float = 5.0
        self.min_ratio: float = 1.0

