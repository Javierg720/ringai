"""
RingAI - Predictive Dialer
Bot pool management with ratio-based predictive dialing
Handles 1-20 concurrent bots, campaigns, lead queues, and compliance
"""

import asyncio
import logging
from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from collections import defaultdict
import time

# Telephony manager - SignalWire Cloud only (Asterisk removed)
from core.signalwire_manager import get_signalwire_manager as get_telephony_manager
USE_SIGNALWIRE = True  # Always use SignalWire - Asterisk has been removed

# Placeholder imports - these modules will be implemented separately
# from core.bot import Bot
# from core.compliance import ComplianceChecker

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
        """For priority queue sorting (higher priority first)"""
        return self.priority > other.priority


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
    context: str = "ringai-bot"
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

        # Lead queue (priority queue simulation with sorted list)
        self.lead_queue: List[Lead] = []
        self.leads_in_progress: Set[str] = set()

        # Dialing configuration
        self.ratio: float = 2.0  # Lines per available agent (1.0-5.0)
        self.max_ratio: float = 5.0
        self.min_ratio: float = 1.0

        # Statistics
        self.stats = DialerStats()
        self.call_timestamps: List[float] = []  # For calls/hour calculation
        self.call_durations: List[float] = []  # For average duration

        # Compliance checker (placeholder)
        # self.compliance = ComplianceChecker()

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

    async def create_campaign(self, campaign_id: str, name: str,
                             context: str = "ringai-bot",
                             extension: str = "1000",
                             caller_id: str = "",
                             agent_id: Optional[int] = None) -> Campaign:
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
                agent_id=agent_id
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
                    lead_id=lead_data.get('lead_id', f"{campaign_id}-{len(campaign.leads)}"),
                    phone_number=lead_data['phone_number'],
                    campaign_id=campaign_id,
                    priority=lead_data.get('priority', 0),
                    name=lead_data.get('name', ''),  # Lead name for prompt variables
                    metadata=lead_data.get('metadata', {})
                )
                campaign.leads.append(lead)
                self.lead_queue.append(lead)
                added += 1

            # Re-sort lead queue by priority
            self.lead_queue.sort()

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
            log.error(f"Invalid ratio: {ratio} (must be {self.min_ratio}-{self.max_ratio})")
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
            1 for bot in self.bots.values()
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
            idle_bots = sum(1 for bot in self.bots.values() if bot.state == BotState.IDLE)
            active_bots = len(self.bots) - idle_bots
            active_calls = sum(
                1 for bot in self.bots.values()
                if bot.state in [BotState.TALKING, BotState.RINGING]
            )

            # Calculate calls per hour (based on last hour)
            current_time = time.time()
            recent_calls = [
                ts for ts in self.call_timestamps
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
                if self.call_durations else 0.0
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
                'active_bots': active_bots,
                'idle_bots': idle_bots,
                'total_bots': len(self.bots),
                'active_calls': active_calls,
                'calls_per_hour': calls_per_hour,
                'total_calls_today': total_calls,
                'successful_calls_today': successful_calls,
                'failed_calls_today': self.stats.failed_calls_today,
                'conversion_rate': conversion_rate,
                'average_call_duration': avg_duration,
                'bots_crashed': self.stats.bots_crashed,
                'ratio': self.ratio,
                'campaigns_running': sum(
                    1 for c in self.campaigns.values()
                    if c.state == CampaignState.RUNNING
                ),
                'leads_in_queue': len(self.lead_queue),
                'leads_in_progress': len(self.leads_in_progress),
                'timestamp': self.stats.timestamp.isoformat()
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
                    1 for bot in self.bots.values()
                    if bot.state in [BotState.DIALING, BotState.RINGING, BotState.TALKING]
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
                bot for bot in self.bots.values()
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
            Next lead or None
        """
        # Find highest priority lead for this campaign
        for i, lead in enumerate(self.lead_queue):
            if (lead.campaign_id == campaign_id and
                lead.lead_id not in self.leads_in_progress):
                # Remove from queue and return
                return self.lead_queue.pop(i)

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

            # Check compliance before dialing
            # TODO: Uncomment when compliance module is available
            # if not await self.compliance.check_number(lead.phone_number):
            #     log.warning(f"Compliance check failed for {lead.phone_number}")
            #     bot.state = BotState.WRAPUP
            #     bot.current_lead = None
            #     return

            # Originate call via Telephony Manager (SignalWire or Asterisk)
            can_dial = self.telephony_manager is not None
            if not self.use_signalwire:
                can_dial = can_dial and self.telephony_manager.connected

            if can_dial:
                # Extract first_name from lead.name (first word) for personalized voicemails
                lead_name = lead.name if hasattr(lead, 'name') and lead.name else ''
                first_name = lead_name.split()[0] if lead_name else ''

                # Get business_name from lead metadata if available
                business_name = ''
                if hasattr(lead, 'metadata') and lead.metadata:
                    business_name = lead.metadata.get('business_name', '')

                variables = {
                    'BOT_ID': bot.bot_id,
                    'LEAD_ID': lead.lead_id,
                    'CAMPAIGN_ID': campaign.campaign_id,
                    'agent_id': str(campaign.agent_id) if hasattr(campaign, 'agent_id') and campaign.agent_id else '',
                    'lead_name': lead_name,
                    'first_name': first_name,
                    'business_name': business_name
                }

                if self.use_signalwire:
                    # SignalWire cloud originate
                    response = await self.telephony_manager.originate(
                        endpoint=lead.phone_number,
                        caller_id=campaign.caller_id or None,
                        variables=variables,
                        timeout_ms=30000
                    )
                    call_success = response.get('status') in ['queued', 'initiated', 'ringing']
                    if call_success:
                        bot.channel_id = response.get('call_sid')  # Store call_sid for hangup
                else:
                    # Asterisk AMI originate
                    response = await self.telephony_manager.originate(
                        endpoint=lead.phone_number,
                        exten=campaign.extension,
                        context=campaign.context,
                        caller_id=campaign.caller_id or "RingAI",
                        variables=variables,
                        timeout_ms=30000
                    )
                    call_success = response.get('Response') == 'Success'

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
                # Re-queue lead
                self.lead_queue.append(bot.current_lead)
                self.lead_queue.sort()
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
                # Clean old call timestamps (keep last 2 hours)
                current_time = time.time()
                self.call_timestamps = [
                    ts for ts in self.call_timestamps
                    if current_time - ts < 7200
                ]

                # Clean old call durations (keep last 1000)
                if len(self.call_durations) > 1000:
                    self.call_durations = self.call_durations[-1000:]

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
                    time_since_activity = (current_time - bot.last_activity).total_seconds()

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

    async def shutdown(self):
        """Graceful shutdown of dialer"""
        log.info("Shutting down dialer...")

        # Set shutdown flag
        self.shutdown_event.set()

        # Stop all campaigns
        for campaign_id in list(self.campaigns.keys()):
            await self.stop_campaign(campaign_id)

        # Cancel background tasks
        tasks = [self.dialer_task, self.stats_task, self.monitor_task]
        for task in tasks:
            if task and not task.done():
                task.cancel()

        # Wait for tasks to complete
        await asyncio.gather(*tasks, return_exceptions=True)

        # Remove all bots
        for bot_id in list(self.bots.keys()):
            await self.remove_bot(bot_id)

        log.info("Dialer shutdown complete")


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
