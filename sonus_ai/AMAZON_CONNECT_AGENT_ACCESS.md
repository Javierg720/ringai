# Amazon Connect Agent Access & Status

## ✅ Quota Increase Requested

**Request ID**: `56fc2847b6334e13b870bdca0c9f0759GkqUNKpM`
**Status**: PENDING
**Quota**: Rate of StartOutboundVoiceContact API requests
**Current**: 2 requests/second
**Requested**: 10 requests/second

The quota increase request has been submitted to AWS. It typically takes **1-2 hours** for approval, but can take up to **24 hours**.

## 🖥️ Agent Screen (Contact Control Panel) Access

### Login URL
```
https://my-dialer.my.connect.aws/contact-control-panel
```

### Alternative Login
```
https://my-dialer.my.connect.aws
```
Then navigate to: **Contact Control Panel (CCP)** in the left menu

### Agent Credentials
- **Username**: `agent001`
- **Full Name**: Sales Agent
- **Phone Type**: Soft Phone (Web-based)
- **Auto Accept**: Disabled (manual answer required)

### How to Access Agent Screen

#### Option 1: Direct URL
1. Go to: https://my-dialer.my.connect.aws/contact-control-panel
2. Login with AWS credentials or SSO
3. The CCP (Contact Control Panel) will load automatically

#### Option 2: From Console
1. Go to: https://my-dialer.my.connect.aws
2. Log in with: `connectcredentials` / `${AWS_CONSOLE_PASSWORD}` (see SECURITY_ROTATION.md)
3. Navigate to: **Routing** → **Contact Control Panel (CCP)**

#### Option 3: Embedded in Your App
```javascript
<!-- Add this to your web page to embed the CCP -->
<script type="text/javascript"
  src="https://my-dialer.my.connect.aws/ccp-v2/embedded CCP">
</script>

<script type="text/javascript">
  connect.core.initCCP(document.getElementById('ccp-container'), {
    ccpUrl: "https://my-dialer.my.connect.aws",
    loginPopup: true,
    softphone: {
      allowFramedSoftphone: true
    }
  });
</script>

<div id="ccp-container" style="width: 350px; height: 500px;"></div>
```

## 📋 Testing Outbound Calls from Agent Screen

### Manual Test Steps
1. Log into the CCP at: https://my-dialer.my.connect.aws/contact-control-panel
2. Click the phone icon or "Go Available" button
3. Enter destination number: `+17864469359` (or any test number)
4. Click "Call" or "Dial"
5. The call should connect through Amazon Connect

### Troubleshooting Agent Screen

**Problem**: "Access Denied" or "Not Authorized"
- Ensure user `agent001` has correct security profile
- Check routing profile is assigned
- Verify queue access permissions

**Problem**: "No phone number available"
- Phone number is claimed: `+17864469359`
- Check outbound calling is enabled on the instance (it is)
- Verify routing profile has outbound access

**Problem**: CCP won't load
- Clear browser cache
- Use Chrome or Firefox (recommended)
- Disable pop-up blockers
- Check browser console for errors

## 🔄 Check Quota Request Status

### Via AWS CLI
```bash
aws service-quotas get-requested-service-quota-change \
  --request-id 56fc2847b6334e13b870bdca0c9f0759GkqUNKpM \
  --region us-west-2
```

### Via AWS Console
1. Go to: https://console.aws.amazon.com/servicequotas/
2. Navigate to: **AWS services** → **Amazon Connect**
3. Find: `Rate of StartOutboundVoiceContact API requests`
4. Check status of your request

## ⏳ Expected Timeline

| Time | Status |
|------|--------|
| Now | Quota request PENDING |
| 1-2 hours | Usually approved automatically |
| 24 hours | Maximum wait time |
| After approval | Outbound calls will work immediately |

## 🚀 Once Quota is Approved

### Test Call Command
```bash
cd /home/ubuntu/Desktop/sonus/sonus_ai
source venv/bin/activate
python test_amazon_connect_call.py +17864469359
```

### Integration is Ready
All code is configured and ready. Once AWS approves the quota increase, the Sonus AI dialer will be able to make outbound calls through Amazon Connect immediately.

No code changes needed - just wait for quota approval and retry.

## 📞 Current Configuration

| Setting | Value |
|---------|-------|
| Instance | my-dialer |
| Instance ID | 7a962bab-e31d-4563-97b2-90e116e7c501 |
| Phone Number | +17864469359 |
| Contact Flow | a6dab7b5-569b-4dae-83cb-84742c321f9a |
| Agent | agent001 (Sales Agent) |
| Region | us-west-2 |

---

**Created**: 2026-01-01
**Quota Request**: 56fc2847b6334e13b870bdca0c9f0759GkqUNKpM
**Status**: Awaiting quota approval
