"""
NeuralSync - Bot + SIP Manager Integration
Complete integration between bot.py and sip_manager.py
"""

import asyncio
import logging
from typing import Dict, Optional, Any
from dataclasses import dataclass

from bot import Bot, BotState, create_bot
from sip_manager import SIPManager, get_sip_manager

log = logging.getLogger(__name__)


@dataclass
class ActiveCall:
    """Represents an active bot call"""
    bot: Bot
    channel_id: str
    remote_channel: Optional[str] = None
    call_metadata: Dict[str, Any] = None


class BotSIPBridge:
    """
    Bridge between Bot and SIPManager
    Handles audio routing, call control, and event synchronization
    """

    def __init__(self, sip_manager: SIPManager):
        """
        Initialize bot-SIP bridge

        Args:
            sip_manager: Initialized SIPManager instance
        """
        self.sip = sip_manager
        self.active_calls: Dict[str, ActiveCall] = {}

        # Register SIP event handlers
        self._setup_sip_handlers()

        log.info("BotSIPBridge initialized")

    def _setup_sip_handlers(self):
        """Register handlers for SIP events"""
        self.sip.on_event("Bridge", self._on_call_bridged)
        self.sip.on_event("Hangup", self._on_call_hangup)
        self.sip.on_event("Newchannel", self._on_new_channel)

    async def create_bot_call(
        self,
        bot_id: str,
        groq_api_key: str,
        deepgram_api_key: str,
        piper_model_path: str,
        phone_number: str,
        endpoint: str,
        context: str = "synergy-bot",
        campaign_config: Dict[str, Any] = None
    ) -> Optional[Bot]:
        """
        Create bot and initiate outbound call

        Args:
            bot_id: Unique bot identifier
            groq_api_key: Groq API key
            deepgram_api_key: Deepgram API key
            piper_model_path: Path to Piper TTS model
            phone_number: Destination phone number
            endpoint: SIP endpoint to originate from
            context: Asterisk dialplan context
            campaign_config: Campaign/CRM context

        Returns:
            Bot instance or None if failed
        """
        try:
            # Create bot with callbacks
            bot = Bot(
                bot_id=bot_id,
                groq_api_key=groq_api_key,
                deepgram_api_key=deepgram_api_key,
                piper_model_path=piper_model_path,
                on_state_change=lambda state: self._on_bot_state_change(bot_id, state),
                on_audio_output=lambda chunk: self._on_bot_audio_output(bot_id, chunk)
            )

            # Inject campaign context if provided
            if campaign_config:
                await bot.inject_context(campaign_config)

            # Start bot in dialing state
            await bot.start_call(phone_number, metadata={
                "endpoint": endpoint,
                "context": context,
                **(campaign_config or {})
            })

            # Originate SIP call
            response = await self.sip.originate(
                endpoint=endpoint,
                exten=phone_number,
                context=context,
                variables={
                    "BOT_ID": bot_id,
                    "CAMPAIGN": campaign_config.get("campaign_name", "default") if campaign_config else "default"
                }
            )

            if response.get("Response") != "Success":
                log.error(f"SIP originate failed: {response}")
                await bot.end_call(reason="originate_failed")
                return None

            log.info(f"Bot {bot_id} call originated to {phone_number}")
            return bot

        except Exception as e:
            log.error(f"Failed to create bot call: {e}")
            return None

    def _on_new_channel(self, event: Dict[str, str]):
        """Handle new channel creation"""
        channel_id = event.get("Channel", "")
        variables = event.get("Variable", "")

        # Check if this is a bot channel
        if "BOT_ID=" in variables:
            bot_id = None
            for var in variables.split(","):
                if var.startswith("BOT_ID="):
                    bot_id = var.split("=", 1)[1]
                    break

            if bot_id:
                # Find bot instance (would need registry)
                # For now, just log
                log.info(f"New channel {channel_id} for bot {bot_id}")

    def _on_call_bridged(self, event: Dict[str, str]):
        """Handle call bridge event (call answered)"""
        channel1 = event.get("Channel1", "")
        channel2 = event.get("Channel2", "")

        # Find which channel belongs to a bot
        for bot_id, call in self.active_calls.items():
            if call.channel_id in [channel1, channel2]:
                # Call answered!
                call.remote_channel = channel2 if call.channel_id == channel1 else channel1
                log.info(f"Bot {bot_id} call bridged: {call.channel_id} <-> {call.remote_channel}")

                # Notify bot that call is connected
                asyncio.create_task(call.bot.on_call_connected())
                break

    def _on_call_hangup(self, event: Dict[str, str]):
        """Handle call hangup"""
        channel_id = event.get("Channel", "")
        cause = event.get("Cause", "")

        # Find bot for this channel
        for bot_id, call in list(self.active_calls.items()):
            if call.channel_id == channel_id or call.remote_channel == channel_id:
                log.info(f"Bot {bot_id} call hangup: {cause}")

                # End bot call
                asyncio.create_task(self._end_bot_call(bot_id, reason=f"hangup_{cause}"))
                break

    async def _end_bot_call(self, bot_id: str, reason: str = "normal"):
        """End bot call and cleanup"""
        if bot_id in self.active_calls:
            call = self.active_calls[bot_id]

            # End bot
            summary = await call.bot.end_call(reason=reason)

            # Remove from active calls
            del self.active_calls[bot_id]

            log.info(f"Bot {bot_id} call ended: {summary['disposition']}")
            return summary

        return None

    def _on_bot_state_change(self, bot_id: str, state: BotState):
        """Handle bot state changes"""
        log.info(f"Bot {bot_id} state: {state.value}")

        # Could trigger actions based on state
        if state == BotState.ENDED:
            # Cleanup if needed
            pass

    def _on_bot_audio_output(self, bot_id: str, audio_chunk: bytes):
        """
        Handle audio output from bot
        Send to SIP channel

        Args:
            bot_id: Bot identifier
            audio_chunk: Raw PCM audio (8kHz, 16-bit, mono)
        """
        if bot_id not in self.active_calls:
            return

        call = self.active_calls[bot_id]

        # TODO: Send audio to Asterisk channel
        # This requires external audio bridge (EAGI, ARI, etc.)
        # For now, this is a placeholder for the integration point

        # Example with ExternalMedia (Asterisk 16+):
        # await self.sip.send_audio(call.channel_id, audio_chunk)

        log.debug(f"Bot {bot_id} audio output: {len(audio_chunk)} bytes")

    async def register_bot_call(self, bot: Bot, channel_id: str, metadata: Dict[str, Any] = None):
        """
        Register active bot call

        Args:
            bot: Bot instance
            channel_id: Asterisk channel ID
            metadata: Additional call metadata
        """
        self.active_calls[bot.bot_id] = ActiveCall(
            bot=bot,
            channel_id=channel_id,
            call_metadata=metadata
        )
        log.info(f"Registered bot {bot.bot_id} on channel {channel_id}")

    async def transfer_call(self, bot_id: str, destination: str, context: str = "synergy-transfer"):
        """
        Transfer bot call to another destination

        Args:
            bot_id: Bot to transfer
            destination: Transfer destination (extension or number)
            context: Dialplan context for transfer
        """
        if bot_id not in self.active_calls:
            log.error(f"Bot {bot_id} not found for transfer")
            return False

        call = self.active_calls[bot_id]

        try:
            # Redirect the remote channel (human) to new destination
            if call.remote_channel:
                await self.sip.redirect(
                    channel=call.remote_channel,
                    context=context,
                    exten=destination,
                    priority="1"
                )

                # End bot
                await self._end_bot_call(bot_id, reason="transferred")
                log.info(f"Bot {bot_id} call transferred to {destination}")
                return True
            else:
                log.error(f"Bot {bot_id} has no remote channel to transfer")
                return False

        except Exception as e:
            log.error(f"Transfer failed: {e}")
            return False

    async def takeover_call(self, bot_id: str, agent_endpoint: str):
        """
        Human agent takes over bot call

        Args:
            bot_id: Bot to takeover
            agent_endpoint: SIP endpoint for agent
        """
        if bot_id not in self.active_calls:
            log.error(f"Bot {bot_id} not found for takeover")
            return False

        call = self.active_calls[bot_id]

        try:
            # Use SIPManager takeover functionality
            success = await self.sip.takeover(
                bot_channel=call.channel_id,
                human_channel=call.remote_channel,
                takeover_endpoint=agent_endpoint
            )

            if success:
                # End bot
                await self._end_bot_call(bot_id, reason="takeover")
                log.info(f"Bot {bot_id} call taken over by {agent_endpoint}")
                return True
            else:
                log.error(f"Takeover failed for bot {bot_id}")
                return False

        except Exception as e:
            log.error(f"Takeover error: {e}")
            return False

    async def hangup_bot_call(self, bot_id: str):
        """Hangup bot call"""
        if bot_id not in self.active_calls:
            return False

        call = self.active_calls[bot_id]

        try:
            # Hangup both channels
            await self.sip.hangup(call.channel_id)
            if call.remote_channel:
                await self.sip.hangup(call.remote_channel)

            # End bot
            await self._end_bot_call(bot_id, reason="hangup")
            return True

        except Exception as e:
            log.error(f"Hangup error: {e}")
            return False

    def get_active_bots(self) -> Dict[str, ActiveCall]:
        """Get all active bot calls"""
        return self.active_calls.copy()

    async def shutdown(self):
        """Shutdown all active bot calls"""
        log.info("Shutting down all bot calls")

        tasks = []
        for bot_id in list(self.active_calls.keys()):
            tasks.append(self._end_bot_call(bot_id, reason="shutdown"))

        await asyncio.gather(*tasks, return_exceptions=True)
        log.info("All bot calls ended")


# Factory function
async def create_bot_sip_bridge(
    ami_host: str = "127.0.0.1",
    ami_port: int = 5038,
    ami_username: str = "admin",
    ami_secret: str = ""
) -> BotSIPBridge:
    """
    Create and initialize BotSIPBridge

    Args:
        ami_host: Asterisk Manager Interface host
        ami_port: AMI port
        ami_username: AMI username
        ami_secret: AMI secret

    Returns:
        Initialized BotSIPBridge
    """
    # Get or create SIP manager
    sip = SIPManager(ami_host, ami_port, ami_username, ami_secret)
    await sip.connect()

    # Create bridge
    bridge = BotSIPBridge(sip)

    return bridge


# Example usage
async def example_usage():
    """Example of complete bot + SIP integration"""

    # Initialize bridge
    bridge = await create_bot_sip_bridge(
        ami_host="127.0.0.1",
        ami_port=5038,
        ami_username="admin",
        ami_secret="secret"
    )

    # Create bot call
    bot = await bridge.create_bot_call(
        bot_id="bot-001",
        groq_api_key="gsk_...",
        deepgram_api_key="...",
        piper_model_path="/usr/share/piper/models/en_US-lessac-medium.onnx",
        phone_number="+15551234567",
        endpoint="mytrunk",
        campaign_config={
            "campaign_name": "sales_campaign",
            "lead_name": "John Doe",
            "lead_company": "Acme Corp"
        }
    )

    if bot:
        log.info(f"Bot call created: {bot.bot_id}")

        # Wait for call to complete
        while bot.get_state() != BotState.ENDED:
            await asyncio.sleep(1)

        log.info("Call completed")

    # Shutdown
    await bridge.shutdown()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(example_usage())
