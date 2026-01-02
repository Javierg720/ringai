#!/bin/bash
# Create IAM user and credentials for Amazon Connect access

echo "Creating IAM user for Sonus AI Amazon Connect integration..."

# Create IAM user
aws iam create-user --user-name sonus-ai-connect --region us-west-2

# Attach Amazon Connect full access policy
aws iam attach-user-policy \
  --user-name sonus-ai-connect \
  --policy-arn arn:aws:iam::aws:policy/AmazonConnect_FullAccess \
  --region us-west-2

# Create access key
echo "Creating access key..."
aws iam create-access-key --user-name sonus-ai-connect --region us-west-2 > aws_credentials.json

# Parse and display credentials
if [ -f aws_credentials.json ]; then
    ACCESS_KEY=$(cat aws_credentials.json | grep -o '"AccessKeyId": "[^"]*' | cut -d'"' -f4)
    SECRET_KEY=$(cat aws_credentials.json | grep -o '"SecretAccessKey": "[^"]*' | cut -d'"' -f4)
    
    echo ""
    echo "✅ IAM User created successfully!"
    echo "================================"
    echo "Access Key ID: $ACCESS_KEY"
    echo "Secret Access Key: $SECRET_KEY"
    echo "================================"
    echo ""
    echo "⚠️  SAVE THESE CREDENTIALS NOW - The secret key won't be shown again!"
    echo ""
    echo "Add these to .aws_credentials_secure:"
    echo "AWS_ACCESS_KEY_ID=$ACCESS_KEY"
    echo "AWS_SECRET_ACCESS_KEY=$SECRET_KEY"
else
    echo "❌ Failed to create credentials"
fi