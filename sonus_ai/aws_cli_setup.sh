#!/bin/bash
# AWS CLI Configuration Script for Amazon Connect

echo "🔧 AWS CLI Configuration for Amazon Connect"
echo "==========================================="
echo ""
echo "You need AWS credentials to continue."
echo ""
echo "📋 STEP 1: Get Your Credentials"
echo "--------------------------------"
echo "1. Open in browser: https://console.aws.amazon.com/iam/"
echo "2. Go to: Users → Your User → Security credentials"
echo "3. Click: Create access key"
echo "4. Select: Application running outside AWS"
echo "5. Copy both the Access Key ID and Secret Access Key"
echo ""
echo "Press Enter when you have your credentials ready..."
read

echo ""
echo "📝 STEP 2: Configure AWS CLI"
echo "-----------------------------"
echo "I'll now run 'aws configure' - enter the following:"
echo ""
echo "  Access Key ID: [paste your key]"
echo "  Secret Access Key: [paste your secret]"
echo "  Default region: us-west-2"
echo "  Output format: json"
echo ""
echo "Starting AWS configure..."
echo ""

# Run AWS configure
aws configure

echo ""
echo "✅ AWS CLI configured!"
echo ""

# Test the configuration
echo "🧪 Testing AWS connection..."
aws sts get-caller-identity

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ SUCCESS! AWS CLI is configured correctly."
    
    # Also save to our secure file
    echo ""
    echo "📝 Saving credentials to .aws_credentials_secure..."
    
    # Get the credentials from AWS config
    AWS_KEY=$(aws configure get aws_access_key_id)
    AWS_SECRET=$(aws configure get aws_secret_access_key)
    
    # Update our secure file
    sed -i "s/AWS_ACCESS_KEY_ID=/AWS_ACCESS_KEY_ID=$AWS_KEY/" .aws_credentials_secure
    sed -i "s/AWS_SECRET_ACCESS_KEY=/AWS_SECRET_ACCESS_KEY=$AWS_SECRET/" .aws_credentials_secure
    chmod 600 .aws_credentials_secure
    
    echo "✅ Credentials saved to .aws_credentials_secure"
    echo ""
    
    # Test Amazon Connect
    echo "🔗 Testing Amazon Connect instance..."
    aws connect describe-instance --instance-id 7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "✅ Amazon Connect instance accessible!"
        
        # List phone numbers
        echo ""
        echo "📞 Checking for phone numbers..."
        aws connect list-phone-numbers-v2 \
            --target-arn arn:aws:connect:us-west-2:275044119689:instance/7a962bab-e31d-4563-97b2-90e116e7c501 \
            --region us-west-2
        
        echo ""
        echo "🎉 Setup Complete!"
        echo ""
        echo "Next steps:"
        echo "1. If no phone numbers found, claim one at:"
        echo "   https://my-dialer.my.connect.aws"
        echo ""
        echo "2. Create an outbound contact flow"
        echo ""
        echo "3. Run: python setup_amazon_connect.py"
    else
        echo ""
        echo "⚠️ Could not access Amazon Connect instance."
        echo "Check that your IAM user has AmazonConnect permissions."
    fi
else
    echo ""
    echo "❌ AWS CLI configuration failed."
    echo "Please check your credentials and try again."
fi