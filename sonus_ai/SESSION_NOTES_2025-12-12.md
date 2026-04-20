# Sonus AI Session Notes - December 12, 2025

## Summary
Debugged why the voice bot wasn't talking and added Expo Go mobile app integration.

---

## Issues Found & Fixed

### 1. TTS Server Not Running
**Problem:** The Edge TTS server was not running on port 5050, causing no audio output.

**Solution:** Started the OpenAI-compatible Edge TTS Docker container:
```bash
docker run -d --name openai-edge-tts -p 5050:5050 -e REQUIRE_API_KEY=false travisvn/openai-edge-tts:latest
```

**Verify it's working:**
```bash
curl -s http://localhost:5050/v1/audio/speech \
  -X POST -H "Content-Type: application/json" \
  -d '{"model":"tts-1","input":"Hello test","voice":"en-US-AvaNeural"}' \
  -o /tmp/test.mp3 && file /tmp/test.mp3
```

### 2. API Server Not Running
**Problem:** The Sonus AI API server wasn't running on port 8080.

**Solution:** Fixed config issue and started the server:

**Config fix in `utils/config.py`:**
```python
# Changed from nested Config class to model_config
model_config = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    case_sensitive=True,
    extra="ignore",  # Ignore extra fields like PIPER_MODEL_PATH
)
```

**Start the server:**
```bash
cd /home/ubuntu/Desktop/sonus/sonus_ai
python3 -m uvicorn api.server:app --host 0.0.0.0 --port 8080
```

### 3. Missing Python Dependencies
Installed missing packages:
```bash
pip3 install --break-system-packages structlog tenacity
```

---

## Expo Go Mobile App Integration

### New Files Created

#### 1. `Prompt-Perfecter/client/services/voiceService.ts`
Voice service that connects to the backend via WebSocket - same protocol as dialer bots.

Features:
- WebSocket connection to `/media/browser-test/{agent_id}`
- Audio playback with `expo-av`
- State management (idle, connecting, listening, speaking, processing)
- Transcript handling
- Interrupt support

#### 2. Updated `Prompt-Perfecter/client/screens/HomeScreen.tsx`
Real voice conversation UI (replaced mock implementation).

Features:
- Tap orb to connect and start conversation
- Visual states (green=listening, blue/purple=speaking, orange=thinking)
- Message transcript display
- Text input fallback
- End call button

#### 3. Updated `Prompt-Perfecter/package.json`
Added required Expo packages:
```json
"expo-av": "~15.0.2",
"expo-file-system": "~18.0.12",
```

---

## API Keys & Tokens (for reference)

| Service | Key/Value |
|---------|-----------|
| SignalWire Project ID | `${SIGNALWIRE_PROJECT_ID}` |
| SignalWire Token | `${SIGNALWIRE_TOKEN}` (REVOKED - see SECURITY_ROTATION.md) |
| SignalWire Space | `jmglobal.signalwire.com` |
| Master Number | `${MASTER_NUMBER}` |
| Webhook URL | `https://dialer.ringai.us` |
| Groq API Key | `${GROQ_API_KEY}` (REVOKED - see SECURITY_ROTATION.md) |
| Deepgram API Key | `${DEEPGRAM_API_KEY}` (REVOKED - see SECURITY_ROTATION.md) |
| Gemini API Key | `${GEMINI_API_KEY}` (REVOKED - see SECURITY_ROTATION.md) |

---

## Services Status

| Service | Port | Command to Start |
|---------|------|------------------|
| TTS Server | 5050 | `docker start openai-edge-tts` |
| API Server | 8080 | `python3 -m uvicorn api.server:app --host 0.0.0.0 --port 8080` |

**Check health:**
```bash
# TTS
curl http://localhost:5050/v1/audio/speech -X POST -H "Content-Type: application/json" -d '{"model":"tts-1","input":"test","voice":"en-US-AvaNeural"}' -o /dev/null -w "%{http_code}"

# API
curl http://localhost:8080/health
```

---

## Running the Expo App

```bash
cd /home/ubuntu/Desktop/sonus/sonus_ai/Prompt-Perfecter

# Install dependencies
npm install

# Start Expo
npx expo start
```

Then scan QR code with Expo Go app on your phone.

**Default agent ID:** `1` (change in `HomeScreen.tsx` if needed)

---

## Architecture Overview

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Expo Go App   │────▶│   API Server    │────▶│   TTS Server    │
│   (Mobile)      │ WS  │   (Port 8080)   │ HTTP│   (Port 5050)   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                               │ HTTP
                               ▼
                        ┌─────────────────┐
                        │    Deepgram     │
                        │   (STT Cloud)   │
                        └─────────────────┘
                               │
                               │ HTTP
                               ▼
                        ┌─────────────────┐
                        │      Groq       │
                        │   (LLM Cloud)   │
                        └─────────────────┘
```

**Flow:**
1. User speaks → Expo app records audio
2. Audio sent via WebSocket to API server
3. API server sends to Deepgram STT
4. Transcript sent to Groq LLM
5. Response synthesized by Edge TTS
6. Audio sent back to Expo app via WebSocket
7. Expo app plays audio

---

## Files Modified Today

1. `/home/ubuntu/Desktop/sonus/sonus_ai/utils/config.py` - Fixed pydantic settings
2. `/home/ubuntu/Desktop/sonus/sonus_ai/Prompt-Perfecter/client/services/voiceService.ts` - NEW
3. `/home/ubuntu/Desktop/sonus/sonus_ai/Prompt-Perfecter/client/screens/HomeScreen.tsx` - Updated
4. `/home/ubuntu/Desktop/sonus/sonus_ai/Prompt-Perfecter/package.json` - Added expo-av, expo-file-system

---

## Next Steps

1. Test the Expo app connection
2. Add speech recognition (expo-speech or stream to Deepgram)
3. Add real-time audio streaming instead of text input
4. Configure multiple agents in the app
