# Sonus AI Project Memory

## AWS Server Info (Updated Dec 9, 2025)

### Connection Details
- **Elastic IP (Permanent):** 3.151.198.109
- **Instance ID:** i-03e18cb03f47ce152
- **Allocation ID:** eipalloc-02dea929f3e18953e
- **Name Tag:** sonus-ai-server
- **Project Directory on AWS:** /home/ubuntu/ringai/ (NOT sonus_ai)

### SSH Command
```bash
ssh -i /home/ubuntu/Desktop/sonus/sonus_ai/keypair.pem ubuntu@3.151.198.109
```

### Git Pull Command
```bash
ssh -i /home/ubuntu/Desktop/sonus/sonus_ai/keypair.pem ubuntu@3.151.198.109 "cd /home/ubuntu/ringai && git pull origin master"
```

## DNS Settings
- **Domain:** dialer.ringai.us
- **A Record:** 3.151.198.109 (Elastic IP)
- **Old IP (REMOVED):** 3.139.66.238
- **Note:** Old A record was causing 50% traffic loss due to DNS round-robin

## GitHub Repo
- **URL:** https://github.com/Javierg720/ringai.git
- **Branch:** master

---

## Dec 9, 2025 - Major Refactoring Session

### Latest Commit: 7d5ad5ab
Total changes today: ~2,500+ lines added/modified across 20+ files

### HIGH Priority Fixes (Completed)
1. **Removed Piper TTS dead code**
   - Files: `core/bot.py`, `core/voicemail_detector.py`, `utils/config.py`, `api/media_stream.py`
   - Edge TTS is now the sole TTS provider

2. **Fixed sync SignalWire client blocking async**
   - File: `core/signalwire_manager.py`
   - Added 15 `asyncio.to_thread()` wrappers for all REST calls

3. **Added Edge TTS retries/timeouts**
   - Files: `core/voice_bot.py`, `core/tts/edge_tts_provider.py`
   - 3 retries, exponential backoff (0.5s→2s), 3s timeout

4. **Added TTS Semaphore (50 concurrent limit)**
   - Prevents thundering herd on Edge TTS API
   - Global `asyncio.Semaphore(50)` shared across all bots

### MEDIUM Priority Fixes (Completed)
1. **Deepgram WebSocket reconnect**
   - Files: `core/voice_bot.py`, `core/bot.py`
   - Auto-reconnect: 3 attempts, 1s→2s→4s backoff
   - Audio buffering during reconnection

2. **Async event emits**
   - File: `api/events.py`
   - Fire-and-forget pattern, locks for thread safety

3. **DNC/TCPA compliance pre-dial checks**
   - Files: `core/dialer.py`, `core/compliance.py`, `utils/storage.py`
   - `_check_dnc()` with audit logging

### LOW Priority Fixes (Completed)
1. **Structlog observability**
   - New file: `utils/logging.py`
   - JSON/console output, context binding for call_sid/campaign_id

2. **PII encryption in database**
   - New file: `utils/encryption.py`
   - Fernet (AES-128-CBC) for phone numbers
   - Backward compatible with unencrypted data

3. **Auth.py exception hardening**
   - File: `utils/auth.py`
   - Try/except on all JSON/file ops, graceful fallbacks

### Grok Code Review Fixes (Completed)
1. **Async DB wrapper**
   - New file: `utils/async_db.py`
   - `asyncio.to_thread()` for non-blocking SQLite
   - Tenacity retries (3x) for "database is locked" errors

2. **Dialer race condition fix**
   - File: `core/dialer.py`
   - Double-check bot state in `_dispatch_leads` loop

### New Files Created
- `utils/logging.py` - Structured logging with structlog
- `utils/encryption.py` - PII encryption using Fernet
- `utils/async_db.py` - Non-blocking database wrapper
- `assets/logo3.png` - New Sonus AI logo

### New Dependencies
- `structlog>=24.1.0`
- `cryptography>=41.0.0`
- `tenacity` (already present)

### Environment Variables (Optional)
- `PII_ENCRYPTION_KEY` - For PII encryption (auto-generates if not set)

### Branding Updates
- Logo changed to `logo3.png` (sound wave design)
- Text references changed from "Ring AI" to "Sonus AI"

---

## Architecture Summary

### Latency Budget (Target: <500ms)
| Component | Latency |
|-----------|---------|
| WebSocket Connect | ~50ms |
| Agent DB Lookup | ~5ms |
| STT Connect | ~300ms (parallel) |
| TTS Greeting | ~250ms (cached/parallel) |
| **Optimized Total** | **~350ms** |

### Concurrency Limits
- Max Concurrent Calls: 200
- HTTP Connection Pool: 200
- TTS Semaphore: 50
- SQLite WAL mode enabled

### VoiceBot State Machine
`IDLE → CONNECTED → SPEAKING → LISTENING → PROCESSING → ENDED`

### Dialer Bot States
`IDLE → DIALING → RINGING → TALKING → WRAPUP → ERROR`
