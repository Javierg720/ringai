#!/bin/bash
# Quick setup script for Amazon Connect after getting credentials

echo "🚀 Amazon Connect Quick Setup"
echo "============================="
echo ""

# Check if credentials file exists
if [ ! -f ".aws_credentials_secure" ]; then
    echo "❌ .aws_credentials_secure file not found!"
    exit 1
fi

# Check if credentials are filled in
if grep -q "AWS_ACCESS_KEY_ID=$" .aws_credentials_secure; then
    echo "⚠️  AWS credentials are not filled in!"
    echo ""
    echo "Please edit .aws_credentials_secure and add:"
    echo "  - AWS_ACCESS_KEY_ID=your_key_here"
    echo "  - AWS_SECRET_ACCESS_KEY=your_secret_here"
    echo ""
    echo "Then run this script again."
    exit 1
fi

echo "✅ Credentials file found"

# Secure the credentials file
echo "🔒 Securing credentials file..."
chmod 600 .aws_credentials_secure

# Load credentials
echo "📥 Loading AWS credentials..."
source load_aws_credentials.sh

# Test connection
echo ""
echo "🧪 Testing Amazon Connect connection..."
echo "======================================="
python setup_amazon_connect.py

echo ""
echo "Next steps:"
echo "1. If connection successful, claim a phone number at:"
echo "   https://my-dialer.my.connect.aws"
echo ""
echo "2. Create an outbound contact flow"
echo ""
echo "3. Update .aws_credentials_secure with phone number and flow ID"
echo ""
echo "4. Run: source load_aws_credentials.sh && python main.py"