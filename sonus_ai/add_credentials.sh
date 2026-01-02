#!/bin/bash
echo "📝 Amazon Connect Credential Setup"
echo "=================================="
echo ""
read -p "Enter your AWS Access Key ID: " ACCESS_KEY
read -s -p "Enter your AWS Secret Access Key: " SECRET_KEY
echo ""
echo ""

# Update the credentials file
sed -i "s/AWS_ACCESS_KEY_ID=/AWS_ACCESS_KEY_ID=$ACCESS_KEY/" .aws_credentials_secure
sed -i "s/AWS_SECRET_ACCESS_KEY=/AWS_SECRET_ACCESS_KEY=$SECRET_KEY/" .aws_credentials_secure

echo "✅ Credentials added to .aws_credentials_secure"
echo ""

# Secure the file
chmod 600 .aws_credentials_secure
echo "🔒 File secured with permissions 600"
echo ""

# Test connection
echo "🧪 Testing connection..."
source load_aws_credentials.sh
python setup_amazon_connect.py
