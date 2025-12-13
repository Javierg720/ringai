# Session Notes: Asterisk AudioSocket Setup for Cost Reduction

**Date**: December 13, 2025

## Summary

Discovered that you already have a complete Asterisk + AudioSocket bot system built in `EXODUS_BACKUP_20251117_163623`. This system eliminates SignalWire's media streaming fees and can reduce costs by up to 71%.

## Key Discovery

The EXODUS_BACKUP contains a **fully working** 20-bot voice AI system using:
- **Asterisk** for SIP handling
- **AudioSocket** for direct audio streaming to bots
- **AVR (Agent Voice Response)** Docker containers for the AI pipeline

## Cost Savings

| Configuration | Per Minute | Monthly (10k min) |
|---------------|------------|-------------------|
| Current (SignalWire WebSocket) | $0.014 | $140 |
| Asterisk + SignalWire SIP | $0.010 | $100 |
| Asterisk + BulkVS SIP | $0.004 | $40 |

## Files Created This Session

### New Asterisk Configs (in sonus_ai/asterisk/conf/)

1. **pjsip.conf** - SIP trunk configuration
   - SignalWire trunk (active)
   - BulkVS trunk (commented, ready to swap)
   - Test softphone endpoint
   - Supervisor monitoring endpoint

2. **extensions.conf** - Dialplan
   - AudioSocket routing for 20 bots (ports 9092-9111)
   - Call recording with MixMonitor
   - Supervisor monitoring (spy/whisper/barge)
   - Inbound/outbound routing

3. **ASTERISK_SETUP_GUIDE.md** - Complete deployment guide

## Existing Files in EXODUS_BACKUP

Location: `/home/ubuntu/Documents/EXODUS_BACKUP_20251117_163623/`

### Docker/Bot Infrastructure
- `02_AVR_Platform/WORKING_CONFIGS_BACKUP/docker-compose-avr-bots_WORKING.yml`
  - 20 AVR bot containers (ports 9092-9111)
  - Deepgram ASR service
  - Groq LLM service (FREE)
  - Edge TTS service (FREE)

### Custom Providers
- `02_AVR_Platform/custom-providers/avr-llm-groq/` - Groq LLM wrapper
- `02_AVR_Platform/custom-providers/avr-tts-edge/` - Edge TTS wrapper
- `02_AVR_Platform/custom-providers/avr-asr-deepgram-denoised/` - Deepgram with noise reduction

### Dialer System
- `01_Core_System/dialer_orchestrator.py` - Predictive dialing engine
- `01_Core_System/avr_bot_pool_manager.py` - Bot pool management
- `01_Core_System/dialer_db_async.py` - Database operations
- `01_Core_System/tcpa_compliance.py` - TCPA compliance checking

### Asterisk Configs (Original)
- `03_Asterisk_Config/conf/extensions.conf`
- `03_Asterisk_Config/conf/pjsip.conf`

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    SIP Trunk Provider                        │
│         SignalWire ($0.010/min) or BulkVS ($0.004/min)      │
└─────────────────────────┬───────────────────────────────────┘
                          │ SIP/RTP
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                      Asterisk PBX                           │
│  - PJSIP endpoints for trunks                               │
│  - AudioSocket() dialplan app                               │
│  - MixMonitor for call recording                            │
└─────────────────────────┬───────────────────────────────────┘
                          │ AudioSocket (TCP)
                          ▼
┌─────────────────────────────────────────────────────────────┐
│               AVR Bot Pool (Docker)                         │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐                     │
│  │Bot 9092 │  │Bot 9093 │  │  ...    │  (20 total)         │
│  └────┬────┘  └────┬────┘  └────┬────┘                     │
│       │            │            │                           │
│       └────────────┴────────────┘                           │
│                    │                                        │
│  ┌─────────────────┼─────────────────┐                     │
│  │                 ▼                 │                      │
│  │  ┌───────────────────────────┐   │                      │
│  │  │   ASR: Deepgram Nova-2    │───┼──► $0.004/min        │
│  │  └───────────────────────────┘   │                      │
│  │                 │                 │                      │
│  │                 ▼                 │                      │
│  │  ┌───────────────────────────┐   │                      │
│  │  │   LLM: Groq Llama-3.3     │───┼──► FREE              │
│  │  └───────────────────────────┘   │                      │
│  │                 │                 │                      │
│  │                 ▼                 │                      │
│  │  ┌───────────────────────────┐   │                      │
│  │  │   TTS: Edge TTS (Ava)     │───┼──► FREE              │
│  │  └───────────────────────────┘   │                      │
│  └───────────────────────────────────┘                     │
└─────────────────────────────────────────────────────────────┘
```

## Next Steps to Deploy

### 1. Configure SignalWire SIP Endpoint
```
1. Login to jmglobal.signalwire.com
2. Go to SIP → Create SIP Endpoint
3. Username: sonus-dialer
4. Password: (create secure password)
5. Update asterisk/conf/pjsip.conf with password
```

### 2. Start Asterisk
```bash
docker run -d --name asterisk --network host \
  -v /home/ubuntu/Desktop/sonus/sonus_ai/asterisk/conf:/etc/asterisk \
  mlan/asterisk
```

### 3. Build Custom Provider Images
```bash
cd /home/ubuntu/Documents/EXODUS_BACKUP_20251117_163623/02_AVR_Platform/custom-providers
docker build -t avr-llm-groq:latest ./avr-llm-groq
docker build -t avr-tts-edge:latest ./avr-tts-edge
```

### 4. Start Bot Pool
```bash
cd /home/ubuntu/Documents/EXODUS_BACKUP_20251117_163623/02_AVR_Platform/WORKING_CONFIGS_BACKUP
docker-compose -f docker-compose-avr-bots_WORKING.yml up -d
```

### 5. Start Dialer
```bash
cd /home/ubuntu/Documents/EXODUS_BACKUP_20251117_163623/01_Core_System
python dialer_orchestrator.py
```

## Switching to BulkVS (Future)

When ready to reduce costs further:

1. Sign up at bulkvs.com
2. Uncomment BulkVS section in `pjsip.conf`
3. Add credentials
4. Change `TRUNK=bulkvs` in `extensions.conf`
5. Update dial string in `dialer_orchestrator.py`

## Key Insights

1. **No Pipecat needed** - You already built a custom pipeline that works
2. **No Daily.co fees** - AudioSocket is free, direct TCP audio streaming
3. **Groq + Edge TTS are FREE** - Only pay for Deepgram STT (~$0.004/min)
4. **BulkVS is cheapest** at $0.004/min outbound (vs SignalWire $0.010/min)
5. **System already production-tested** - Was running 20 concurrent bots

## Questions Answered This Session

1. **Do we need Pipecat?** No, you already have a working pipeline
2. **Do we need Daily.co?** No, Pipecat doesn't require Daily
3. **Can we use BulkVS?** Yes, but it's SIP-only (no WebSocket), so need Asterisk
4. **What about QuestBlue?** Also SIP-only, similar situation
5. **Cheapest path?** Asterisk + BulkVS = $0.004/min total (before STT)
