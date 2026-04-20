#!/usr/bin/env python3
"""
Simple AWS credential configuration helper
"""

import os
import subprocess
import getpass

print("🔑 AWS Access Key Configuration")
print("=" * 50)
print()
print("You need to create access keys in AWS Console:")
print()
print("1. Open: https://275044119689.signin.aws.amazon.com/console")
print("2. Login with:")
print("   Username: connectcredentials")
print("   Password: ${AWS_CONSOLE_PASSWORD}")
print()
print("3. Go to IAM → Users → connectcredentials → Security credentials")
print("4. Create access key → Application running outside AWS")
print("5. Copy the Access Key ID and Secret Access Key")
print()
print("=" * 50)
print()

# Get credentials from user
access_key = input("Paste your Access Key ID (starts with AKIA): ").strip()
secret_key = getpass.getpass("Paste your Secret Access Key: ").strip()

if not access_key or not secret_key:
    print("❌ Credentials cannot be empty")
    exit(1)

# Configure AWS CLI
print()
print("🔧 Configuring AWS CLI...")
os.system(f"aws configure set aws_access_key_id {access_key}")
os.system(f"aws configure set aws_secret_access_key {secret_key}")
os.system("aws configure set region us-west-2")
os.system("aws configure set output json")

# Update credentials file
print("💾 Saving to .aws_credentials_secure...")
with open(".aws_credentials_secure", "r") as f:
    content = f.read()

content = content.replace("AWS_ACCESS_KEY_ID=", f"AWS_ACCESS_KEY_ID={access_key}")
content = content.replace(
    "AWS_SECRET_ACCESS_KEY=", f"AWS_SECRET_ACCESS_KEY={secret_key}"
)

with open(".aws_credentials_secure", "w") as f:
    f.write(content)

os.chmod(".aws_credentials_secure", 0o600)

# Test connection
print()
print("🧪 Testing AWS connection...")
result = subprocess.run(
    "aws sts get-caller-identity", shell=True, capture_output=True, text=True
)
if result.returncode == 0:
    print("✅ AWS credentials working!")
    print(result.stdout)

    # Test Amazon Connect
    print()
    print("🔗 Testing Amazon Connect...")
    result = subprocess.run(
        "aws connect describe-instance --instance-id 7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2",
        shell=True,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        print("✅ Amazon Connect accessible!")

        # List phone numbers
        print()
        print("📞 Checking phone numbers...")
        result = subprocess.run(
            "aws connect list-phone-numbers-v2 --target-arn arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2",
            shell=True,
            capture_output=True,
            text=True,
        )
        print(result.stdout if result.stdout else "No phone numbers found")
else:
    print("❌ AWS credentials not working")
    print(result.stderr)

print()
print("Next: python3 setup_amazon_connect.py")
