#!/usr/bin/env python3
"""
Interactive AWS Configuration Wizard for Amazon Connect
"""

import os
import subprocess
import sys
from pathlib import Path
import getpass


def run_command(cmd):
    """Run a shell command and return output."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return result.returncode == 0, result.stdout.strip()
    except:
        return False, ""


def main():
    print("🚀 AWS Configuration Wizard for Amazon Connect")
    print("=" * 50)
    print()

    # Check if AWS CLI is installed
    success, version = run_command("aws --version")
    if success:
        print(f"✅ AWS CLI installed: {version}")
    else:
        print("❌ AWS CLI not found. Please install it first.")
        sys.exit(1)

    print()
    print("📋 You'll need your AWS credentials")
    print("Get them from: https://console.aws.amazon.com/iam/")
    print("  1. Users → Your User → Security credentials")
    print("  2. Create access key → Application running outside AWS")
    print()

    # Get credentials from user
    print("Enter your AWS credentials:")
    access_key = input("AWS Access Key ID: ").strip()
    secret_key = getpass.getpass("AWS Secret Access Key: ").strip()

    if not access_key or not secret_key:
        print("❌ Credentials cannot be empty")
        sys.exit(1)

    # Configure AWS CLI
    print()
    print("🔧 Configuring AWS CLI...")

    # Set AWS credentials using environment variables for this session
    os.environ["AWS_ACCESS_KEY_ID"] = access_key
    os.environ["AWS_SECRET_ACCESS_KEY"] = secret_key
    os.environ["AWS_DEFAULT_REGION"] = "us-west-2"

    # Also configure AWS CLI permanently
    commands = [
        f"aws configure set aws_access_key_id {access_key}",
        f"aws configure set aws_secret_access_key {secret_key}",
        "aws configure set default.region us-west-2",
        "aws configure set output json",
    ]

    for cmd in commands:
        subprocess.run(cmd, shell=True, capture_output=True)

    print("✅ AWS CLI configured")

    # Test connection
    print()
    print("🧪 Testing AWS connection...")
    success, output = run_command("aws sts get-caller-identity")

    if success:
        print("✅ AWS connection successful!")
        print(f"Account info: {output}")
    else:
        print("❌ Failed to connect to AWS. Check your credentials.")
        sys.exit(1)

    # Test Amazon Connect
    print()
    print("🔗 Testing Amazon Connect instance...")
    instance_id = "7a962bab-e31d-4563-97b2-90e116e7c501"
    success, output = run_command(
        f"aws connect describe-instance --instance-id {instance_id} --region us-west-2"
    )

    if success:
        print("✅ Amazon Connect instance accessible!")
    else:
        print("⚠️  Could not access Amazon Connect instance")
        print("Make sure your IAM user has AmazonConnect permissions")

    # Save to secure file
    print()
    print("💾 Saving credentials to .aws_credentials_secure...")

    secure_file = Path(".aws_credentials_secure")
    if secure_file.exists():
        content = secure_file.read_text()
        content = content.replace(
            "AWS_ACCESS_KEY_ID=", f"AWS_ACCESS_KEY_ID={access_key}"
        )
        content = content.replace(
            "AWS_SECRET_ACCESS_KEY=", f"AWS_SECRET_ACCESS_KEY={secret_key}"
        )
        secure_file.write_text(content)
        os.chmod(secure_file, 0o600)
        print("✅ Credentials saved and secured (chmod 600)")

    # List phone numbers
    print()
    print("📞 Checking for phone numbers...")
    arn = "arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501"
    success, output = run_command(
        f"aws connect list-phone-numbers-v2 --target-arn {arn} --region us-west-2"
    )

    if success and "PhoneNumber" in output:
        print("✅ Phone numbers found!")
        print(output)
    else:
        print("⚠️  No phone numbers found")
        print("Claim one at: https://my-dialer.my.connect.aws")

    print()
    print("=" * 50)
    print("🎉 Configuration Complete!")
    print()
    print("Next steps:")
    print("1. If needed, claim a phone number in Amazon Connect")
    print("2. Create an outbound contact flow")
    print("3. Run: python setup_amazon_connect.py")
    print("=" * 50)


if __name__ == "__main__":
    main()
