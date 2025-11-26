# Synergy AI Bot Core

Production-grade async AI phone bot with <500ms round-trip latency.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      Bot Instance                        │
├─────────────────────────────────────────────────────────┤
│                                                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   Deepgram   │  │     Groq     │  │    Piper     │  │
│  │   Nova-2     │  │  LLM 70B     │  │     TTS      │  │
│  │     STT      │  │              │  │  180-280ms   │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  │
│         │                 │                 │           │
│         │                 │                 │           │
│  ┌──────▼─────────────────▼─────────────────▼───────┐  │
│  │          State Machine (IDLE → ENDED)            │  │
│  │  - Interrupt detection                           │  │
│  │  - Conversation history                          │  │
│  │  - Performance metrics                           │  │
│  └──────────────────────────────────────────────────┘  │
│                                                           │
└─────────────────────────────────────────────────────────┘
         ▲                                       │
         │ Audio In (8kHz PCM)                   │ Audio Out
         │                                       ▼
    ┌────┴───────────────────────────────────────────┐
    │            SIPManager Integration              │
    │  - Originate calls                             │
    │  - Audio streaming (RTP)                       │
    │  - Call control (hangup, transfer)             │
    └────────────────────────────────────────────────┘
```

## Features

### Core Capabilities
- **Single Call Management**: One bot instance handles one call at a time
- **State Machine**: Tracks conversation state (IDLE → DIALING → CONNECTED → SPEAKING/LISTENING → ENDED)
- **Interrupt Handling**: Detects when human starts speaking during bot speech
- **Auto-Disposition**: LLM-powered call outcome analysis
- **Performance Tracking**: Real-time latency metrics

### Technology Stack
- **LLM**: Groq (llama-3.1-70b-instant) - Fast inference for conversation
- **STT**: Deepgram Nova-2 - Streaming speech-to-text
- **TTS**: Piper with ONNX runtime - Fast, high-quality synthesis (180-280ms target)
- **Async**: Full asyncio implementation for concurrent operations

### Performance Targets
- **TTS Latency**: 180-280ms (Piper synthesis)
- **LLM Latency**: <300ms (Groq inference)
- **Total Round-trip**: <500ms (hear → process → respond)

## State Machine

```
IDLE
  └─> DIALING (call initiated)
       └─> CONNECTED (call answered)
            ├─> SPEAKING (bot talking)
            │    └─> LISTENING (human turn)
            │         └─> SPEAKING (loop)
            └─> ENDED (call finished)
```

### State Transitions
- **IDLE → DIALING**: `start_call()` called
- **DIALING → CONNECTED**: `on_call_connected()` called (from SIP)
- **CONNECTED → SPEAKING**: Bot generates greeting
- **SPEAKING → LISTENING**: TTS completes or interrupted
- **LISTENING → SPEAKING**: Human speech processed, bot responds
- **ANY → ENDED**: `end_call()` called

## Usage

### Basic Usage

```python
from bot import create_bot

# Create bot
bot = await create_bot(
    bot_id="bot-001",
    groq_api_key="gsk_...",
    deepgram_api_key="...",
    piper_model_path="/usr/share/piper/models/en_US-lessac-medium.onnx"
)

# Set up callbacks
def on_state_change(state):
    print(f"Bot state: {state.value}")

def on_audio_output(audio_chunk):
    # Send to SIP/RTP stream
    sip_manager.send_audio(channel_id, audio_chunk)

bot.on_state_change = on_state_change
bot.on_audio_output = on_audio_output

# Start call
await bot.start_call("+15551234567")

# When call connects (triggered by SIP event)
await bot.on_call_connected()

# Feed incoming audio to bot
while call_active:
    audio_chunk = await sip_manager.receive_audio()
    await bot.feed_audio(audio_chunk)

# End call
summary = await bot.end_call()
print(summary["disposition"])
```

### With CRM Context

```python
# Inject CRM data for personalized conversation
await bot.inject_context({
    "lead_name": "John Doe",
    "lead_company": "Acme Corp",
    "previous_interaction": "Requested demo",
    "budget": "$50k-100k",
    "decision_maker": "Yes"
})
```

### SIP Integration Pattern

```python
from sip_manager import get_sip_manager
from bot import create_bot

class BotSIPIntegration:
    def __init__(self, sip_manager, bot):
        self.sip = sip_manager
        self.bot = bot
        self.channel_id = None

        # Hook callbacks
        self.bot.on_audio_output = self.send_audio
        self.sip.on_event("Bridge", self.on_connected)
        self.sip.on_event("Hangup", self.on_hangup)

    async def make_call(self, endpoint, destination):
        await self.bot.start_call(destination)

        response = await self.sip.originate(
            endpoint=endpoint,
            exten=destination,
            context="synergy-bot",
            variables={"BOT_ID": self.bot.bot_id}
        )

        return response

    def on_connected(self, event):
        self.channel_id = event["Channel"]
        asyncio.create_task(self.bot.on_call_connected())

    def on_hangup(self, event):
        if event["Channel"] == self.channel_id:
            asyncio.create_task(self.bot.end_call())

    def send_audio(self, audio_chunk):
        # Send to Asterisk/RTP
        # Implementation depends on audio streaming method
        pass

    async def receive_audio_loop(self):
        # Receive audio from SIP and feed to bot
        while self.bot.state != BotState.ENDED:
            audio = await self.get_audio_from_sip()
            await self.bot.feed_audio(audio)

# Usage
sip = get_sip_manager()
bot = await create_bot(...)
integration = BotSIPIntegration(sip, bot)
await integration.make_call("endpoint123", "+15551234567")
```

## API Reference

### Bot Class

#### Constructor

```python
Bot(
    bot_id: str,
    groq_api_key: str,
    deepgram_api_key: str,
    piper_model_path: str = "/usr/share/piper/models/en_US-lessac-medium.onnx",
    system_prompt: str = None,
    on_state_change: Callable[[BotState], None] = None,
    on_audio_output: Callable[[bytes], None] = None
)
```

#### Methods

**Call Control**
- `async start_call(phone_number: str, metadata: Dict = None)`: Initiate outbound call
- `async on_call_connected()`: Called when call is answered
- `async end_call(reason: str = "normal") -> Dict`: End call and get summary
- `async emergency_stop()`: Immediate halt of all operations

**Audio Processing**
- `async feed_audio(audio_chunk: bytes)`: Feed incoming audio for STT (8kHz PCM)
- `async speak(text: str)`: Synthesize and output speech

**Context Management**
- `async inject_context(context: Dict[str, Any])`: Add CRM/campaign context
- `get_conversation_history() -> List[ConversationTurn]`: Get conversation log

**State**
- `get_state() -> BotState`: Get current state

#### Callbacks

**on_state_change(state: BotState)**
Called when bot transitions between states.

```python
def on_state_change(state):
    if state == BotState.SPEAKING:
        print("Bot is speaking")
```

**on_audio_output(audio_chunk: bytes)**
Called when bot has audio to output (8kHz, 16-bit PCM, mono).

```python
def on_audio_output(chunk):
    # Send to SIP/RTP
    send_to_phone_line(chunk)
```

### BotState Enum

```python
class BotState(Enum):
    IDLE = "idle"
    DIALING = "dialing"
    CONNECTED = "connected"
    SPEAKING = "speaking"
    LISTENING = "listening"
    ENDED = "ended"
```

### ConversationTurn

```python
@dataclass
class ConversationTurn:
    timestamp: datetime
    speaker: str  # 'human', 'bot', or 'system'
    text: str
    duration_ms: float
    metadata: Dict[str, Any]
```

## Performance Optimization

### Latency Breakdown

```
Human speaks → STT (streaming) → LLM inference → TTS synthesis → Audio output
     ↓              ↓                  ↓                ↓              ↓
  Real-time      ~100ms            200-300ms        180-280ms      Real-time
```

### Optimization Strategies

1. **Streaming STT**: Deepgram starts transcribing immediately
2. **Fast LLM**: Groq optimized for low latency inference
3. **Efficient TTS**: Piper ONNX with CPU optimization
4. **Async Pipeline**: All operations run concurrently
5. **Interrupt Detection**: Stop TTS immediately on human speech

### Monitoring Metrics

```python
summary = await bot.end_call()
metrics = summary["metrics"]

print(f"Avg TTS: {metrics['avg_tts_latency_ms']}ms (target: 180-280ms)")
print(f"Avg LLM: {metrics['avg_llm_latency_ms']}ms (target: <300ms)")
print(f"Avg Roundtrip: {metrics['avg_roundtrip_ms']}ms (target: <500ms)")
print(f"Interruptions: {metrics['interruptions']}")
```

## Error Handling

### Graceful Degradation

```python
try:
    await bot.on_call_connected()
except Exception as e:
    log.error(f"Connection failed: {e}")
    await bot.end_call(reason="error")
```

### Service Failures

- **STT Failure**: Bot falls back to silence detection
- **LLM Failure**: Bot uses fallback responses
- **TTS Failure**: Call continues without bot speech
- **Network Issues**: Automatic reconnection for Deepgram

## Auto-Disposition

At call end, bot analyzes conversation and generates structured disposition:

```json
{
  "outcome": "interested",
  "sentiment": "positive",
  "summary": "Lead interested in product demo, requested follow-up next week",
  "key_points": [
    "Budget approved",
    "Decision maker on call",
    "Wants technical demo"
  ],
  "next_action": "schedule_demo"
}
```

### Disposition Outcomes
- `connected`: Successful conversation
- `voicemail`: Detected voicemail
- `no_answer`: No answer
- `busy`: Busy signal
- `interested`: Lead showed interest
- `not_interested`: Lead declined
- `callback`: Requested callback
- `other`: Other outcome

## Configuration

### Piper Models

Download models from: https://github.com/rhasspy/piper

Recommended for telephony (8kHz):
- `en_US-lessac-medium.onnx` (balanced quality/speed)
- `en_US-amy-medium.onnx` (female voice)
- `en_US-ryan-medium.onnx` (male voice)

Place in: `/usr/share/piper/models/`

### Environment Variables

```bash
export GROQ_API_KEY="gsk_..."
export DEEPGRAM_API_KEY="..."
export PIPER_MODEL_PATH="/usr/share/piper/models/en_US-lessac-medium.onnx"
```

### System Prompt Customization

```python
custom_prompt = """You are Sarah, a sales representative for Acme Corp.
You're calling to follow up on a previous inquiry about our product.
Be friendly, professional, and ask qualifying questions.
Keep responses brief (1-2 sentences) as this is a phone call."""

bot = Bot(
    bot_id="bot-001",
    system_prompt=custom_prompt,
    ...
)
```

## Examples

See `bot_example.py` for complete examples:

```bash
# Run basic example
python bot_example.py basic

# Run with context injection
python bot_example.py context

# Run performance metrics example
python bot_example.py metrics

# See all examples
python bot_example.py
```

## Dependencies

```
groq>=0.4.0
deepgram-sdk>=3.0.0
piper-tts>=1.2.0
```

Install:
```bash
pip install groq deepgram-sdk piper-tts
```

## Production Deployment

### Resource Requirements
- **CPU**: 2+ cores (TTS synthesis)
- **RAM**: 2GB+ per bot instance
- **Network**: Low latency to Groq/Deepgram APIs

### Scaling
- Run multiple bot instances for concurrent calls
- Each bot manages one call independently
- No shared state between bots

### Monitoring
- Track latency metrics per call
- Alert on >500ms round-trip times
- Monitor API rate limits (Groq, Deepgram)

### Best Practices
1. Reuse Piper models across bots (load once, share)
2. Pool Groq/Deepgram connections
3. Log all conversations for quality assurance
4. Implement retry logic for API failures
5. Use proper async context managers

## Troubleshooting

### High Latency

**Symptom**: Round-trip >500ms

**Solutions**:
- Check network latency to APIs
- Profile TTS synthesis time
- Verify LLM response times
- Reduce conversation history context

### Audio Issues

**Symptom**: Choppy or distorted audio

**Solutions**:
- Verify 8kHz, 16-bit PCM format
- Check audio chunk sizes (160 samples = 20ms)
- Monitor audio buffer queue depth

### Interrupt Detection

**Symptom**: Bot doesn't stop when human speaks

**Solutions**:
- Verify Deepgram VAD events enabled
- Lower `interrupt_threshold_ms`
- Check audio input to STT

### Memory Leaks

**Symptom**: Memory grows over time

**Solutions**:
- Limit conversation history retention
- Ensure proper cleanup in `end_call()`
- Cancel all async tasks
- Close Deepgram connections

## License

Part of Synergy AI - See project LICENSE file
