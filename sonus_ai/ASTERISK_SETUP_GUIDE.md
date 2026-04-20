# Sonus AI - Asterisk AudioSocket Setup Guide

## Overview

This guide documents the Asterisk + AudioSocket bot system that **eliminates SignalWire media streaming fees** ($0.004/min) by handling audio directly via AudioSocket.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CURRENT (SignalWire WebSocket)           │
│  SignalWire SIP ($0.010) + Media Stream ($0.004) = $0.014/min  │
└─────────────────────────────────────────────────────────────────┘
                              ↓ SWITCH TO ↓
┌─────────────────────────────────────────────────────────────────┐
│                     NEW (Asterisk AudioSocket)                  │
│         SignalWire SIP ($0.010) + AudioSocket ($0) = $0.010/min │
│         or BulkVS SIP ($0.004) + AudioSocket ($0) = $0.004/min  │
└─────────────────────────────────────────────────────────────────┘
```

### Call Flow
```
SIP Trunk (SignalWire/BulkVS)
         ↓
    Asterisk PBX
         ↓
    AudioSocket App
         ↓
    AVR Bot Container (port 9092-9111)
         ↓
    ┌─────────────────────────┐
    │  ASR: Deepgram Nova-2   │  → $0.004/min
    │  LLM: Groq Llama-3.3    │  → FREE
    │  TTS: Edge TTS (Ava)    │  → FREE
    └─────────────────────────┘
```

## Cost Comparison

| Setup | Per Minute | 10k min/month |
|-------|------------|---------------|
| **Current (SignalWire WebSocket)** | $0.014 | $140 |
| **Asterisk + SignalWire SIP** | $0.010 | $100 |
| **Asterisk + BulkVS SIP** | $0.004 | $40 |

**Savings: Up to 71% ($100/month at 10k minutes)**

## Files Created

### Asterisk Configuration
- `asterisk/conf/pjsip.conf` - SIP trunk configuration (SignalWire + BulkVS template)
- `asterisk/conf/extensions.conf` - Dialplan with AudioSocket routing

### From EXODUS_BACKUP (ready to restore)
- `docker-compose-avr-bots_WORKING.yml` - 20 bot containers
- `dialer_orchestrator.py` - Predictive dialing engine
- `avr-llm-groq/index.js` - Groq LLM provider (FREE)
- `avr-tts-edge/index.js` - Edge TTS provider (FREE)

## SignalWire SIP Setup

### 1. Create SIP Endpoint in SignalWire Dashboard
1. Go to https://jmglobal.signalwire.com
2. Navigate to **SIP** → **SIP Endpoints**
3. Create new endpoint:
   - Username: `sonus-dialer`
   - Password: (generate secure password)
   - Allowed Codecs: G.711 (ulaw/alaw)

### 2. Update pjsip.conf
Edit `asterisk/conf/pjsip.conf`:
```ini
[signalwire-auth]
type=auth
auth_type=userpass
username=sonus-dialer
password=YOUR_SIGNALWIRE_SIP_PASSWORD  ; ← Change this
```

### 3. Configure Outbound Caller ID
In SignalWire Dashboard:
1. Go to **Phone Numbers**
2. Assign numbers to SIP endpoint
3. These become your outbound caller IDs

## Switching to BulkVS (Future)

When ready to save more money ($0.004/min vs $0.010/min):

### 1. Sign up at bulkvs.com
- Create account
- Add SIP trunk credentials
- Port or buy DIDs

### 2. Update pjsip.conf
Uncomment the BulkVS section and add credentials:
```ini
[bulkvs-auth]
type=auth
auth_type=userpass
username=YOUR_BULKVS_USERNAME
password=YOUR_BULKVS_PASSWORD
```

### 3. Update extensions.conf
Change the TRUNK variable:
```ini
[globals]
TRUNK=bulkvs  ; Change from 'signalwire'
```

### 4. Update dialer_orchestrator.py
Change the dial string:
```python
"Channel": f"PJSIP/{phone_number}@bulkvs",  ; Was @signalwire
```

## Deployment Steps

### 1. Start Asterisk Container
```bash
docker run -d \
  --name asterisk \
  --network host \
  -v $(pwd)/asterisk/conf:/etc/asterisk \
  -v $(pwd)/recordings:/var/spool/asterisk/monitor \
  mlan/asterisk
```

### 2. Start Bot Pool
```bash
cd /path/to/exodus-backup
docker-compose -f docker-compose-avr-bots_WORKING.yml up -d
```

### 3. Start Dialer Orchestrator
```bash
python dialer_orchestrator.py
```

## Environment Variables

Create `.env` file:
```bash
# API Keys
DEEPGRAM_API_KEY=your_deepgram_key
GROQ_API_KEY=your_groq_key

# SignalWire (for REST API operations)
SIGNALWIRE_PROJECT_ID=f8b7dd0c-e023-4853-9860-599bc7567cb9
SIGNALWIRE_TOKEN=${SIGNALWIRE_TOKEN}
SIGNALWIRE_SPACE=jmglobal

# Asterisk AMI
AMI_HOST=localhost
AMI_PORT=5038
AMI_USERNAME=admin
AMI_PASSWORD=${ASTERISK_AMI_PASSWORD}
```

## Bot Pool Details

| Component | Port | Image |
|-----------|------|-------|
| ASR (Deepgram) | 6010 | agentvoiceresponse/avr-asr-deepgram |
| LLM (Groq) | 6002 | avr-llm-groq:latest |
| TTS (Edge) | 6011 | avr-tts-edge:latest |
| Bots | 9092-9111 | agentvoiceresponse/avr-core |

## Testing

### Test with Softphone
1. Configure softphone with testphone credentials:
   - Server: your-server-ip:5060
   - Username: testphone
   - Password: ${TESTPHONE_SIP_PASSWORD}
2. Dial extension 9092-9111 to connect to a bot

### Test Outbound Call
```bash
asterisk -rx "channel originate PJSIP/+1NXXNXXXXXX@signalwire extension 9092@audiosocket-dial"
```

## Troubleshooting

### Check SIP Registration
```bash
asterisk -rx "pjsip show registrations"
```

### Check Bot Status
```bash
docker ps --filter "name=avr-bot"
```

### View Call Logs
```bash
asterisk -rx "core show channels"
```

## Key Files from EXODUS_BACKUP

Location: `/home/ubuntu/Documents/EXODUS_BACKUP_20251117_163623/`

| File | Purpose |
|------|---------|
| `02_AVR_Platform/WORKING_CONFIGS_BACKUP/docker-compose-avr-bots_WORKING.yml` | 20-bot docker stack |
| `02_AVR_Platform/custom-providers/avr-llm-groq/` | Groq LLM service |
| `02_AVR_Platform/custom-providers/avr-tts-edge/` | Edge TTS service |
| `01_Core_System/dialer_orchestrator.py` | Predictive dialer |
| `01_Core_System/avr_bot_pool_manager.py` | Bot pool manager |
| `03_Asterisk_Config/conf/` | Original Asterisk configs |

## Summary

This setup eliminates the $0.004/min SignalWire media streaming fee by:
1. Using Asterisk as the SIP gateway
2. Routing audio via AudioSocket directly to bot containers
3. Keeping all audio processing local (no cloud media streaming)

When you're ready to save even more, switch from SignalWire ($0.010/min) to BulkVS ($0.004/min) for a total cost of just $0.004/min + Deepgram STT.
