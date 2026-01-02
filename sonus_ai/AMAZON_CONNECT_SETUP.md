# Amazon Connect Setup Guide for Sonus AI

## 📋 Instance Details

Your Amazon Connect instance has been created:
- **Instance ID:** `7a962bab-e31d-4563-97b2-90e116e7c501`
- **Region:** `us-west-2` (Oregon)
- **Access URL:** https://my-dialer.my.connect.aws
- **AWS Account:** `275044119689`

## 🚀 Quick Setup Steps

### Step 1: Create AWS IAM Credentials

1. Go to AWS Console: https://console.aws.amazon.com/iam/
2. Navigate to: **Users** → Select your user → **Security credentials**
3. Click: **Create access key**
4. Select: **Application running outside AWS**
5. Download the credentials

### Step 2: Configure Credentials

Edit the secure credentials file:
```bash
nano .aws_credentials_secure
```

Add your credentials:
```
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
```

Secure the file:
```bash
chmod 600 .aws_credentials_secure
```

### Step 3: Load Credentials

```bash
source load_aws_credentials.sh
```

### Step 4: Test Connection

```bash
python setup_amazon_connect.py
```

This will:
- ✓ Verify AWS credentials
- ✓ Connect to your Amazon Connect instance
- ✓ List available phone numbers
- ✓ List contact flows
- ✓ List queues

### Step 5: Claim a Phone Number (if needed)

1. Go to: https://my-dialer.my.connect.aws
2. Navigate to: **Channels** → **Phone numbers**
3. Click: **Claim a number**
4. Select a toll-free or DID number
5. Configure for: **Outbound calls**

### Step 6: Create an Outbound Contact Flow

1. In Amazon Connect console, go to: **Routing** → **Contact flows**
2. Click: **Create contact flow**
3. Name it: "Sonus AI Outbound"
4. Add these blocks:
   - **Entry point**
   - **Play prompt** (for greeting)
   - **Get customer input** (for IVR)
   - **Transfer to phone number** (for routing)
   - **Disconnect**
5. **Publish** the flow
6. Copy the **Contact Flow ID** (in the URL after `/show/`)

### Step 7: Update Configuration

Edit `.aws_credentials_secure` with:
- Phone number from Step 5
- Contact Flow ID from Step 6
- Queue ID (optional)

### Step 8: Activate Amazon Connect

```bash
# Copy configuration
cp .env.amazon_connect .env

# Edit and add credentials
nano .env
```

## 🔧 Testing the Integration

### Test Outbound Call
```python
from core.amazon_connect import create_amazon_connect_provider
import asyncio

async def test_call():
    provider = create_amazon_connect_provider()
    connected = await provider.connect()
    
    if connected:
        result = await provider.dial(
            destination="+1234567890",  # Replace with test number
            caller_id="+1987654321",    # Your Connect number
            variables={"campaign": "test"}
        )
        print(f"Call result: {result}")

asyncio.run(test_call())
```

## 📞 Using with the Dialer

1. Set environment variable:
```bash
export TELEPHONY_PROVIDER=amazon_connect
```

2. Run the dialer:
```bash
python main.py
```

## 🛠️ AWS CLI Commands

### List Phone Numbers
```bash
aws connect list-phone-numbers-v2 \
  --target-arn arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501 \
  --region us-west-2
```

### List Contact Flows
```bash
aws connect list-contact-flows \
  --instance-id 7a962bab-e31d-4563-97b2-90e116e7c501 \
  --region us-west-2
```

### Start Outbound Contact (Test)
```bash
aws connect start-outbound-voice-contact \
  --destination-phone-number "+1234567890" \
  --contact-flow-id "your-flow-id" \
  --instance-id "7a962bab-e31d-4563-97b2-90e116e7c501" \
  --source-phone-number "+1987654321" \
  --region us-west-2
```

## 💰 Pricing

Amazon Connect pricing (US):
- **Phone number:** $0.03/day (DID) or $0.06/day (toll-free)
- **Outbound calls:** $0.018/minute
- **Inbound calls:** $0.018/minute
- **Service usage:** $0.018/minute

Compare with current providers:
- SignalWire: $0.010-0.014/minute
- BulkVS: $0.004/minute
- Amazon Connect: $0.018/minute (but includes advanced features)

## 🔐 Security Best Practices

1. **Never commit credentials** to git
2. Use IAM roles with **minimum required permissions**
3. Enable **MFA** on your AWS account
4. Rotate access keys **every 90 days**
5. Use **AWS Secrets Manager** for production

## 📚 Resources

- [Amazon Connect Documentation](https://docs.aws.amazon.com/connect/)
- [Contact Flows Guide](https://docs.aws.amazon.com/connect/latest/adminguide/connect-contact-flows.html)
- [API Reference](https://docs.aws.amazon.com/connect/latest/APIReference/Welcome.html)
- [Pricing Calculator](https://calculator.aws/#/addService/Connect)

## ❓ Troubleshooting

### "Invalid credentials" error
- Verify AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY are correct
- Check IAM user has AmazonConnect permissions

### "Instance not found" error
- Verify region is set to us-west-2
- Check instance ID matches exactly

### "No phone numbers available"
- Claim a number in Amazon Connect console
- Verify number is enabled for outbound calls

### "Contact flow not found"
- Create and publish a contact flow
- Use the full Contact Flow ID (UUID format)

## ✅ Setup Checklist

- [ ] AWS IAM credentials created
- [ ] Credentials saved in `.aws_credentials_secure`
- [ ] File permissions set to 600
- [ ] Connection test successful
- [ ] Phone number claimed
- [ ] Contact flow created
- [ ] Configuration updated
- [ ] Test call successful

---

**Need help?** Check the logs or run `python setup_amazon_connect.py` for diagnostics.