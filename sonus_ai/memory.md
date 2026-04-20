# Sonus AI Project Memory

## Last Updated: 2025-12-30

---

## 🚀 QUICK SERVER REFERENCE

| Domain | Server Type | IP | Access | Purpose |
|--------|------------|-----|---------|----------|
| **ringai.us** | IONOS Shared Hosting | 74.208.236.185 | SFTP: a2316665@access-5019121259.webspace-host.com | Main website, pitch deck |
| **api.ringai.us** | IONOS VPS | 74.208.155.38 | SSH: root@74.208.155.38 | Voice bot API backend |
| **dialer.ringai.us** | AWS EC2 | 3.151.198.109 | SSH: keypair.pem | Dialer app, pitch deck |
| **sonus-ai.ringai.us** | AWS EC2 | 3.151.198.109 | SSH: keypair.pem | Sonus AI website |
| **capclover.com** | IONOS Shared | 74.208.236.185 | Same as ringai.us | SEO site |

---

## IONOS Webhosting (Shared Hosting) - MAIN RINGAI.US WEBSITE

### SFTP Credentials
- **Host:** access-5019121259.webspace-host.com
- **User:** a2316665
- **Password:** ${SFTP_PASSWORD}
- **Port:** 22
- **Protocol:** SFTP
- **IP:** 74.208.236.185
- **Server Type:** Apache (IONOS Shared Hosting)

### Domains Hosted Here
- **ringai.us** (main website) - Web Root: `/`
- **capclover.com** - Web Root: `/capclover/`

### Directory Structure
```
/ (root)
├── index.html (ringai.us homepage)
├── pitchdeck/ (Ring AI pitch deck - added 2025-12-30)
│   └── index.html
├── capclover/ (CapClover SEO site)
├── logo.png
├── logo3.png
└── ringai-logo.png
```

### Live URLs
- https://ringai.us - Main website
- https://ringai.us/pitchdeck - Pitch deck presentation
- https://capclover.com - SEO site

### Sitemap Structure (Sitemap Index)

**Main Sitemap Index:** https://capclover.com/sitemap.xml

Points to:
| Sitemap | URL | Pages |
|---------|-----|-------|
| Main | https://capclover.com/sitemap-main.xml | 1 (homepage) |
| Clover POS Help | https://capclover.com/help/sitemap.xml | ~800+ |
| Clover Capital Funding | https://capclover.com/funding/sitemap.xml | 2,202 |

**Total indexed pages:** ~3,000+

### SEO Pages Generated

#### 1. Clover POS Help Pages (/help/)
- **Location:** https://capclover.com/help/
- **Purpose:** Capture frustrated Clover POS customers
- **Pages:** ~800+

#### 2. Clover Capital Funding Pages (/funding/) - NEW
- **Location:** https://capclover.com/funding/
- **Hub Page:** https://capclover.com/funding/
- **Sitemap:** https://capclover.com/funding/sitemap.xml
- **Pages:** 2,201 HTML pages
- **Purpose:** Capture frustrated Clover Capital customers seeking alternatives

**Page Categories:**
- Support Issues (clover-capital-customer-service, etc.)
- Funding Problems (denied, rejected, application issues)
- Fee Complaints (billing errors, hidden fees)
- Cancellation Help (how to cancel, exit strategies)
- Competitor Comparisons (vs OnDeck, Kabbage, BlueVine, etc.)
- City-Specific (100 major US cities)
- State-Specific (all 50 states)
- Industry-Specific (40 industries: restaurant, salon, auto repair, etc.)
- Loan Amounts ($5K, $10K, $25K, $50K, $100K, $250K, $500K)

**Local Files:**
- Templates: `/cloverseo/templates/clover_capital_template.html`
- Keywords: `/cloverseo/data/clover_capital_keywords.json`
- Generator: `/cloverseo/scripts/generate_clover_capital_expanded.py`
- Generated Pages: `/cloverseo/clover_capital_pages/`
- Sitemap: `/cloverseo/clover_capital_sitemap.xml`
- Hub Page: `/cloverseo/clover_capital_index.html`

### Internal Links Added
- **Navigation:** "Help Center" link added to main nav pointing to /funding/
- **Footer:** "Help Center" and "Clover POS Help" links added to Resources section

### Phone Number (CTA)
- **(971) 408-0163** - Used across all SEO pages

---

## Session Log: 2025-12-21

### Completed Tasks:
1. Verified 2,201 Clover Capital SEO pages exist locally
2. Uploaded all 2,201 pages to server (was missing 358)
3. Created sitemap index combining all sitemaps
4. Updated /funding/sitemap.xml with all 2,202 URLs
5. Added internal links from homepage to /funding/ and /help/
6. Uploaded updated homepage

### Next Steps:
1. Submit sitemap to Google Search Console (https://capclover.com/sitemap.xml)
2. Monitor indexing progress
3. Consider adding more keyword variations if needed

---

## AWS EC2 Server - DIALER & SONUS-AI SUBDOMAINS

### Server Details
- **Host/IP:** 3.151.198.109
- **User:** ubuntu
- **SSH Key:** `/home/ubuntu/Desktop/sonus/sonus_ai/keypair.pem`
- **Port:** 22
- **Protocol:** SSH with key
- **Server Type:** Nginx/Ubuntu
- **Project Path:** `~/ringai/sonus_ai/`

### Domains Hosted Here
- **dialer.ringai.us** - Dialer application
  - Web Root: `/var/www/html`
  - Pitch deck: https://dialer.ringai.us/pitchdeck
- **sonus-ai.ringai.us** - Sonus AI website
  - Web Root: `/home/ubuntu/sonus_ai_site`
  - Legal page: https://sonus-ai.ringai.us/legal.html

### Services Running
- Nginx (web server)
- Asterisk (VoIP/SIP)
- Docker containers (Edge TTS, etc.)
- Dialer API (port 8080)
- Streamlit UI (port 8501)

---

## VoIP Studio SIP Integration (2025-12-22)

### Credentials
- **SIP Server:** amn.sip.ssl7.net
- **Username:** 410158
- **Password:** ${VOIPSTUDIO_SIP_PASSWORD} (REVOKED - see SECURITY_ROTATION.md)
- **Caller ID:** +1 305 602 4475
- **API Key:** ${VOIPSTUDIO_API_KEY} (REVOKED - see SECURITY_ROTATION.md)

### AWS Server
- **IP:** 3.151.198.109
- **SSH Key:** `/home/ubuntu/Desktop/sonus/sonus_ai/keypair.pem`
- **Project Path:** `~/ringai/sonus_ai/`

### Local Server
- **Asterisk:** Running on localhost
- **AMI:** admin/${ASTERISK_AMI_PASSWORD} on port 5038
- **VoIP Studio Registration:** WORKING (Registered)

### Files Updated
- `core/asterisk_ami.py` - AMI client for call origination via CLI
- `core/voipstudio_manager.py` - VoIP Studio REST API manager
- `core/dialer.py` - Updated to use Asterisk/VoIP Studio
- `pages/3_Leads.py` - Manual calls via Asterisk AMI
- `pages/7_Agents.py` - Test calls via Asterisk AMI
- `utils/config.py` - Added VoIP Studio config vars
- `asterisk/conf/pjsip.conf` - Fixed with unique section names
- `avr-providers/avr-tts-deepgram/` - Deepgram TTS with volume boost
- `avr-providers/avr-tts-edge/` - Edge TTS with Ava Multilingual

### TTS Configuration (Updated 2025-12-28)
- **Provider:** Edge TTS (Free Microsoft Voices)
- **Voice:** en-US-AvaNeural (Ava - Natural American English)
- **Encoding:** linear16 @ 8kHz
- **Rate:** +10%
- **Pitch:** +0Hz
- **Container:** avr-tts-edge running on port 6011
- **Note:** Using regular Ava (not Multilingual) for clean American accent

### Pending
- AWS Security Group needs UDP 5060 and 10000-20000 allowed for SIP/RTP
- AWS VoIP Studio registration not working (firewall issue)

---

## Session Log: 2025-12-23 - Major Refactor Based on Grok Analysis

### Grok Triple Analysis
Spawned 3 Grok instances to analyze codebase from different perspectives:
- **Grok 1 (Backend):** Found race conditions, TCPA fail-open, missing auth
- **Grok 2 (UI/UX):** Found state management bugs, no bulk actions, accessibility gaps
- **Grok 3 (Architecture):** Found scalability limits, no persistence, no monitoring

### Phase 1: Initial 18 Fixes (Commit: cc09ea4e)

**CRITICAL Fixes:**
1. TCPA Compliance - Changed from fail-open to fail-closed (DNC/timezone block on error)
2. Webhook Security - Added HMAC-SHA256 validation + rate limiting
3. Deadlock Prevention - Added timeouts to all async awaits (5s default)
4. Input Validation - Phone/CallerID sanitization (blacklist approach)

**SCALABILITY Fixes:**
5. Removed 20 bot hard limit - Now configurable via MAX_BOTS env (default 100, max 1000)
6. Prometheus Metrics - Added /metrics endpoint with call/compliance stats
7. Connection Pooling - httpx with 100 max connections
8. Lead Cooldown - Delayed queue with proper timestamp handling

**RELIABILITY Fixes:**
9. Background Task Recovery - Auto-restart on crash with backoff
10. Compliance Metrics - Track DNC blocks, timezone violations
11. Telephony Abstraction - TelephonyProvider base class for Asterisk/SignalWire
12. Docker Resource Limits - CPU/memory limits, health checks

**UI/UX Fixes:**
13. Bulk Actions - Select/start/pause/stop/delete multiple campaigns
14. Mobile Responsive - CSS media queries, 44px touch targets
15. Error Messages - Specific codes (ERR_*), suggestions, logging
16. Accessibility - ARIA labels, WCAG AA colors
17. Duplicate Name Check - Campaigns can't have same name
18. AWS Sync Script - scripts/sync_to_aws.sh

### Phase 2: Post-Refactor Grok Analysis
Ran 3 more Groks to verify fixes and find remaining issues:
- Critical issues reduced by 50% (4 → 2)
- Total issues: 16 → 15

**Remaining Issues Identified:**
1. No API Authentication (anyone can call endpoints)
2. Blacklist validation should be whitelist
3. In-memory state lost on crash (need Redis)
4. No circuit breaker for external calls
5. No unit tests

### Phase 3: 5 Additional Fixes (Commit: cead3b9c)

1. **API Authentication**
   - Bearer token + X-API-Key header support
   - All /dialer/* endpoints protected
   - /health and /metrics unprotected
   - API_TOKEN env var (auto-generates if not set)

2. **Whitelist Validation**
   - Changed from BLACKLIST to strict WHITELIST regex
   - Phone: `^\+?[0-9]{10,15}$`
   - Extension: `^[a-zA-Z0-9_-]{1,32}$`
   - Context: `^[a-zA-Z0-9_-]{1,64}$`
   - REJECTS invalid input (doesn't sanitize)

3. **Redis Persistence**
   - New file: `utils/redis_client.py`
   - Persists call_frequency (24hr TTL) and leads_in_progress
   - REDIS_ENABLED env var (default: false)
   - Graceful fallback to in-memory

4. **Circuit Breaker**
   - CircuitBreaker class with CLOSED/OPEN/HALF_OPEN states
   - Opens after 5 failures, recovers after 30s
   - Applied to: originate_call, hangup, db_sync
   - Exponential backoff: 1s, 2s, 4s, 8s... max 30s

5. **Unit Tests**
   - Created tests/ directory with pytest
   - test_validation.py: 57 tests (all passing)
   - test_compliance.py: TCPA fail-closed tests
   - test_dialer.py: Campaign/lead/bot tests

### New Environment Variables
| Variable | Default | Description |
|----------|---------|-------------|
| API_TOKEN | auto-generated | API auth token |
| MAX_BOTS | 100 | Max concurrent bots (1-1000) |
| REDIS_ENABLED | false | Enable Redis persistence |
| REDIS_URL | redis://localhost:6379 | Redis connection |
| USE_SIGNALWIRE | false | Use SignalWire vs Asterisk |

### GitHub Commits
1. `cc09ea4e` - Major refactor: TCPA, security, scalability, UX (18 fixes)
2. `cead3b9c` - Auth, whitelist, Redis, circuit breaker, tests (5 fixes)

### AWS Status (as of 2025-12-23)
- **Dialer API:** Running on port 8080 with auth
- **Streamlit UI:** Running on port 8501
- **VoIP Studio:** Registered and working
- **Prometheus:** /metrics endpoint available
- **Tests:** 57 validation tests passing

### Files Changed (Key)
- `api/server.py` - Auth middleware, connection pooling
- `api/webhooks.py` - HMAC validation, rate limiting
- `api/metrics.py` - Prometheus counters/gauges
- `core/dialer.py` - Circuit breaker, compliance metrics, input validation
- `core/asterisk_ami.py` - Whitelist validation
- `core/telephony_base.py` - Abstract provider interface
- `utils/redis_client.py` - Redis persistence (new)
- `utils/styling.py` - Accessibility, mobile CSS
- `pages/2_Campaigns.py` - Bulk actions, error handling
- `pages/3_Leads.py` - Reset to new, better filtering
- `tests/` - Unit test suite (new)
- `scripts/sync_to_aws.sh` - Deployment script (new)
- `docker-compose-avr.yml` - Resource limits, health checks

### To Run Tests
```bash
cd /home/ubuntu/Desktop/sonus/sonus_ai
pytest tests/ -v
```

### To Sync to AWS
```bash
./scripts/sync_to_aws.sh        # Interactive
./scripts/sync_to_aws.sh --dry-run  # Preview only
```

---

## IONOS VPS Server - API.RINGAI.US ONLY

### Server Details
- **Host:** 74.208.155.38
- **User:** root
- **Password:** ${VPS_ROOT_PASSWORD}
- **Port:** 22
- **Protocol:** SSH
- **Server Type:** Nginx/Ubuntu
- **Purpose:** Handles api.ringai.us ONLY (voice bot backend)
- **Web Root:** /var/www/html
- **API Port:** 8081

### SSH Access
```bash
ssh root@74.208.155.38
# or with password:
sshpass -p '${VPS_ROOT_PASSWORD}' ssh root@74.208.155.38
```

### Files Deployed
- **/pitchdeck/** - Pitch deck presentation (updated 2025-12-30)
  - File location: /var/www/html/pitchdeck/index.html
  - Note: This IONOS VPS only serves api.ringai.us
  - Main ringai.us is on different server (74.208.236.185 - Apache)
  
### Pitch Deck Locations (2025-12-30)
- **Live at:** https://dialer.ringai.us/pitchdeck ✅
- **AWS Server:** 3.151.198.109 - /var/www/html/pitchdeck.html
- **IONOS VPS:** 74.208.155.38 - /var/www/html/pitchdeck/index.html (not accessible via ringai.us)
- **Main ringai.us:** Hosted at 74.208.236.185 (no access credentials available)

### Restart Voice Bot Command
```bash
sshpass -p '${VPS_ROOT_PASSWORD}' ssh root@74.208.155.38 "fuser -k 8081/tcp; cd /opt/sonus && nohup /opt/sonus/venv/bin/python /opt/sonus/server.py > /tmp/sonus.log 2>&1 &"
```

---

## Session Log: 2025-12-28 - Voice Update to Ava Multilingual

### Voice Configuration Changed
- **Previous:** Deepgram TTS with aura-luna-en voice
- **New:** Microsoft Edge TTS with en-US-AvaMultilingualNeural voice
- **Reason:** Ava Multilingual provides better natural speech synthesis
- **Cost:** FREE (Edge TTS is free vs Deepgram's paid model)

### Technical Details
- **Container:** avr-tts-edge
- **Port:** 6011
- **Docker Image:** avr-tts-edge:latest
- **Environment Variables:**
  - VOICE=en-US-AvaMultilingualNeural
  - RATE=+10%
  - PITCH=+0Hz
  - PORT=6011

### Commands to Manage
```bash
# Check status
docker ps | grep avr-tts-edge

# View logs
docker logs avr-tts-edge

# Test endpoint
curl http://localhost:6011/health

# Restart if needed
docker restart avr-tts-edge
```

### Integration Points
- AVR bots (ports 9092-9111) use this TTS service
- Default voice in `core/avr_config_store.py`
- Agent voice selection in `pages/7_Agents.py`
- Server default in `api/server.py`
- RingAI server in `ringai_server.py`

### AWS Server Status
- Edge TTS running on port 5050 (travisvn/openai-edge-tts)
- Cleaned up 938MB disk space (was 100% full, now 94%)
- Voice configuration will be applied when creating agents through UI
- RingAI.us is operational with the updated configuration

### Important Fix (2025-12-28)
- **Issue:** Edge TTS v7.2.3 had compatibility issues with voices
- **Solution:** Upgraded to edge-tts v7.2.7 which fixed the voice support
- **Voice Choice:** Switched from AvaMultilingualNeural to AvaNeural
  - AvaMultilingualNeural: Has accent when speaking English (optimized for language switching)
  - AvaNeural: Clean, natural American English accent (better for English-only calls)
- **Verified:** Regular Ava voice sounds natural without accent
