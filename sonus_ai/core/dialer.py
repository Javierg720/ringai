"""
Sonus AI - Predictive Dialer
Bot pool management with ratio-based predictive dialing
Handles 1-20 concurrent bots, campaigns, lead queues, and compliance
"""

import asyncio
import heapq
import logging
from typing import Dict, List, Optional, Set, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from collections import defaultdict, deque
import time

# Memory management constants
MAX_CALL_TIMESTAMPS = 7200  # Keep 2 hours of timestamps (assuming ~1 call/second max)
MAX_CALL_DURATIONS = 1000  # Keep last 1000 call durations

# Telephony manager - SignalWire Cloud only (Asterisk removed)
from core.signalwire_manager import get_signalwire_manager as get_telephony_manager

USE_SIGNALWIRE = True  # Always use SignalWire - Asterisk has been removed

# Placeholder imports - these modules will be implemented separately
# from core.bot import Bot

# Compliance checker for DNC/TCPA enforcement
from core.compliance import get_compliance_checker

log = logging.getLogger(__name__)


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
    context: str = "sonus-bot"
    extension: str = "1000"
    caller_id: str = ""
    agent_id: Optional[int] = None  # ID of the AI agent to use for this campaign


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

        # Statistics - use deques with maxlen for automatic eviction
        self.stats = DialerStats()
        self.call_timestamps: deque[float] = deque(maxlen=MAX_CALL_TIMESTAMPS)
        self.call_durations: deque[float] = deque(maxlen=MAX_CALL_DURATIONS)

        # Compliance checker for DNC/TCPA enforcement
        self.compliance = get_compliance_checker()

        # Telephony Manager (SignalWire or Asterisk AMI)
        self.telephony_manager = None
        self.use_signalwire = USE_SIGNALWIRE

        # Background tasks
        self.dialer_task: Optional[asyncio.Task] = None
        self.stats_task: Optional[asyncio.Task] = None
        self.monitor_task: Optional[asyncio.Task] = None

        # Shutdown flag
        self.shutdown_event = asyncio.Event()

        # Lock for thread-safe operations
        self.lock = asyncio.Lock()

        log.info(f"Dialer initialized: max_bots={self.max_bots}, ratio={self.ratio}")

    async def initialize(self):
        """Initialize dialer and dependencies"""
        try:
            self.telephony_manager = get_telephony_manager()

            # For Asterisk AMI, we need to connect; SignalWire uses REST (stateless)
            if not self.use_signalwire:
                if not self.telephony_manager.connected:
                    log.warning("SIP Manager not connected, attempting connection...")
                    await self.telephony_manager.connect()
            else:
                log.info("Using SignalWire cloud telephony")

            # Start background tasks
            self.dialer_task = asyncio.create_task(self._dialer_loop())
            self.stats_task = asyncio.create_task(self._stats_loop())
            self.monitor_task = asyncio.create_task(self._monitor_loop())

            log.info("Dialer initialized successfully")
        except Exception as e:
            log.error(f"Failed to initialize dialer: {e}")
            raise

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

            campaign = Campaign(
                campaign_id=campaign_id,
                name=name,
                context=context,
                extension=extension,
                caller_id=caller_id,
                agent_id=agent_id,
            )
            self.campaigns[campaign_id] = campaign
            log.info(f"Campaign created: {campaign_id} - {name} (agent_id={agent_id})")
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

            log.info(f"Campaign started: {campaign_id}")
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

            log.info(f"Campaign paused: {campaign_id}")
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

            log.info(f"Campaign stopped: {campaign_id}")
            return True

    async def add_leads(self, campaign_id: str, leads: List[Dict[str, Any]]) -> int:
        """
        Add leads to a campaign

        Args:
            campaign_id: Campaign identifier
            leads: List of lead dictionaries with phone_number, priority, etc.

        Returns:
            Number of leads added
        """
        async with self.lock:
            if campaign_id not in self.campaigns:
                log.error(f"Campaign not found: {campaign_id}")
                return 0

            campaign = self.campaigns[campaign_id]
            added = 0

            for lead_data in leads:
                lead = Lead(
                    lead_id=lead_data.get(
                        "lead_id", f"{campaign_id}-{len(campaign.leads)}"
                    ),
                    phone_number=lead_data["phone_number"],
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

            log.info(f"Added {added} leads to campaign {campaign_id}")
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

            self.bot_counter += 1
            bot_id = f"bot-{self.bot_counter}"

            bot = BotInstance(bot_id=bot_id)
            self.bots[bot_id] = bot

            # Start bot task
            bot.task = asyncio.create_task(self._bot_worker(bot_id))

            log.info(f"Bot added: {bot_id} (total: {len(self.bots)})")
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

            log.info(f"Bot removed: {bot_id} (total: {len(self.bots)})")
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

            log.info(f"Bot {bot_id} assigned to campaign {campaign_id}")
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
        Get real-time dialer statistics

        Returns:
            Statistics dictionary
        """
        async with self.lock:
            # Count bot states
            idle_bots = sum(
                1 for bot in self.bots.values() if bot.state == BotState.IDLE
            )
            active_bots = len(self.bots) - idle_bots
            active_calls = sum(
                1
                for bot in self.bots.values()
                if bot.state in [BotState.TALKING, BotState.RINGING]
            )

            # Calculate calls per hour (based on last hour)
            current_time = time.time()
            recent_calls = [
                ts
                for ts in self.call_timestamps
                if current_time - ts < 3600  # Last hour
            ]
            calls_per_hour = len(recent_calls)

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

            # Update stats
            self.stats.active_bots = active_bots
            self.stats.idle_bots = idle_bots
            self.stats.active_calls = active_calls
            self.stats.calls_per_hour = calls_per_hour
            self.stats.conversion_rate = conversion_rate
            self.stats.average_call_duration = avg_duration
            self.stats.timestamp = datetime.now()

            # Return as dictionary
            return {
                "active_bots": active_bots,
                "idle_bots": idle_bots,
                "total_bots": len(self.bots),
                "active_calls": active_calls,
                "calls_per_hour": calls_per_hour,
                "total_calls_today": total_calls,
                "successful_calls_today": successful_calls,
                "failed_calls_today": self.stats.failed_calls_today,
                "conversion_rate": conversion_rate,
                "average_call_duration": avg_duration,
                "bots_crashed": self.stats.bots_crashed,
                "ratio": self.ratio,
                "campaigns_running": sum(
                    1
                    for c in self.campaigns.values()
                    if c.state == CampaignState.RUNNING
                ),
                "leads_in_queue": sum(len(h) for h in self.lead_queues.values()),
                "leads_in_progress": len(self.leads_in_progress),
                "timestamp": self.stats.timestamp.isoformat(),
            }

    # ========== Core Dialing Logic ==========

    async def _dialer_loop(self):
        """Main dialer loop - assigns leads to bots based on ratio"""
        log.info("Dialer loop started")

        while not self.shutdown_event.is_set():
            try:
                await asyncio.sleep(0.5)  # Check every 500ms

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
        Dispatch leads to idle bots

        Args:
            count: Number of leads to dispatch
        """
        async with self.lock:
            dispatched = 0

            # Find idle bots
            idle_bots = [
                bot
                for bot in self.bots.values()
                if bot.state == BotState.IDLE and bot.campaign_id
            ]

            for bot in idle_bots:
                if dispatched >= count:
                    break

                # Get next lead from queue for this bot's campaign
                lead = self._get_next_lead(bot.campaign_id)

                if lead:
                    bot.current_lead = lead
                    bot.state = BotState.DIALING
                    self.leads_in_progress.add(lead.lead_id)
                    dispatched += 1
                    log.debug(f"Dispatched lead {lead.lead_id} to bot {bot.bot_id}")

    def _get_next_lead(self, campaign_id: str) -> Optional[Lead]:
        """
        Get next lead for a campaign from priority queue

        Args:
            campaign_id: Campaign identifier

        Returns:
            Next lead or None (O(log n) operation using heapq)
        """
        heap = self.lead_queues.get(campaign_id)
        if not heap:
            return None

        # Pop leads until we find one not in progress, or heap is empty
        while heap:
            neg_priority, counter, lead = heapq.heappop(heap)
            if lead.lead_id not in self.leads_in_progress:
                return lead
            # Lead is in progress (shouldn't happen normally), skip it

        return None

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
        Initiate outbound call for bot

        Args:
            bot: Bot instance
        """
        try:
            lead = bot.current_lead
            if not lead or lead.campaign_id not in self.campaigns:
                bot.state = BotState.IDLE
                return

            campaign = self.campaigns[lead.campaign_id]

            # CRITICAL: Check compliance before dialing (DNC list, TCPA hours, opt-outs)
            # Violations can result in $500-$1500 fines per call under TCPA
            try:
                allowed, reason = self.compliance.check_number(lead.phone_number)
                if not allowed:
                    log.warning(
                        f"COMPLIANCE BLOCK: {lead.phone_number} - {reason} "
                        f"(campaign={campaign.campaign_id}, lead={lead.lead_id})"
                    )
                    # Record the blocked call attempt for compliance audit trail
                    self.stats.failed_calls_today += 1
                    campaign.failed_calls += 1
                    bot.failed_calls += 1

                    # Clean up and move to next lead
                    if lead.lead_id in self.leads_in_progress:
                        self.leads_in_progress.discard(lead.lead_id)
                    bot.current_lead = None
                    bot.state = BotState.IDLE
                    return
            except Exception as compliance_error:
                # Fail-safe: if compliance check errors, DO NOT dial
                # This prevents accidental violations if database is unavailable
                log.error(
                    f"COMPLIANCE ERROR for {lead.phone_number}: {compliance_error} - "
                    f"Blocking call as fail-safe"
                )
                if lead.lead_id in self.leads_in_progress:
                    self.leads_in_progress.discard(lead.lead_id)
                bot.current_lead = None
                bot.state = BotState.ERROR
                return

            # Originate call via Telephony Manager (SignalWire or Asterisk)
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
                }

                if self.use_signalwire:
                    # SignalWire cloud originate
                    response = await self.telephony_manager.originate(
                        endpoint=lead.phone_number,
                        caller_id=campaign.caller_id or None,
                        variables=variables,
                        timeout_ms=30000,
                    )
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
                    # Asterisk AMI originate
                    response = await self.telephony_manager.originate(
                        endpoint=lead.phone_number,
                        exten=campaign.extension,
                        context=campaign.context,
                        caller_id=campaign.caller_id or "Sonus AI",
                        variables=variables,
                        timeout_ms=30000,
                    )
                    call_success = response.get("Response") == "Success"

                if call_success:
                    bot.state = BotState.RINGING
                    lead.attempts += 1
                    lead.last_attempt = datetime.now()

                    # Track call
                    self.call_timestamps.append(time.time())
                    self.stats.total_calls_today += 1
                    bot.total_calls += 1
                    campaign.total_calls += 1

                    log.info(f"Call initiated: {bot.bot_id} -> {lead.phone_number}")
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

    async def _wrapup_call(self, bot: BotInstance):
        """
        Wrap up after call completion

        Args:
            bot: Bot instance
        """
        try:
            # Clean up
            if bot.current_lead:
                self.leads_in_progress.discard(bot.current_lead.lead_id)
                bot.current_lead = None

            bot.channel_id = None

            # Brief pause before next call
            await asyncio.sleep(2)

            # Return to idle
            bot.state = BotState.IDLE

        except Exception as e:
            log.error(f"Error in wrapup: {e}")
            bot.state = BotState.ERROR

    async def _handle_bot_error(self, bot: BotInstance):
        """
        Handle bot error state and attempt recovery

        Args:
            bot: Bot instance
        """
        try:
            bot.crash_count += 1
            self.stats.bots_crashed += 1

            log.warning(f"Bot {bot.bot_id} crashed (count: {bot.crash_count})")

            # Clean up current lead
            if bot.current_lead:
                self.leads_in_progress.discard(bot.current_lead.lead_id)
                # Re-queue lead using O(log n) heappush
                lead = bot.current_lead
                self._lead_counter += 1
                heapq.heappush(
                    self.lead_queues[lead.campaign_id],
                    (-lead.priority, self._lead_counter, lead),
                )
                bot.current_lead = None

            # Hangup any active channel
            if bot.channel_id and self.telephony_manager:
                try:
                    await self.telephony_manager.hangup(bot.channel_id)
                except Exception:
                    pass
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
        """Background task to update statistics"""
        log.info("Stats loop started")

        while not self.shutdown_event.is_set():
            try:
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
        """Background task to monitor bot health"""
        log.info("Monitor loop started")

        while not self.shutdown_event.is_set():
            try:
                current_time = datetime.now()

                # Check for stuck bots
                for bot in self.bots.values():
                    time_since_activity = (
                        current_time - bot.last_activity
                    ).total_seconds()

                    # If bot hasn't had activity in 5 minutes, reset it
                    if time_since_activity > 300:
                        log.warning(f"Bot {bot.bot_id} appears stuck, resetting")
                        bot.state = BotState.ERROR

                await asyncio.sleep(30)  # Check every 30 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Error in monitor loop: {e}")
                await asyncio.sleep(30)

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

        # Step 4: Force hangup any remaining active calls
        log.info("Step 4/6: Force hanging up remaining calls...")
        hangup_count = 0
        for bot in list(self.bots.values()):
            if bot.state in [BotState.TALKING, BotState.RINGING, BotState.DIALING]:
                if bot.channel_id and self.telephony_manager:
                    try:
                        log.info(
                            f"Force hanging up call for bot {bot.bot_id} (channel: {bot.channel_id})"
                        )
                        await self.telephony_manager.hangup(bot.channel_id)
                        hangup_count += 1
                    except Exception as e:
                        log.error(f"Error hanging up channel {bot.channel_id}: {e}")
                bot.state = BotState.IDLE
                bot.channel_id = None
                if bot.current_lead:
                    self.leads_in_progress.discard(bot.current_lead.lead_id)
                    bot.current_lead = None

        if hangup_count > 0:
            log.info(f"Force hung up {hangup_count} call(s)")

        # Step 5: Cancel background tasks
        log.info("Step 5/6: Cancelling background tasks...")
        tasks = [self.dialer_task, self.stats_task, self.monitor_task]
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

        log.info("=" * 50)
        log.info(f"Dialer shutdown complete - cleaned up {bot_count} bot(s)")
        log.info("=" * 50)


# Singleton instance
_dialer: Optional[PredictiveDialer] = None


def get_dialer() -> PredictiveDialer:
    """Get or create dialer singleton"""
    global _dialer
    if _dialer is None:
        _dialer = PredictiveDialer()
    return _dialer


async def init_dialer(max_bots: int = 20, min_bots: int = 1) -> PredictiveDialer:
    """
    Initialize dialer singleton

    Args:
        max_bots: Maximum concurrent bots (1-20)
        min_bots: Minimum concurrent bots

    Returns:
        Initialized dialer instance
    """
    global _dialer
    _dialer = PredictiveDialer(max_bots=max_bots, min_bots=min_bots)
    await _dialer.initialize()
    return _dialer
