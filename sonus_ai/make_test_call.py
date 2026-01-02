#!/usr/bin/env python3
"""
Make a test outbound call using Amazon Connect
"""

import boto3
from datetime import datetime
import json

# Initialize the Connect client
client = boto3.client("connect", region_name="us-west-2")

# Configuration
instance_id = "7a962bab-e31d-4563-97b2-90e116e7c501"
contact_flow_id = "45c7cfd5-9923-4594-aefa-da835ce446d1"
source_phone = "+17864469359"
destination_phone = "+13057768712"

print("📞 Amazon Connect Outbound Call")
print("=" * 50)
print(f"From: {source_phone} (Your 786 number)")
print(f"To: {destination_phone}")
print(f"Instance: my-dialer")
print()

try:
    print("Initiating call...")

    # Start the outbound call
    response = client.start_outbound_voice_contact(
        DestinationPhoneNumber=destination_phone,
        ContactFlowId=contact_flow_id,
        InstanceId=instance_id,
        SourcePhoneNumber=source_phone,
        ClientToken=f"test-call-{datetime.now().timestamp()}",
        Attributes={
            "CallType": "Test",
            "Campaign": "MFE Test",
            "Timestamp": datetime.now().isoformat(),
        },
    )

    contact_id = response["ContactId"]

    print("✅ Call initiated successfully!")
    print(f"Contact ID: {contact_id}")
    print()
    print("The phone at (305) 776-8712 should be ringing now...")
    print("Caller ID will show: +1 (786) 446-9359")
    print()
    print("Note: This uses the default contact flow.")
    print(
        "To customize the call experience, create a custom contact flow in Amazon Connect."
    )

except Exception as e:
    print(f"❌ Error making call: {e}")
    print()
    print("Troubleshooting:")
    print("1. Check if the contact flow ID is correct")
    print("2. Verify the phone number is active")
    print("3. Ensure outbound calling is enabled")
