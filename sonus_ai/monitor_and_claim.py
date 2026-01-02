#!/usr/bin/env python3
"""
Monitor Amazon Connect quota and automatically claim phone number when ready.
"""

import time
import subprocess
import json
from datetime import datetime


def run_aws_command(cmd):
    """Run AWS CLI command and return result."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            return json.loads(result.stdout) if result.stdout else None
        return None
    except:
        return None


def check_quota_status():
    """Check the quota request status."""
    cmd = "aws service-quotas get-requested-service-quota-change --request-id 2fe5cc226ffa4f858bce3df236c8280bwx6JSHA5 --region us-west-2"
    result = run_aws_command(cmd)
    if result:
        return result["RequestedQuota"]["Status"]
    return "UNKNOWN"


def try_claim_786():
    """Try to claim the 786 number."""
    cmd = """aws connect claim-phone-number \
        --target-arn arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501 \
        --phone-number "+17864469359" \
        --phone-number-description "MFE Miami 786" \
        --region us-west-2"""
    return run_aws_command(cmd)


def try_claim_305():
    """Try to claim the 305 number."""
    cmd = """aws connect claim-phone-number \
        --target-arn arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501 \
        --phone-number "+13053955981" \
        --phone-number-description "MFE Miami 305" \
        --region us-west-2"""
    return run_aws_command(cmd)


def check_phone_numbers():
    """Check if we have any active phone numbers."""
    cmd = "aws connect list-phone-numbers --instance-id 7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2"
    result = run_aws_command(cmd)
    if result and "PhoneNumberSummaryList" in result:
        return result["PhoneNumberSummaryList"]
    return []


def verify_phone_status(phone_id):
    """Check the status of a claimed phone number."""
    cmd = f"aws connect describe-phone-number --phone-number-id {phone_id} --region us-west-2"
    result = run_aws_command(cmd)
    if result:
        summary = result.get("ClaimedPhoneNumberSummary", {})
        status = summary.get("PhoneNumberStatus", {}).get("Status")
        number = summary.get("PhoneNumber")
        return number, status
    return None, None


def main():
    print("🔍 Amazon Connect Phone Number Monitor")
    print("=" * 50)
    print("Case ID: 176703329000587")
    print("Target numbers: +1 (786) 446-9359 or +1 (305) 395-5981")
    print("Checking every 60 seconds...")
    print()

    check_count = 0
    last_status = None

    while True:
        check_count += 1
        timestamp = datetime.now().strftime("%H:%M:%S")

        # Check quota status
        quota_status = check_quota_status()

        # Print status update
        print(f"[{timestamp}] Check #{check_count}")

        if quota_status != last_status:
            print(f"  📊 Quota Status Changed: {last_status} → {quota_status}")
            last_status = quota_status
        else:
            print(f"  📊 Quota Status: {quota_status}")

        # Check existing phone numbers
        phone_numbers = check_phone_numbers()
        if phone_numbers:
            print(f"  ✅ Active phone numbers found: {len(phone_numbers)}")
            for phone in phone_numbers:
                print(f"     - {phone.get('PhoneNumber', 'Unknown')}")
            print("\n🎉 SUCCESS! Phone number(s) are active!")
            break

        # Try to claim 786 number
        print("  📞 Attempting to claim 786 number...")
        result_786 = try_claim_786()

        if result_786 and "PhoneNumberId" in result_786:
            phone_id = result_786["PhoneNumberId"]
            print(f"  ✅ Claim initiated! ID: {phone_id}")

            # Wait a moment for processing
            time.sleep(10)

            # Check final status
            number, status = verify_phone_status(phone_id)
            print(f"  📱 Number: {number}")
            print(f"  📊 Status: {status}")

            if status == "IN_USE" or status == "CLAIMED":
                print("\n🎉 SUCCESS! 786 number is active!")
                break
            elif status == "FAILED":
                print("  ❌ Claim failed, trying 305 number...")

                # Try 305 number
                result_305 = try_claim_305()
                if result_305 and "PhoneNumberId" in result_305:
                    phone_id = result_305["PhoneNumberId"]
                    print(f"  ✅ 305 claim initiated! ID: {phone_id}")
                    time.sleep(10)
                    number, status = verify_phone_status(phone_id)
                    if status == "IN_USE" or status == "CLAIMED":
                        print(f"\n🎉 SUCCESS! 305 number {number} is active!")
                        break

        # Check if quota was approved
        if quota_status in ["APPROVED", "CASE_CLOSED"]:
            print("  ✅ Quota approved! Retrying more frequently...")
            time.sleep(15)  # Check more frequently when approved
        else:
            print(f"  ⏳ Waiting 60 seconds...")
            time.sleep(60)

        print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Monitoring stopped by user")
