# Bot.py Quick Start Guide

## Installation

```bash
# Install dependencies
pip install groq deepgram-sdk piper-tts

# Download Piper model
mkdir -p /usr/share/piper/models
cd /usr/share/piper/models
wget https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx
wget https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json

# Set environment variables
export GROQ_API_KEY="gsk_your_key_here"
export DEEPGRAM_API_KEY="your_key_here"
```

## Basic Usage (Standalone Bot)

```python
from bot import create_bot
import asyncio

async def main():
    # Create bot
    bot = await create_bot(
        bot_id="bot-001",
        groq_api_key="gsk_...",
        deepgram_api_key="...",
        piper_model_path="/usr/share/piper/models/en_US-lessac-medium.onnx"
    )

    # Start call
    await bot.start_call("+15551234567")
    await bot.on_call_connected()

    # Your integration feeds audio
    # await bot.feed_audio(audio_chunk)

    # End call
    summary = await bot.end_call()
    print(summary["disposition"])

asyncio.run(main())
```

## Full SIP Integration

```python
from bot_sip_integration import create_bot_sip_bridge
import asyncio

async def main():
    # Initialize bridge
    bridge = await create_bot_sip_bridge(
        ami_host="127.0.0.1",
        ami_port=5038,
        ami_username="admin",
        ami_secret="your_secret"
    )

    # Create bot call (handles everything automatically)
    bot = await bridge.create_bot_call(
        bot_id="bot-001",
        groq_api_key="gsk_...",
        deepgram_api_key="...",
        piper_model_path="/usr/share/piper/models/en_US-lessac-medium.onnx",
        phone_number="+15551234567",
        endpoint="your_sip_trunk",
        campaign_config={
            "campaign_name": "sales_outreach",
            "lead_name": "John Doe",
            "lead_company": "Acme Corp"
        }
    )

    # Bridge handles all SIP events automatically
    # Bot will automatically answer, converse, and hang up

    print(f"Bot {bot.bot_id} active")

asyncio.run(main())
```

## Custom Callbacks

```python
from bot import Bot, BotState

def on_state_change(state: BotState):
    print(f"Bot state: {state.value}")
    if state == BotState.SPEAKING:
        # Bot is talking
        pass
    elif state == BotState.LISTENING:
        # Waiting for human
        pass

def on_audio_output(audio_chunk: bytes):
    # Send to your audio output (SIP/RTP/speaker)
    send_to_phone(audio_chunk)

bot = Bot(
    bot_id="bot-001",
    groq_api_key="...",
    deepgram_api_key="...",
    on_state_change=on_state_change,
    on_audio_output=on_audio_output
)
```

## With CRM Context

```python
# Create bot
bot = await create_bot(...)

# Inject context for personalized conversation
await bot.inject_context({
    "lead_name": "John Doe",
    "lead_company": "Acme Corp",
    "previous_interaction": "Requested product demo 2 weeks ago",
    "budget": "$50,000-$100,000",
    "decision_maker": "Yes",
    "pain_points": ["Slow manual processes", "High error rate"]
})

# Now bot will use this context in conversation
```

## Custom System Prompt

```python
custom_prompt = """You are Sarah, a sales representative for Acme Solutions.
You're calling to follow up on a previous demo request.

Key objectives:
1. Confirm interest level
2. Identify budget and timeline
3. Schedule product demo
4. Handle objections professionally

Keep responses brief (1-2 sentences) as this is a phone call.
Be friendly, professional, and listen actively."""

bot = Bot(
    bot_id="bot-001",
    system_prompt=custom_prompt,
    ...
)
```

## Check Performance

```python
# End call and get metrics
summary = await bot.end_call()

metrics = summary["metrics"]
print(f"Duration: {metrics['duration_seconds']:.1f}s")
print(f"Total turns: {metrics['total_turns']}")
print(f"Avg STT latency: {metrics['avg_stt_latency_ms']:.0f}ms")
print(f"Avg LLM latency: {metrics['avg_llm_latency_ms']:.0f}ms")
print(f"Avg TTS latency: {metrics['avg_tts_latency_ms']:.0f}ms")
print(f"Avg roundtrip: {metrics['avg_roundtrip_ms']:.0f}ms")
print(f"Interruptions: {metrics['interruptions']}")

# Check if meeting targets
if metrics['avg_roundtrip_ms'] <= 500:
    print("✓ Performance target met!")
```

## Get Disposition

```python
summary = await bot.end_call()

disposition = summary["disposition"]
print(f"Outcome: {disposition['outcome']}")        # interested, not_interested, etc.
print(f"Sentiment: {disposition['sentiment']}")    # positive, neutral, negative
print(f"Summary: {disposition['summary']}")
print(f"Next action: {disposition['next_action']}")
```

## Multiple Concurrent Bots

```python
async def run_campaign():
    bots = []

    # Create 10 bots
    for i in range(10):
        bot = await create_bot(
            bot_id=f"bot-{i:03d}",
            groq_api_key="...",
            deepgram_api_key="..."
        )
        bots.append(bot)

    # Start all calls
    tasks = [bot.start_call(f"+155512340{i}") for i, bot in enumerate(bots)]
    await asyncio.gather(*tasks)

    print(f"Running {len(bots)} concurrent calls")
```

## Call Control

```python
# Transfer call
if user_wants_human:
    await bridge.transfer_call("bot-001", "agent_extension")

# Human takeover
if escalation_needed:
    await bridge.takeover_call("bot-001", "supervisor_endpoint")

# Hangup
await bridge.hangup_bot_call("bot-001")

# Emergency stop
await bot.emergency_stop()
```

## Error Handling

```python
try:
    bot = await create_bot(...)
    await bot.start_call("+15551234567")
    await bot.on_call_connected()

except Exception as e:
    print(f"Error: {e}")
    await bot.emergency_stop()

finally:
    # Cleanup
    if bot.get_state() != BotState.ENDED:
        await bot.end_call(reason="error")
```

## Audio Format

All audio must be:
- **Sample Rate**: 8000 Hz (telephony standard)
- **Bit Depth**: 16-bit
- **Channels**: Mono (1 channel)
- **Format**: Raw PCM (no headers)
- **Chunk Size**: 320 bytes (20ms at 8kHz)

```python
# Convert audio if needed
import audioop
import wave

# From WAV file
with wave.open("audio.wav", "rb") as wav:
    audio = wav.readframes(wav.getnframes())

    # Resample to 8kHz if needed
    if wav.getframerate() != 8000:
        audio = audioop.ratecv(
            audio, 2, 1, wav.getframerate(), 8000, None
        )[0]

    # Feed to bot in chunks
    chunk_size = 320
    for i in range(0, len(audio), chunk_size):
        chunk = audio[i:i+chunk_size]
        await bot.feed_audio(chunk)
```

## Logging

```python
import logging

# Enable debug logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Or specific logger
log = logging.getLogger("bot")
log.setLevel(logging.INFO)
```

## Common Issues

### Bot not responding
- Check Groq API key is valid
- Verify Deepgram API key
- Ensure audio is being fed to `bot.feed_audio()`
- Check logs for STT transcription

### Audio quality issues
- Verify 8kHz, 16-bit PCM format
- Check chunk size is correct (320 bytes)
- Monitor audio buffer queue depth

### High latency
- Check network latency to APIs
- Profile TTS synthesis time
- Reduce conversation history size
- Use faster Piper model if needed

### Interrupts not working
- Verify Deepgram VAD events enabled
- Check `interrupt_threshold_ms` setting
- Ensure audio input is continuous

## State Machine

```
IDLE        Initial state, no call
  ↓
DIALING     Call being originated
  ↓
CONNECTED   Call answered, STT started
  ↓
SPEAKING    Bot is talking (TTS playing)
  ↓
LISTENING   Waiting for human response
  ↓
SPEAKING    (loop continues)
  ↓
ENDED       Call terminated
```

## Files

- **bot.py**: Main bot implementation (818 lines)
- **bot_example.py**: 8 complete examples (369 lines)
- **bot_sip_integration.py**: SIP bridge (381 lines)
- **BOT_README.md**: Full documentation (573 lines)
- **IMPLEMENTATION_SUMMARY.md**: Architecture overview
- **QUICK_START.md**: This file

## Resources

- **Groq Console**: https://console.groq.com/
- **Deepgram Console**: https://console.deepgram.com/
- **Piper Models**: https://github.com/rhasspy/piper
- **Asterisk AMI**: https://docs.asterisk.org/

## Support

For issues or questions:
1. Check BOT_README.md for detailed documentation
2. Run examples: `python bot_example.py <example_name>`
3. Enable debug logging to see detailed flow
4. Review IMPLEMENTATION_SUMMARY.md for architecture

## Next Steps

1. Install dependencies
2. Configure API keys
3. Download Piper model
4. Run basic example: `python bot_example.py basic`
5. Integrate with your SIP setup
6. Customize system prompt for your use case
7. Add CRM context
8. Deploy to production

## Performance Targets

| Metric | Target | Actual (Typical) |
|--------|--------|------------------|
| TTS Latency | 180-280ms | ~220ms |
| LLM Latency | <300ms | ~200ms |
| STT Latency | Real-time | ~100ms |
| Round-trip | <500ms | ~400ms |

Meeting these targets requires:
- Fast network to APIs
- Proper async implementation
- Efficient audio processing
- Optimized Piper model
