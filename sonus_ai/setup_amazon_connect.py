#!/usr/bin/env python3
"""
Amazon Connect Setup Script for Sonus AI
This script helps set up and test your Amazon Connect integration.
"""

import os
import sys
import json
import asyncio
from pathlib import Path
import subprocess

# Check if boto3 is installed
try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    print("Installing boto3...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "boto3"])
    import boto3
    from botocore.exceptions import ClientError


class AmazonConnectSetup:
    """Helper class to set up Amazon Connect."""

    def __init__(self):
        self.instance_id = "7a962bab-e31d-4563-97b2-90e116e7c501"
        self.region = "us-west-2"
        self.instance_arn = "arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501"
        self.client = None

    def check_aws_credentials(self):
        """Check if AWS credentials are configured."""
        print("\n🔍 Checking AWS credentials...")

        # Check environment variables
        key_id = os.getenv("AWS_ACCESS_KEY_ID")
        secret = os.getenv("AWS_SECRET_ACCESS_KEY")

        if key_id and secret:
            print("✅ AWS credentials found in environment variables")
            return True

        # Check AWS CLI config
        aws_config = Path.home() / ".aws" / "credentials"
        if aws_config.exists():
            print("✅ AWS credentials file found at ~/.aws/credentials")
            return True

        print("❌ No AWS credentials found")
        print("\nTo configure AWS credentials, you have two options:")
        print("\n1. Set environment variables:")
        print("   export AWS_ACCESS_KEY_ID=your_key_here")
        print("   export AWS_SECRET_ACCESS_KEY=your_secret_here")
        print("\n2. Configure AWS CLI:")
        print("   aws configure")
        print("   # Enter your Access Key ID")
        print("   # Enter your Secret Access Key")
        print("   # Region: us-west-2")
        print("   # Output format: json")
        return False

    def test_connection(self):
        """Test connection to Amazon Connect."""
        print("\n🔗 Testing Amazon Connect connection...")

        try:
            self.client = boto3.client("connect", region_name=self.region)

            # Try to describe the instance
            response = self.client.describe_instance(InstanceId=self.instance_id)
            instance = response.get("Instance", {})

            print(f"✅ Connected to Amazon Connect!")
            print(f"   Instance: {instance.get('InstanceAlias', 'Unknown')}")
            print(f"   Status: {instance.get('InstanceStatus', 'Unknown')}")
            print(f"   Service Enabled: {instance.get('ServiceRole', 'Unknown')}")

            return True

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            if error_code == "UnauthorizedOperation":
                print("❌ AWS credentials are valid but lack Connect permissions")
                print("   Please ensure your IAM user has AmazonConnect permissions")
            elif error_code == "InvalidUserCredentials":
                print("❌ Invalid AWS credentials")
            else:
                print(f"❌ Error connecting to Amazon Connect: {e}")
            return False
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return False

    def list_phone_numbers(self):
        """List phone numbers in the Connect instance."""
        print("\n📞 Listing phone numbers...")

        if not self.client:
            print("❌ Not connected to Amazon Connect")
            return

        try:
            response = self.client.list_phone_numbers_v2(
                TargetArn=self.instance_arn, MaxResults=10
            )

            phone_numbers = response.get("ListPhoneNumbersSummaryList", [])

            if phone_numbers:
                print(f"Found {len(phone_numbers)} phone number(s):")
                for phone in phone_numbers:
                    print(
                        f"  📱 {phone.get('PhoneNumber')} - {phone.get('PhoneNumberType')}"
                    )
                    print(f"     Country: {phone.get('PhoneNumberCountryCode')}")
                    print(f"     ARN: {phone.get('PhoneNumberArn')}")
            else:
                print(
                    "❌ No phone numbers found. You need to claim a phone number in Amazon Connect."
                )
                print("   Go to: https://my-dialer.my.connect.aws")
                print("   Navigate to: Channels → Phone numbers → Claim a number")

        except ClientError as e:
            print(f"❌ Error listing phone numbers: {e}")

    def list_contact_flows(self):
        """List contact flows in the Connect instance."""
        print("\n📋 Listing contact flows...")

        if not self.client:
            print("❌ Not connected to Amazon Connect")
            return

        try:
            response = self.client.list_contact_flows(
                InstanceId=self.instance_id, MaxResults=10
            )

            flows = response.get("ContactFlowSummaryList", [])

            if flows:
                print(f"Found {len(flows)} contact flow(s):")
                for flow in flows:
                    print(f"  🔄 {flow.get('Name')}")
                    print(f"     ID: {flow.get('Id')}")
                    print(f"     Type: {flow.get('ContactFlowType')}")
                    print(f"     ARN: {flow.get('Arn')}")
            else:
                print("❌ No contact flows found")

        except ClientError as e:
            print(f"❌ Error listing contact flows: {e}")

    def list_queues(self):
        """List queues in the Connect instance."""
        print("\n📬 Listing queues...")

        if not self.client:
            print("❌ Not connected to Amazon Connect")
            return

        try:
            response = self.client.list_queues(
                InstanceId=self.instance_id, MaxResults=10
            )

            queues = response.get("QueueSummaryList", [])

            if queues:
                print(f"Found {len(queues)} queue(s):")
                for queue in queues:
                    print(f"  📮 {queue.get('Name')}")
                    print(f"     ID: {queue.get('Id')}")
                    print(f"     Type: {queue.get('QueueType')}")
                    print(f"     ARN: {queue.get('Arn')}")
            else:
                print("❌ No queues found")

        except ClientError as e:
            print(f"❌ Error listing queues: {e}")

    def create_env_file(self):
        """Create or update the .env file with discovered settings."""
        print("\n📝 Updating .env.amazon_connect file...")

        env_file = Path(".env.amazon_connect")

        # Read existing file if it exists
        existing_content = ""
        if env_file.exists():
            existing_content = env_file.read_text()

        # Get first phone number if available
        try:
            response = self.client.list_phone_numbers_v2(
                TargetArn=self.instance_arn, MaxResults=1
            )
            phone_numbers = response.get("ListPhoneNumbersSummaryList", [])
            source_phone = (
                phone_numbers[0].get("PhoneNumber", "") if phone_numbers else ""
            )
        except:
            source_phone = ""

        # Get first contact flow if available
        try:
            response = self.client.list_contact_flows(
                InstanceId=self.instance_id,
                MaxResults=1,
                ContactFlowTypes=["CONTACT_FLOW"],
            )
            flows = response.get("ContactFlowSummaryList", [])
            contact_flow_id = flows[0].get("Id", "") if flows else ""
        except:
            contact_flow_id = ""

        # Get first queue if available
        try:
            response = self.client.list_queues(
                InstanceId=self.instance_id, MaxResults=1
            )
            queues = response.get("QueueSummaryList", [])
            queue_id = queues[0].get("Id", "") if queues else ""
        except:
            queue_id = ""

        if source_phone:
            print(f"  Found phone number: {source_phone}")
        if contact_flow_id:
            print(f"  Found contact flow ID: {contact_flow_id}")
        if queue_id:
            print(f"  Found queue ID: {queue_id}")

        # Update specific lines if found
        if source_phone and "AMAZON_CONNECT_SOURCE_PHONE=" in existing_content:
            lines = existing_content.split("\n")
            for i, line in enumerate(lines):
                if line.startswith("AMAZON_CONNECT_SOURCE_PHONE="):
                    lines[i] = f"AMAZON_CONNECT_SOURCE_PHONE={source_phone}"
            existing_content = "\n".join(lines)
            env_file.write_text(existing_content)
            print("✅ Updated .env.amazon_connect with phone number")

    def run(self):
        """Run the setup process."""
        print("=" * 60)
        print("🚀 Amazon Connect Setup for Sonus AI")
        print("=" * 60)

        # Check credentials
        if not self.check_aws_credentials():
            print("\n⚠️  Please configure AWS credentials and run this script again.")
            return

        # Test connection
        if not self.test_connection():
            print(
                "\n⚠️  Could not connect to Amazon Connect. Please check your credentials."
            )
            return

        # List resources
        self.list_phone_numbers()
        self.list_contact_flows()
        self.list_queues()

        # Update env file
        self.create_env_file()

        print("\n" + "=" * 60)
        print("✅ Setup check complete!")
        print("\nNext steps:")
        print(
            "1. If you haven't claimed a phone number, do so in the Amazon Connect console"
        )
        print("2. Create a contact flow for outbound calls")
        print("3. Update .env.amazon_connect with your AWS credentials")
        print("4. Copy .env.amazon_connect to .env to activate")
        print("5. Test the integration with: python test_amazon_connect.py")
        print("=" * 60)


if __name__ == "__main__":
    setup = AmazonConnectSetup()
    setup.run()
