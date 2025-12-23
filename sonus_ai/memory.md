# Sonus AI Project Memory

## Last Updated: 2025-12-21

---

## CapClover SEO Project

### SFTP Credentials
- **Host:** access-5019121259.webspace-host.com
- **User:** a2316665
- **Password:** 524420jG$$$$
- **Domain:** capclover.com
- **Web Root:** /capclover/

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

## VoIP Studio SIP Integration (2025-12-22)

### Credentials
- **SIP Server:** amn.sip.ssl7.net
- **Username:** 410158
- **Password:** 3r3!JeUa
- **Caller ID:** +1 305 602 4475
- **API Key:** 2411977339962918d039d99b4392512d8831f030

### AWS Server
- **IP:** 3.151.198.109
- **SSH Key:** `/home/ubuntu/Desktop/sonus/sonus_ai/keypair.pem`
- **Project Path:** `~/ringai/sonus_ai/`

### Local Server
- **Asterisk:** Running on localhost
- **AMI:** admin/admin123 on port 5038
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

### TTS Configuration
- **Provider:** Deepgram
- **Voice:** aura-luna-en
- **Encoding:** linear16 @ 8kHz
- **Volume Boost:** 1.8x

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
