╔══════════════════════════════════════════════════════════════════════╗
║         AMAZON CONNECT CAMPAIGN - QUICK REFERENCE CARD                  ║
╚══════════════════════════════════════════════════════════════════════╝

┌─ CAMPAIGN DETAILS ───────────────────────────────────────────────────┐
│  Name: Amazon Connect Outbound                                      │
│  ID: 2                                                              │
│  Leads: 1,667                                                       │
│  Bots: 3 concurrent                                                 │
│  Ratio: 3.0x (3 lines per agent)                                    │
│  Status: PAUSED (ready to start)                                    │
└──────────────────────────────────────────────────────────────────────┘

┌─ START CAMPAIGN ─────────────────────────────────────────────────────┐
│                                                                      │
│  Via Web UI:                                                         │
│    1. Open http://localhost:8501                                    │
│    2. Go to Campaigns page                                          │
│    3. Click "Start" on "Amazon Connect Outbound"                    │
│                                                                      │
│  Via API:                                                            │
│    curl -X POST http://localhost:8080/campaigns/2/start             │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘

┌─ IMPORTANT LINKS ────────────────────────────────────────────────────┐
│                                                                      │
│  Sonus AI Dashboard:     http://localhost:8501                      │
│  Agent Screen (CCP):      https://my-dialer.my.connect.aws/         │
│                          contact-control-panel                       │
│  Amazon Connect Console: https://my-dialer.my.connect.aws           │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘

┌─ QUOTA STATUS ───────────────────────────────────────────────────────┐
│                                                                      │
│  Status: CASE_OPENED (pending approval)                             │
│  Request: 2 → 10 calls/second                                       │
│  ETA: 1-2 hours (max 24 hours)                                      │
│                                                                      │
│  Check status:                                                      │
│    aws service-quotas get-requested-service-quota-change \          │
│      --request-id 56fc2847b6334e13b870bdca0c9f0759GkqUNKpM \        │
│      --region us-west-2                                             │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘

┌─ RATIO DIALING ─────────────────────────────────────────────────────┐
│                                                                      │
│  Current: 3.0x = 3 lines dialed per available agent                │
│                                                                      │
│  Capacity:                                                           │
│    • 3 bots × 3.0 ratio = 9 concurrent calls                       │
│    • System adjusts based on answer rate                            │
│    • Auto-pauses if abandon rate > 3%                              │
│                                                                      │
│  Adjust ratio:                                                       │
│    sqlite3 data/sonus.db "UPDATE campaigns SET ratio = 2.5 \        │
│      WHERE id = 2;"                                                 │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘

┌─ CALL DISPOSITIONS ─────────────────────────────────────────────────┐
│                                                                      │
│  answered     ✓ Human answered                                      │
│  voicemail    📬 Left voicemail                                     │
│  no_answer    ✖ No answer                                          │
│  busy        📞 Line busy                                          │
│  dnc         🚫 DNC requested                                      │
│  disconnected ❌ Call disconnected                                   │
│  invalid     ❓ Invalid number                                      │
│  completed   ✅ Call completed                                      │
│  converted   💰 Sale/Conversion                                    │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘

┌─ COMMON COMMANDS ───────────────────────────────────────────────────┐
│                                                                      │
│  Start:    curl -X POST http://localhost:8080/campaigns/2/start    │
│  Pause:    curl -X POST http://localhost:8080/campaigns/2/pause    │
│  Stop:     curl -X POST http://localhost:8080/campaigns/2/stop     │
│  Stats:    curl http://localhost:8080/campaigns/2/stats            │
│  Active:   curl http://localhost:8080/calls/active                 │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘

┌─ TROUBLESHOOTING ───────────────────────────────────────────────────┐
│                                                                      │
│  ❌ Calls not going through?                                       │
│     → Check quota approval status (above)                           │
│     → Verify contact flow is published                             │
│     → Check phone number is active                                 │
│                                                                      │
│  ❌ High abandon rate?                                             │
│     → Reduce ratio: UPDATE campaigns SET ratio = 2.0               │
│     → Increase bot count for more capacity                        │
│                                                                      │
│  ❌ Leads not being dialed?                                        │
│     → Check lead status = 'pending'                                │
│     → Verify campaign_id = 2                                       │
│     → Check DNC list doesn't contain numbers                      │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘

┌─ AMAZON CONNECT CONFIG ─────────────────────────────────────────────┐
│                                                                      │
│  Instance ID: 7a962bab-e31d-4563-97b2-90e116e7c501                  │
│  Instance: my-dialer                                               │
│  Phone: +17864469359                                               │
│  Flow: a6dab7b5-569b-4dae-83cb-84742c321f9a                          │
│  Region: us-west-2                                                 │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘

╔══════════════════════════════════════════════════════════════════════╗
║  Ready to start! Await quota approval, then start the campaign.      ║
║  Setup date: 2026-01-01                                              ║
╚══════════════════════════════════════════════════════════════════════╝
