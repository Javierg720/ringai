#!/bin/bash
# Monitor Amazon Connect quota and claim phone number when ready

echo "🔍 Monitoring Amazon Connect phone number quota..."
echo "Case ID: 176703329000587"
echo "Desired number: +17864469359 (786 Miami)"
echo ""

COUNTER=0
while true; do
    COUNTER=$((COUNTER + 1))
    echo "Check #$COUNTER at $(date '+%H:%M:%S')"
    
    # Check quota status
    STATUS=$(aws service-quotas get-requested-service-quota-change \
        --request-id 2fe5cc226ffa4f858bce3df236c8280bwx6JSHA5 \
        --region us-west-2 2>/dev/null | jq -r '.RequestedQuota.Status')
    
    echo "  Quota Status: $STATUS"
    
    # Try to claim the number
    echo "  Attempting to claim number..."
    RESULT=$(aws connect claim-phone-number \
        --target-arn arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501 \
        --phone-number "+17864469359" \
        --phone-number-description "MFE Miami 786" \
        --region us-west-2 2>&1)
    
    if echo "$RESULT" | grep -q '"PhoneNumberId"'; then
        echo ""
        echo "🎉 SUCCESS! Phone number claimed!"
        echo "$RESULT" | jq '.'
        
        # Get the phone number ID
        PHONE_ID=$(echo "$RESULT" | jq -r '.PhoneNumberId')
        
        # Wait for it to activate
        echo ""
        echo "Waiting for activation..."
        sleep 5
        
        # Check final status
        aws connect describe-phone-number --phone-number-id "$PHONE_ID" --region us-west-2 | jq '.ClaimedPhoneNumberSummary | {Number: .PhoneNumber, Status: .PhoneNumberStatus.Status}'
        break
    else
        echo "  ❌ Not ready yet"
    fi
    
    if [ "$STATUS" == "APPROVED" ] || [ "$STATUS" == "CASE_CLOSED" ]; then
        echo "  ✅ Quota approved! Retrying..."
    fi
    
    echo "  Waiting 30 seconds..."
    echo ""
    sleep 30
done

echo ""
echo "✅ Setup complete! Your phone number is ready."