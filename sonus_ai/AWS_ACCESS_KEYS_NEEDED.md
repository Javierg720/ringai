# ⚠️ ACTION REQUIRED: Create AWS Access Keys

## Your AWS Console Login Info:
- **URL:** https://275044119689.signin.aws.amazon.com/console
- **Username:** connectcredentials
- **Password:** ${AWS_CONSOLE_PASSWORD}

## Steps to Create Access Keys:

### 1. Login to AWS Console
Open: https://275044119689.signin.aws.amazon.com/console
- Username: `connectcredentials`
- Password: `${AWS_CONSOLE_PASSWORD}`

### 2. Go to IAM
After login, go to: https://console.aws.amazon.com/iam/

### 3. Navigate to Your User
- Click "Users" in left sidebar
- Click on "connectcredentials"

### 4. Create Access Key
- Click "Security credentials" tab
- Under "Access keys" section
- Click "Create access key" button
- Select "Application running outside AWS"
- Click "Next"
- Add description: "Sonus AI Connect Integration"
- Click "Create access key"

### 5. SAVE YOUR KEYS!
You'll see:
- **Access key ID:** AKIA....... (20 characters)
- **Secret access key:** ........................ (40 characters)

⚠️ **IMPORTANT:** You can only see the secret key once! Download the CSV file!

## Once You Have Your Keys:

### Option 1: Add to Credentials File
```bash
nano .aws_credentials_secure
```

Find these lines and add your keys:
```
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
```

Save: Ctrl+X, Y, Enter

### Option 2: Configure AWS CLI
```bash
aws configure
```
Enter:
- Access Key ID: [paste your key]
- Secret Access Key: [paste your secret]
- Region: us-west-2
- Output: json

## Test Your Configuration:
```bash
# Load credentials
source load_aws_credentials.sh

# Test connection
aws sts get-caller-identity

# Test Amazon Connect
aws connect describe-instance --instance-id 7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2

# Run setup script
python3 setup_amazon_connect.py
```

## Quick Copy Commands:
```bash
# After adding credentials to .aws_credentials_secure:
chmod 600 .aws_credentials_secure
source load_aws_credentials.sh
python3 setup_amazon_connect.py
```

---

**Status:** Waiting for you to create access keys in AWS Console