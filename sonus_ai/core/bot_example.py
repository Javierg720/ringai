"""
Example usage of Sonus Bot
Demonstrates integration patterns and async workflow
"""

import asyncio
import logging
from pathlib import Path
from bot import Bot, BotState, create_bot

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
log = logging.getLogger(__name__)


class MockSIPIntegration:
    """
    Mock SIP integration to demonstrate Bot usage
    In production, this would be replaced with actual SIPManager
    """

    def __init__(self, bot: Bot):
        self.bot = bot
        self.call_active = False

    async def originate_call(self, phone_number: str):
        """Simulate outbound call origination"""
        log.info(f"SIP: Originating call to {phone_number}")
        await self.bot.start_call(
            phone_number,
            metadata={
                "campaign": "demo_campaign",
                "lead_id": "12345",
                "phone_number": phone_number,
            },
        )

        # Simulate ring delay
        await asyncio.sleep(2)

        # Simulate call answer
        log.info("SIP: Call answered")
        self.call_active = True
        await self.bot.on_call_connected()

    async def send_audio(self, audio_chunk: bytes):
        """Send audio to call (from bot TTS)"""
        # In production: send to RTP stream or Asterisk
        pass

    async def receive_audio(self, audio_chunk: bytes):
        """Receive audio from call (to bot STT)"""
        # Feed to bot for processing
        await self.bot.feed_audio(audio_chunk)

    async def hangup(self):
        """Hangup call"""
        log.info("SIP: Hanging up call")
        self.call_active = False
        call_summary = await self.bot.end_call(reason="normal")
        log.info(f"Call summary: {call_summary}")


async def example_basic_usage():
    """Basic bot usage example"""
    log.info("=== Basic Bot Usage Example ===")

    # Create bot
    bot = await create_bot(
        bot_id="bot-001",
        groq_api_key="your-groq-api-key-here",
        deepgram_api_key="your-deepgram-api-key-here",
        piper_model_path="/usr/share/piper/models/en_US-lessac-medium.onnx",
    )

    # Set up SIP integration
    sip = MockSIPIntegration(bot)

    # Make a call
    await sip.originate_call("+15551234567")

    # Simulate conversation (in production, audio comes from SIP)
    await asyncio.sleep(2)

    # Simulate human speech detection (would come from STT)
    # In reality, audio chunks are fed via bot.feed_audio()

    # Keep call active for demo
    await asyncio.sleep(10)

    # End call
    await sip.hangup()


async def example_with_context():
    """Example with CRM context injection"""
    log.info("=== Bot with Context Example ===")

    # Create bot
    bot = await create_bot(
        bot_id="bot-002",
        groq_api_key="your-groq-api-key-here",
        deepgram_api_key="your-deepgram-api-key-here",
    )

    # Inject CRM context
    await bot.inject_context(
        {
            "lead_name": "John Doe",
            "lead_company": "Acme Corp",
            "previous_interaction": "Expressed interest in product demo",
            "budget": "$50k-100k",
            "decision_maker": "Yes",
        }
    )

    # Now bot has context for personalized conversation
    log.info("Context injected, bot ready for personalized conversation")


async def example_state_monitoring():
    """Example with state change monitoring"""
    log.info("=== Bot State Monitoring Example ===")

    state_changes = []

    def on_state_change(state: BotState):
        """Track state changes"""
        state_changes.append(
            {"state": state.value, "timestamp": asyncio.get_event_loop().time()}
        )
        log.info(f"State changed: {state.value}")

    def on_audio_output(audio_chunk: bytes):
        """Handle audio output"""
        # Send to SIP/RTP
        log.debug(f"Audio output: {len(audio_chunk)} bytes")

    bot = Bot(
        bot_id="bot-003",
        groq_api_key="your-groq-api-key-here",
        deepgram_api_key="your-deepgram-api-key-here",
        on_state_change=on_state_change,
        on_audio_output=on_audio_output,
    )

    # Simulate call flow
    await bot.start_call("+15551234567")
    await asyncio.sleep(1)
    await bot.on_call_connected()
    await asyncio.sleep(5)
    await bot.end_call()

    # Review state changes
    log.info(f"Total state changes: {len(state_changes)}")
    for change in state_changes:
        log.info(f"  - {change['state']} at {change['timestamp']:.2f}s")


async def example_interrupt_handling():
    """Example demonstrating interrupt handling"""
    log.info("=== Interrupt Handling Example ===")

    interrupt_count = 0

    def on_state_change(state: BotState):
        nonlocal interrupt_count
        if state == BotState.LISTENING and bot.metrics.interruptions > interrupt_count:
            interrupt_count = bot.metrics.interruptions
            log.warning(f"Interrupt detected! Total: {interrupt_count}")

    bot = Bot(
        bot_id="bot-004",
        groq_api_key="your-groq-api-key-here",
        deepgram_api_key="your-deepgram-api-key-here",
        on_state_change=on_state_change,
    )

    await bot.start_call("+15551234567")
    await bot.on_call_connected()

    # Simulate bot speaking
    await bot.speak("This is a longer message that the bot is speaking...")

    # Simulate human interrupting mid-speech
    # In production: STT detects speech and triggers interrupt
    bot._on_speech_started()

    await asyncio.sleep(1)
    await bot.end_call()


async def example_performance_metrics():
    """Example showing performance metrics tracking"""
    log.info("=== Performance Metrics Example ===")

    bot = await create_bot(
        bot_id="bot-005",
        groq_api_key="your-groq-api-key-here",
        deepgram_api_key="your-deepgram-api-key-here",
    )

    await bot.start_call("+15551234567")
    await bot.on_call_connected()

    # Simulate conversation
    await asyncio.sleep(10)

    # End and get metrics
    summary = await bot.end_call()

    metrics = summary["metrics"]
    log.info(f"""
Performance Metrics:
  Duration: {metrics["duration_seconds"]:.1f}s
  Total turns: {metrics["total_turns"]}
  Interruptions: {metrics["interruptions"]}
  Avg STT latency: {metrics["avg_stt_latency_ms"]:.0f}ms
  Avg LLM latency: {metrics["avg_llm_latency_ms"]:.0f}ms (target: <300ms)
  Avg TTS latency: {metrics["avg_tts_latency_ms"]:.0f}ms (target: 180-280ms)
  Avg roundtrip: {metrics["avg_roundtrip_ms"]:.0f}ms (target: <500ms)
""")

    # Check if meeting performance targets
    if metrics["avg_tts_latency_ms"] <= 280:
        log.info("✓ TTS latency target met!")
    if metrics["avg_llm_latency_ms"] <= 300:
        log.info("✓ LLM latency target met!")
    if metrics["avg_roundtrip_ms"] <= 500:
        log.info("✓ Roundtrip latency target met!")


async def example_multi_bot():
    """Example managing multiple concurrent bots"""
    log.info("=== Multi-Bot Example ===")

    # Create multiple bots
    bots = []
    for i in range(3):
        bot = await create_bot(
            bot_id=f"bot-{i:03d}",
            groq_api_key="your-groq-api-key-here",
            deepgram_api_key="your-deepgram-api-key-here",
        )
        bots.append(bot)

    # Start all calls concurrently
    tasks = []
    for i, bot in enumerate(bots):
        task = asyncio.create_task(bot.start_call(f"+155512340{i}"))
        tasks.append(task)

    await asyncio.gather(*tasks)

    log.info(f"Managing {len(bots)} concurrent bots")

    # Simulate calls
    await asyncio.sleep(5)

    # End all calls
    end_tasks = [bot.end_call() for bot in bots]
    summaries = await asyncio.gather(*end_tasks)

    for summary in summaries:
        log.info(f"Bot {summary['bot_id']}: {summary['disposition']}")


async def example_error_handling():
    """Example with error handling"""
    log.info("=== Error Handling Example ===")

    try:
        bot = await create_bot(
            bot_id="bot-error",
            groq_api_key="invalid-key",
            deepgram_api_key="invalid-key",
        )

        await bot.start_call("+15551234567")
        await bot.on_call_connected()

    except Exception as e:
        log.error(f"Error occurred: {e}")
        # Handle gracefully - retry, log, alert, etc.

    finally:
        # Ensure cleanup
        if "bot" in locals():
            await bot.emergency_stop()


async def example_sip_integration():
    """
    Example showing full SIP integration pattern
    This is how bot.py would integrate with sip_manager.py
    """
    log.info("=== SIP Integration Pattern ===")

    # In production, you would import the real SIPManager:
    # from sip_manager import get_sip_manager

    # Mock for demonstration
    class ProductionSIPIntegration:
        """Production SIP integration pattern"""

        def __init__(self, sip_manager, bot: Bot):
            self.sip = sip_manager
            self.bot = bot
            self.channel_id = None

            # Hook up audio callbacks
            self.bot.on_audio_output = self.send_audio_to_sip

        async def make_call(self, endpoint: str, destination: str):
            """Make outbound call with bot"""

            # 1. Start bot dialing state
            await self.bot.start_call(destination)

            # 2. Originate call via SIP
            # response = await self.sip.originate(
            #     endpoint=endpoint,
            #     exten=destination,
            #     context="sonus-bot"
            # )

            # 3. Listen for call events
            # self.sip.on_event("Bridge", self.on_call_connected)
            # self.sip.on_event("Hangup", self.on_call_ended)

            log.info(f"Call originated to {destination}")

        def on_call_connected(self, event):
            """Called when call is answered"""
            self.channel_id = event.get("Channel")
            asyncio.create_task(self.bot.on_call_connected())

        def on_call_ended(self, event):
            """Called when call ends"""
            if event.get("Channel") == self.channel_id:
                asyncio.create_task(self.bot.end_call(reason="hangup"))

        def send_audio_to_sip(self, audio_chunk: bytes):
            """Send bot audio to SIP channel"""
            # In production: write to Asterisk/RTP stream
            # self.sip.send_audio(self.channel_id, audio_chunk)
            pass

        async def receive_sip_audio(self, audio_chunk: bytes):
            """Receive audio from SIP and feed to bot"""
            await self.bot.feed_audio(audio_chunk)

    # Usage
    bot = await create_bot(
        bot_id="bot-sip",
        groq_api_key="your-groq-api-key-here",
        deepgram_api_key="your-deepgram-api-key-here",
    )

    # integration = ProductionSIPIntegration(sip_manager, bot)
    # await integration.make_call("endpoint123", "+15551234567")

    log.info("SIP integration pattern demonstrated")


def main():
    """Run examples"""
    import sys

    examples = {
        "basic": example_basic_usage,
        "context": example_with_context,
        "state": example_state_monitoring,
        "interrupt": example_interrupt_handling,
        "metrics": example_performance_metrics,
        "multi": example_multi_bot,
        "error": example_error_handling,
        "sip": example_sip_integration,
    }

    if len(sys.argv) > 1 and sys.argv[1] in examples:
        example = examples[sys.argv[1]]
        log.info(f"Running example: {sys.argv[1]}")
        asyncio.run(example())
    else:
        log.info("Available examples:")
        for name in examples.keys():
            log.info(f"  - {name}")
        log.info(f"\nUsage: python {sys.argv[0]} <example_name>")


if __name__ == "__main__":
    main()
