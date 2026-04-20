# Amazon Connect Campaign Setup - Complete Guide

## ✅ Setup Complete

Your Amazon Connect outbound campaign has been configured!

### Campaign Details
- **Name**: Amazon Connect Outbound
- **Campaign ID**: 2
- **Total Leads**: 1,667
- **Bot Count**: 3 concurrent bots
- **Dialing Ratio**: 3.0x (3 lines per agent)
- **Status**: Ready to start (paused)

### Amazon Connect Configuration
- **Instance**: my-dialer (7a962bab-e31d-4563-97b2-90e116e7c501)
- **Phone Number**: +17864469359
- **Contact Flow**: a6dab7b5-569b-4dae-83cb-84742c321f9a
- **Region**: us-west-2

## 🚀 Starting the Campaign

### Option 1: Via Web UI
1. Navigate to: http://localhost:8501
2. Go to **Campaigns** page
3. Find "Amazon Connect Outbound"
4. Click **Start Campaign**

### Option 2: Via API
```bash
curl -X POST http://localhost:8080/campaigns/2/start
```

### Option 3: Via Python Script
```python
import requests
response = requests.post('http://localhost:8080/campaigns/2/start')
print(response.json())
```

## 📊 Ratio Dialing Explained

Your campaign is configured with **3.0x ratio dialing**:
- **Bot Count**: 3 concurrent bots
- **Ratio**: 3.0 lines per agent
- **Maximum Concurrent Calls**: 9 calls at once

This means:
- For every available agent, the system dials 3 numbers
- When an agent becomes free, it immediately gets another call
- Optimizes agent talk time while minimizing abandoned calls

### Adjusting Ratio
- **1.0x - 1.5x**: Predictable, minimal abandoned calls (good for high-touch campaigns)
- **2.0x - 3.0x**: Balanced efficiency (most common)
- **4.0x - 5.0x**: Maximum volume, higher abandon rate (good for large lists)

To change ratio:
```bash
# Update in UI
# Or via database:
sqlite3 data/sonus.db "UPDATE campaigns SET ratio = 2.5 WHERE id = 2;"
```

## 📝 Call Dispositions

All call outcomes are automatically tracked in the `call_dispositions` table:

| Disposition | Description |
|-------------|-------------|
| `answered` | Call was answered by a human |
| `voicemail` | Reached voicemail |
| `no_answer` | No answer after rings |
| `busy` | Line was busy |
| `dnc` | Requested do-not-call |
| `disconnected` | Call disconnected |
| `invalid` | Invalid phone number |
| `completed` | Call completed successfully |
| `converted` | Lead converted/sale made |

### Viewing Disposition Results
```sql
-- Call outcomes by disposition
SELECT disposition, COUNT(*) as count
FROM call_history
WHERE campaign_id = 2
GROUP BY disposition;

-- Recent calls with dispositions
SELECT ch.*, l.name
FROM call_history ch
JOIN leads l ON ch.lead_id = l.id
WHERE ch.campaign_id = 2
ORDER BY ch.created_at DESC
LIMIT 50;
```

## 👤 Agent Screen Access

Monitor and manage calls from the Amazon Connect Contact Control Panel (CCP):

**URL**: https://my-dialer.my.connect.aws/contact-control-panel

### CCP Features:
- See active calls in real-time
- Answer/transfer calls
- View call details and notes
- Monitor agent status
- Listen to calls (if enabled)

### Login Credentials:
- **Agent**: agent001
- Or use AWS root login: `connectcredentials` / `${AWS_CONSOLE_PASSWORD}` (see SECURITY_ROTATION.md)

## 📈 Monitoring Campaign Performance

### Via Web UI
1. Go to http://localhost:8501
2. Navigate to **Campaigns** page
3. View real-time statistics:
   - Total calls made
   - Answered calls
   - Conversion rate
   - Active bots

### Via Database
```sql
-- Campaign statistics
SELECT
    c.name,
    c.status,
    c.bot_count,
    c.ratio,
    c.total_calls,
    c.answered,
    ROUND(c.answered * 100.0 / NULLIF(c.total_calls, 0), 1) as answer_rate
FROM campaigns c
WHERE c.id = 2;

-- Lead status breakdown
SELECT status, COUNT(*) as count
FROM leads
WHERE campaign_id = 2
GROUP BY status;

-- Call history with outcomes
SELECT
    ch.disposition,
    COUNT(*) as count,
    AVG(ch.duration) as avg_duration
FROM call_history ch
WHERE ch.campaign_id = 2
GROUP BY ch.disposition;
```

## ⚠️ Important: Quota Status

**Current Status**: CASE_OPENED
**Request ID**: 56fc2847b6334e13b870bdca0c9f0759GkqUNKpM
**Quota**: Rate of StartOutboundVoiceContact API requests
**Requested**: 2 → 10 requests/second

### Check Quota Status
```bash
aws service-quotas get-requested-service-quota-change \
  --request-id 56fc2847b6334e13b870bdca0c9f0759GkqUNKpM \
  --region us-west-2
```

**Expected Timeline**: 1-2 hours for approval, up to 24 hours maximum

Campaign is configured and ready - outbound calls will work immediately once quota is approved!

## 🔄 Campaign Management Commands

### Start Campaign
```bash
curl -X POST http://localhost:8080/campaigns/2/start
```

### Pause Campaign
```bash
curl -X POST http://localhost:8080/campaigns/2/pause
```

### Stop Campaign
```bash
curl -X POST http://localhost:8080/campaigns/2/stop
```

### Get Campaign Stats
```bash
curl http://localhost:8080/campaigns/2/stats
```

### View Active Calls
```bash
curl http://localhost:8080/calls/active
```

## 📱 Adding More Leads

### Via Web UI
1. Go to http://localhost:8501
2. Navigate to **Leads** page
3. Click **Import CSV** or **Add Lead**
4. Assign to campaign "Amazon Connect Outbound"

### Via Database
```sql
-- Import leads from CSV (example)
.mode csv
.import /path/to/leads.csv leads

-- Or manually insert
INSERT INTO leads (phone, firstname, lastname, campaign_id, status)
VALUES ('+15551234567', 'John', 'Doe', 2, 'pending');
```

### Via Setup Script
```bash
python setup_amazon_connect_campaign.py \
  --name "Amazon Connect Outbound" \
  --bots 3 \
  --ratio 3.0
```

## 🔧 Troubleshooting

### Campaign Won't Start
- Check dialer service is running: `ps aux | grep python`
- Check API server: `curl http://localhost:8080/health`
- Check campaign status in database

### Calls Not Going Through
- Verify Amazon Connect quota is approved (see above)
- Check contact flow is published
- Verify phone number is claimed and active
- Check agent screen for errors

### High Abandon Rate
- Reduce dialing ratio (e.g., from 3.0x to 2.0x)
- Increase bot count for more capacity
- Check if leads have valid phone numbers

### Leads Not Being Dialed
- Check lead status is 'pending' or 'new'
- Verify leads are assigned to campaign_id = 2
- Check DNC list doesn't contain numbers
- Verify calling hours (8am-9pm local time)

## 📚 API Endpoints

### Campaigns
- `GET /campaigns` - List all campaigns
- `GET /campaigns/{id}` - Get campaign details
- `POST /campaigns/{id}/start` - Start campaign
- `POST /campaigns/{id}/pause` - Pause campaign
- `POST /campaigns/{id}/stop` - Stop campaign
- `GET /campaigns/{id}/stats` - Get campaign statistics

### Calls
- `GET /calls/active` - List active calls
- `GET /calls/history` - Get call history
- `POST /calls/{call_id}/hangup` - Hangup call

### Leads
- `GET /leads` - List all leads
- `POST /leads` - Add new lead
- `GET /leads/{id}` - Get lead details
- `PUT /leads/{id}` - Update lead

## 🎯 Best Practices

1. **Start with conservative ratio** (1.5x - 2.0x) and increase based on performance
2. **Monitor abandon rate** - Keep below 3% for TCPA compliance
3. **Review dispositions daily** - Remove invalid numbers from list
4. **Update DNC immediately** - Honor all opt-out requests
5. **Check calling hours** - System enforces 8am-9pm local time
6. **Test with small batch** first - Run 10-20 calls before full campaign
7. **Monitor agent capacity** - Ensure enough agents to handle answered calls

## 📞 Support

For issues or questions:
- Check logs: `tail -f api/server.log`
- Check dialer logs: Check running processes
- AWS Support: https://console.aws.amazon.com/support/
- Amazon Connect Docs: https://docs.aws.amazon.com/connect/

---

**Setup Date**: 2026-01-01
**Campaign ID**: 2
**Status**: Ready to start (awaiting quota approval)
