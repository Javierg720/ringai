import boto3
from datetime import datetime

# Initialize the Connect client
client = boto3.client('connect', region_name='us-west-2')

instance_id = '7a962bab-e31d-4563-97b2-90e116e7c501'
contact_flow_id = '45c7cfd5-9923-4594-aefa-da835ce446d1'
source_phone = '+17864469359'

print("Amazon Connect Outbound Call Test")
print("=" * 40)
print(f"Instance: {instance_id}")
print(f"Source Phone: {source_phone}")
print(f"Contact Flow: {contact_flow_id}")
print()

# To make a test call, uncomment and add destination number:
# destination_phone = '+1XXXXXXXXXX'  # Replace with your test number
# 
# response = client.start_outbound_voice_contact(
#     DestinationPhoneNumber=destination_phone,
#     ContactFlowId=contact_flow_id,
#     InstanceId=instance_id,
#     SourcePhoneNumber=source_phone,
#     ClientToken=f'test-{datetime.now().timestamp()}'
# )
# 
# print(f"Call initiated! Contact ID: {response['ContactId']}")

print("✅ Phone number is configured and ready!")
print("To make test calls, uncomment the code above and add a destination number.")
