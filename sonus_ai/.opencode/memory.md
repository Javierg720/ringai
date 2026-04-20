# Sonus AI Project Memory

## Amazon Connect Instance Details (Added Dec 29, 2025)

### Instance Information
- **Instance ARN:** arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501
- **Instance ID:** 7a962bab-e31d-4563-97b2-90e116e7c501
- **Region:** us-west-2 (Oregon)
- **Access URL:** https://my-dialer.my.connect.aws
- **Directory:** my-dialer
- **AWS Account ID:** 275044119689

### AWS Console Login Credentials (SECURE!)
- **Console URL:** https://275044119689.signin.aws.amazon.com/console
- **Username:** connectcredentials
- **Password:** ${AWS_CONSOLE_PASSWORD} (REVOKED - see SECURITY_ROTATION.md)
- **Account ID:** 275044119689

### AWS API Credentials (CREATED Dec 29, 2025)
- **AWS Access Key ID:** ${AWS_ACCESS_KEY_ID} (REVOKED - see SECURITY_ROTATION.md)
- **AWS Secret Access Key:** ${AWS_SECRET_ACCESS_KEY} (REVOKED - see SECURITY_ROTATION.md)
- **Status:** ✅ Active and configured
- **User ARN:** arn:aws:iam::275044119689:user/connectcredentials

### Amazon Connect Resources
- **Instance Status:** ACTIVE ✅
- **Inbound Calls:** Enabled
- **Outbound Calls:** Enabled
- **Phone Number (Pending):** +1 (786) 446-9359 (Miami, FL)
- **Phone Number ID:** 8e4061c4-ebd7-48f8-9350-fa03e327cb7b
- **Quota Request:** Case ID 176703329000587 (CASE_OPENED)
- **Contact Flows:** 10+ default flows available
- **Default Queue:** BasicQueue (ef425131-3aff-433d-842a-af4a3ff2b205)
- **Contact Flow ID:** 45c7cfd5-9923-4594-aefa-da835ce446d1

### Setup Files Created
- `/home/ubuntu/Desktop/sonus/sonus_ai/core/amazon_connect.py` - Amazon Connect provider implementation
- `/home/ubuntu/Desktop/sonus/sonus_ai/.env.amazon_connect` - Environment configuration template
- `/home/ubuntu/Desktop/sonus/sonus_ai/setup_amazon_connect.py` - Setup and testing script

### Quick Setup Commands
```bash
# 1. Configure AWS credentials (after creating in IAM)
aws configure
# Enter Access Key ID
# Enter Secret Access Key  
# Enter Region: us-west-2
# Enter Output: json

# 2. Test Amazon Connect connection
cd /home/ubuntu/Desktop/sonus/sonus_ai
python setup_amazon_connect.py

# 3. Activate Amazon Connect as telephony provider
cp .env.amazon_connect .env
# Edit .env and add your AWS credentials
```

### Amazon Connect CLI Commands
```bash
# List instances
aws connect list-instances --region us-west-2

# Describe instance
aws connect describe-instance --instance-id 7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2

# List phone numbers
aws connect list-phone-numbers-v2 --target-arn arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2

# List contact flows
aws connect list-contact-flows --instance-id 7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2

# List queues
aws connect list-queues --instance-id 7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2
```

### Integration Status
- [x] Created Amazon Connect provider module
- [x] Added to telephony provider types
- [x] Created environment configuration
- [x] Created setup script
- [ ] AWS credentials need to be created in IAM
- [ ] Phone number needs to be claimed in Amazon Connect
- [ ] Contact flow needs to be created for outbound calls
- [ ] Testing connection with actual credentials

---

## IONOS Webspace (capclover.com)

### SFTP Connection Details
- **Host:** access-5019121259.webspace-host.com
- **Port:** 22
- **Protocol:** SFTP
- **Username:** a2316665
- **Password:** ${SFTP_PASSWORD} (REVOKED - see SECURITY_ROTATION.md)
- **Domain:** capclover.com

### SFTP Command
```bash
sshpass -p "$SFTP_PASSWORD" sftp -oPort=22 a2316665@access-5019121259.webspace-host.com
```

---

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

---

## CloverSEO - Programmatic SEO Strategy (Dec 11, 2025)

### Strategy Overview
**Goal:** Capture frustrated Clover POS users searching for support/fixes and convert them to CapClover leads via phone calls.

**Approach:** "Frustrated Customer Acquisition" - intercept high-intent searches with helpful content, then pivot to CapClover as the solution.

### Target Keywords (5 Categories)
1. **Support Frustrations** - "clover customer service number", "clover support complaints", "how to talk to a person at clover"
2. **Hardware Failures** - Device issues for Clover Mini, Flex, Station, Go (frozen, not powering on, errors)
3. **Error Codes** - 400, 401, 402, 500, 502, 503 series errors + device-specific codes
4. **Billing & Fees** - "clover hidden fees", "cancel clover contract", "clover early termination fee"
5. **Outages** - "clover down today", "clover outage", "is clover down right now"

### Phone Number Strategy
- Using **(971) 408-0163** - NOT a 1-800 number
- Positioned as "your assigned rep's direct line" to explain non-toll-free number
- Messaging: "Skip the call center - reach your dedicated rep directly"

### Page Structure
Each page includes:
- Sticky click-to-call header
- Empathy opener acknowledging frustration
- 5-step troubleshooting guide (context-aware based on keyword)
- Clover vs CapClover comparison table
- FAQ section with Schema.org structured data
- Related pages linking
- Floating mobile call button with pulse animation
- Legal disclaimer

### Files & Locations
```
cloverseo/
├── data/keywords.json        # Keyword database (5 categories + geo modifiers)
├── templates/page_template.html  # HTML template with placeholders
├── scripts/generate_pages.py     # Python generator script
├── pages/                        # Generated HTML pages
├── index.html                    # Hub page listing all articles
└── sitemap.xml                   # For Google Search Console
```

### Live URLs
- **Help Hub:** https://capclover.com/help/
- **Sitemap:** https://capclover.com/help/sitemap.xml
- **Sample Page:** https://capclover.com/help/pages/clover-customer-service-number.html

### Generation Stats (Initial Batch)
- **285 pages** generated from base keywords
- Categories: Support (30), Hardware (160+), Error Codes (45), Billing (30), Outages (10)

### Scaling Plan
- Geo-targeted pages: 50 major cities × keywords = 5,000+ pages
- State-targeted pages: 50 states × keywords = 5,000+ pages
- Long-tail variations: "fix", "help", "resolve", "troubleshoot", "repair" prefixes
- **Target: 100,000+ pages**

### Upload Process
```bash
# SFTP upload command
sshpass -p '${SFTP_PASSWORD}' sftp -oPort=22 a2316665@access-5019121259.webspace-host.com
cd capclover/help
put index.html
put sitemap.xml
cd pages
put /home/ubuntu/Desktop/sonus/sonus_ai/cloverseo/pages/*
```

### SEO Checklist
- [x] Generated 285 initial pages
- [x] Created sitemap.xml
- [x] Uploaded to IONOS (capclover.com/help/)
- [ ] Submit sitemap to Google Search Console
- [ ] Add internal links from main capclover.com
- [ ] Monitor indexing progress
- [ ] Scale to geo-targeted pages

---

## Dec 13, 2025 - Asterisk AudioSocket Setup (COST REDUCTION)

### What Was Built
Deployed the Asterisk + AudioSocket system from EXODUS_BACKUP to AWS. This eliminates SignalWire's media streaming fee ($0.004/min).

### Cost Comparison
| Setup | Per Minute | Monthly @ 10k min |
|-------|------------|-------------------|
| **Old (SignalWire WebSocket)** | $0.014 | $140 |
| **New (Asterisk + SignalWire SIP)** | $0.010 | $100 |
| **Future (Asterisk + BulkVS)** | $0.004 | $40 |

### Architecture
```
SignalWire SIP ($0.010/min) → Asterisk → AudioSocket → AVR Bot Pool
                                              ↓
                           ┌─────────────────┼─────────────────┐
                           │                 │                 │
                       Deepgram ASR      Groq LLM        Edge TTS
                       (~$0.004/min)      (FREE)          (FREE)
```

### SignalWire SIP Credentials
- **Username:** endpoint1
- **Domain:** jmglobal-599bc7567cb9.sip.signalwire.com
- **Password:** ${SIGNALWIRE_SIP_PASSWORD} (REVOKED - see SECURITY_ROTATION.md)
- **Full URI:** endpoint1@jmglobal-599bc7567cb9.sip.signalwire.com

### What's Running on AWS (as of Dec 13)
```bash
# Check status
ssh -i keypair.pem ubuntu@3.151.198.109 "sudo docker ps"

# Running containers:
- sonus-asterisk     (Asterisk PBX, SIP registered)
- avr-asr-deepgram   (Deepgram STT)
- avr-llm-groq       (Groq LLM - FREE)
- avr-tts-edge       (Edge TTS - FREE)
- avr-bot-9092       (First AudioSocket bot)
```

### Key Files on AWS
```
/home/ubuntu/ringai/sonus_ai/
├── asterisk/conf/
│   ├── pjsip.conf          # SignalWire SIP trunk config
│   ├── extensions.conf     # Dialplan with AudioSocket routing
│   ├── modules.conf        # Asterisk modules
│   └── manager.conf        # AMI config
├── avr-providers/
│   ├── avr-llm-groq/       # Custom Groq LLM container
│   └── avr-tts-edge/       # Custom Edge TTS container
└── docker-compose-avr.yml  # Full 20-bot stack
```

### Commands to Manage

```bash
# SSH to AWS
ssh -i /home/ubuntu/Desktop/sonus/sonus_ai/keypair.pem ubuntu@3.151.198.109

# Check Asterisk SIP registration
sudo docker exec sonus-asterisk asterisk -rx 'pjsip show registrations'

# Check running containers
sudo docker ps

# Make a test call (requires SignalWire credits)
sudo docker exec sonus-asterisk asterisk -rx "channel originate PJSIP/+1PHONENUMBER@signalwire extension 9092@audiosocket-dial"

# Start more bots (9093-9111)
sudo docker run -d --name avr-bot-9093 --network avr-net --restart always \
  -e PORT=9093 \
  -e ASR_URL=http://avr-asr-deepgram:6010/speech-to-text-stream \
  -e LLM_URL=http://avr-llm-groq:6002/prompt-stream \
  -e TTS_URL=http://avr-tts-edge:6011/text-to-speech-stream \
  -p 9093:9093 \
  agentvoiceresponse/avr-core:latest

# View bot logs
sudo docker logs avr-bot-9092 --tail 50
```

### To Test (When SignalWire has credits)
```bash
# Originate call to your phone
sudo docker exec sonus-asterisk asterisk -rx "channel originate PJSIP/+19548924098@signalwire extension 9092@audiosocket-dial"
```

### Switching to BulkVS (Future - saves 60%)
1. Sign up at bulkvs.com
2. Get SIP credentials
3. Edit `/home/ubuntu/ringai/sonus_ai/asterisk/conf/pjsip.conf`
4. Uncomment BulkVS section, add credentials
5. Restart Asterisk: `sudo docker restart sonus-asterisk`

### EXODUS_BACKUP Location
All original working configs from: `/home/ubuntu/Documents/EXODUS_BACKUP_20251117_163623/`
- `01_Core_System/dialer_orchestrator.py` - Predictive dialer
- `02_AVR_Platform/WORKING_CONFIGS_BACKUP/docker-compose-avr-bots_WORKING.yml` - Full 20-bot stack
- `03_Asterisk_Config/conf/` - Original Asterisk configs

### Next Steps
- [ ] Add SignalWire credits to test calls
- [ ] Start remaining bots (9093-9111) 
- [ ] Switch to BulkVS for 60% cost savings
- [ ] Integrate dialer_orchestrator.py for predictive dialing

---

## Dec 17, 2025 - Rebranding & Updates Session

### Rebranding: Sonus AI → ringai
Changed all branding from "Sonus AI" to "ringai" (lowercase, one word) across:
- Pitch deck at `/var/www/html/pitchdeck.html`
- Webphone at `/home/ubuntu/sonus_ai/static/webphone.html`
- Dashboard styling at `/opt/dialer/utils/styling.py`
- All Python files in `/opt/dialer/`

### Logo Updates
- Set `logo3.png` as the main logo (uploaded from local desktop)
- Location on server: `/opt/dialer/assets/logo3.png`
- Also copied to `/var/www/html/logo3.png` for pitch deck

### ringai.us Landing Page Updates
- Changed pricing from 10¢ to **15¢/min**
- Removed "80% cheaper" messaging
- Updated tagline to: "15¢/min all-in — We Build Your AI Phone Agent"
- Updated subtitle to: "We build it FOR you. No DIY platforms. Just results."
- Added **popup contact form** that submits to `javier@ringai.us` via FormSubmit.co
- "Get Started" button now opens the contact form modal

### ringai.us Voice Bot Updates (IONOS VPS: 74.208.155.38)
The "Try Me" button connects to a voice bot at `api.ringai.us` running on IONOS VPS.

**VPS Credentials:**
- Host: 74.208.155.38
- User: root
- Password: ${VPS_ROOT_PASSWORD} (REVOKED - see SECURITY_ROTATION.md)

**Bot Configuration:**
- Server file: `/opt/sonus/server.py`
- Running on port 8081 (nginx proxies from api.ringai.us)
- Uses Gemini LLM (gemini-2.0-flash-exp)
- Agent name: Ava

**Updated Greeting:**
"Hey there! Looking for a better outbound calling solution? Ring AI will build your own customized AI agent specifically designed for your needs. What kind of business are you in?"

**Updated Closing:**
"If you're interested, just click the Get Started button to get in touch with a team member. They'll help you get set up with your own custom AI agent."

**Bot Fixes Applied:**
1. Echo fix - stops recognition while bot speaks
2. Debouncing - 800ms delay to batch user messages
3. Audio clicking fix - trimmed silence from TTS using pydub with fade in/out
4. Single audio chunk - sends entire response as one audio file to avoid MP3 boundary clicks

**Restart Bot Command:**
```bash
sshpass -p '${VPS_ROOT_PASSWORD}' ssh root@74.208.155.38 "fuser -k 8081/tcp; cd /opt/sonus && nohup /opt/sonus/venv/bin/python /opt/sonus/server.py > /tmp/sonus.log 2>&1 &"
```

### Pitch Deck PDF
- Generated widescreen PDF at 1920x1080 using Puppeteer
- Server location: `/var/www/html/ringai_pitchdeck.pdf`
- Nginx route: `https://dialer.ringai.us/ringai_pitchdeck.pdf`
- Also downloaded to local: `/home/ubuntu/Desktop/ringai_pitchdeck.pdf`

### Nginx Updates on AWS (dialer.ringai.us)
Added/updated routes:
- `/static/jssip.min.js` → `/opt/dialer/static/jssip.min.js`
- `/static/jssip.js` → `/opt/dialer/static/jssip.js`
- `/logo3.png` → `/var/www/html/logo3.png`
- `/ringai_pitchdeck.pdf` → `/var/www/html/ringai_pitchdeck.pdf`

### AVR Bot Fix (AWS)
Recreated `avr-bot-9092` with correct service URLs:
```bash
sudo docker run -d --name avr-bot-9092 \
  --network avr-net \
  -p 9092:9092 \
  -e PORT=9092 \
  -e ASR_URL=http://host.docker.internal:6010/speech-to-text-stream \
  -e LLM_URL=http://host.docker.internal:6003/prompt-stream \
  -e TTS_URL=http://avr-tts-deepgram:6012/text-to-speech-stream \
  --add-host=host.docker.internal:host-gateway \
  agentvoiceresponse/avr-core:latest
```

### Webphone Endpoint Fix (AWS)
Added `webphone` PJSIP endpoint to Asterisk:
```
[webphone]
type=endpoint
context=audiosocket-dial
webrtc=yes
auth=webphone-auth
aors=webphone

[webphone-auth]
type=auth
username=webphone
password=${WEBPHONE_SIP_PASSWORD}
```

### Deleted Old PDF
Removed `/var/www/html/pitchdeck.pdf` (had old Sonus AI branding)

### Pending Items
- [ ] Create LinkedIn company page for Ring AI (must be done manually)
  - Name: Ring AI
  - Logo: logo3.png
  - Location: Miami, FL
  - Industry: Technology/Software
  - Company size: 2-10 employees
  - Founded: 2024
  - Description: "AI phone agents that actually work. We build custom AI voice assistants for businesses - 24/7 coverage, appointment booking, lead qualification. $0.15/min all-in."

