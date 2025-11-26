# Synergy AI - Master Prompt (Single Source of Truth - November 25, 2025)

**Synergy AI** — the fastest, cheapest, most beautiful AI dialer on Earth — in **exactly 10 Python files** (no more, no less). The entire system must run perfectly on first launch with `streamlit run main.py` after `pip install -r requirements.txt`.

### Non-Negotiable Hard Targets
- End-to-end latency ≤500 ms on Ryzen 5 4600H (CPU-only, real hardware tested)
- 100% real SIP calling via Asterisk 20+ PJSIP + AMI (NO Twilio/mock)
- Maximum 10 Python files total (including pages)
- iOS 18.2 aesthetic (SF Pro, heavy blur, translucent cards, Dynamic Island style, black/dark mode only)
- Zero missing features — implement EVERY item below exactly as written

### Exact File Structure (10 files only)

```
synergy_ai/
├── main.py                   # Streamlit entry point, auth, sidebar router, persistent WebPhone bar
├── pages/
│   ├── 1_Dashboard.py
│   ├── 2_Campaigns.py
│   ├── 3_Leads.py
│   ├── 4_Live_Calls.py
│   ├── 5_Call_History.py
│   ├── 6_DNC.py
│   ├── 7_Agents.py
│   └── 8_Settings.py
├── core/
│   ├── __init__.py           # (empty or exports)
│   ├── dialer.py             # Core engine: bot pool 1-20, ratio dialing 1.0-5.0, campaign scheduler
│   ├── bot.py                # Single Bot class: Groq + Deepgram/Piper + conversation state + interrupt handling
│   ├── sip_manager.py        # Async AMI (asyncari), Originate, ChannelRedirect, ChanSpy for monitoring/takeover
│   ├── voicemail_detector.py # AMD + silence + custom drop message via Piper
│   ├── compliance.py         # Real-time DNC/TCPA scrub (8am-9pm local, opt-out, auto-disposition)
│   └── webphone.py           # jsSIP WebRTC softphone + 1-click test + Listen/Whisper/Takeover
├── utils/
│   ├── auth.py               # Login + secret phrase password change
│   ├── storage.py            # SQLite DB (leads, campaigns, history, agents, DNC)
│   ├── prompts.py            # Default prompts + {{variable}} system
│   └── styling.py            # Full iOS 18.2 CSS (must be pixel-perfect)
└── requirements.txt
```

Count: exactly 10 .py files with code + __init__.py allowed.

### Locked Tech Stack
- Dashboard: Streamlit ≥1.38 (custom CSS for iOS 18.2 look)
- LLM: Groq (llama-3.1-70b-instant primary)
- STT: Deepgram Nova-2 (fallback to Groq Whisper if lower latency)
- TTS: Piper TTS onnxruntime (LibriTTS speaker 0 default, 180-280 ms)
- VoIP: Asterisk 20+ with asyncari for AMI control
- WebPhone: jsSIP 3.10+ (embedded in Streamlit via html component)
- Database: SQLite single file
- No external services except Groq/Deepgram APIs

### Mandatory Features (implement ALL)

1. **Dashboard** → Live metrics (active calls, campaigns, calls today, conversion %), bot pool grid (20 cards with status, duration, uptime), calls/hour chart

2. **Campaigns** → Create/start/pause, assign bots/leads, ratio 1.0-5.0 slider, real-time stats

3. **Leads** → CSV import (auto-column detect), manual add, searchable/sortable table, "Call Now" button per row, attempt tracking

4. **Live Calls** → Real-time table with Bot | Phone | Duration | Transcript scroll | Listen/Whisper/Takeover buttons

5. **Call History** → Searchable, disposition tags, recording playback (if saved), CSV export

6. **DNC List** → CSV import/export, manual add with reason, instant global check before dial

7. **Agents** → Create agent with name, full prompt editor ({{name}}, {{company}} etc.), Piper voice selection, speed/pitch/temperature/interrupt sensitivity, custom VM message, "Test Live (WebPhone)" button on idle bots → 1-click call to browser phone

8. **Settings** → API keys (Groq, Deepgram, AMI host/user/pass), WebPhone extension/secret, reboot system, change password (secret phrase), logout

### WebPhone Integration (jsSIP - Mandatory Exact Implementation)
- Persistent bottom bar on EVERY page (84px height, blur, iOS style)
- Status dot + text + hangup button
- Auto-register to Asterisk PJSIP
- 1-click test from Agents page → originates call to WebPhone + selected bot
- Live Calls page → Listen (Listen In = ChanSpy qB) (Whisper = ChanSpy qwB) (Takeover = hangup bot + bridge human)
- All actions <400 ms

### Performance & Reliability
- Bot pool: 1-20 concurrent asyncio tasks
- Ratio dialing: predictive 1-5 lines per agent
- Voicemail: AMD → play Piper message → hangup
- Auto-disposition via LLM at call end
- Crash auto-restart with dashboard notification
- Real-time updates via st.rerun() every 1s max
- TCPA: time-of-day + DNC + internal opt-out

### styling.py Must Contain Exact iOS 18.2 CSS
Heavy blur, SF Pro Display, translucent cards, black gradient background, rounded corners 20px+, subtle borders, green status dots, red hangup circle, etc. Make it indistinguishable from iOS 18.2 Settings/Control Center.

### requirements.txt (exact)
```
streamlit>=1.38
groq
deepgram-sdk
piper-tts
onnxruntime
asyncari
pandas
sqlite3
python-dotenv
```

You must now build the entire project exactly as specified — no additions, no omissions, no extra files.  
Start by creating the core engine (dialer.py, bot.py, sip_manager.py, webphone.py) → then dashboard pages in order  
Every component must be production-grade, zero-error on first run  
This prompt is complete and final. Begin coding immediately.
