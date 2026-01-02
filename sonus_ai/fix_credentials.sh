#!/bin/bash
echo "🔐 Let's fix the AWS credentials"
echo "================================"
echo ""
echo "Your Access Key ID: AKIAUACPIGSE36WWYVNC"
echo ""
echo "Please double-check and paste the EXACT Secret Access Key"
echo "(Should be exactly 40 characters)"
echo ""
read -p "Paste Secret Access Key: " SECRET_KEY
echo ""
echo "You entered: $SECRET_KEY"
echo "Length: $(echo -n "$SECRET_KEY" | wc -c) characters"
echo ""
read -p "Is this correct? (y/n): " CONFIRM

if [ "$CONFIRM" = "y" ]; then
    aws configure set aws_access_key_id AKIAUACPIGSE36WWYVNC
    aws configure set aws_secret_access_key "$SECRET_KEY"
    aws configure set region us-west-2
    aws configure set output json
    
    echo "Testing connection..."
    aws sts get-caller-identity
    
    if [ $? -eq 0 ]; then
        echo "✅ Success! Credentials working!"
        # Update the secure file
        sed -i "s|AWS_SECRET_ACCESS_KEY=.*|AWS_SECRET_ACCESS_KEY=$SECRET_KEY|" .aws_credentials_secure
    else
        echo "❌ Credentials not working. Please check the secret key."
    fi
else
    echo "Please run the script again with the correct key."
fi
