#!/bin/bash
# Load AWS credentials from secure file
# Usage: source load_aws_credentials.sh

CREDS_FILE=".aws_credentials_secure"

if [ ! -f "$CREDS_FILE" ]; then
    echo "❌ Credentials file not found: $CREDS_FILE"
    echo "Please create and fill in the credentials file first."
    exit 1
fi

echo "🔐 Loading AWS credentials from $CREDS_FILE..."

# Export all non-comment lines as environment variables
while IFS='=' read -r key value; do
    # Skip comments and empty lines
    if [[ ! "$key" =~ ^[[:space:]]*# ]] && [[ ! -z "$key" ]]; then
        # Remove leading/trailing whitespace
        key=$(echo "$key" | xargs)
        value=$(echo "$value" | xargs)
        
        if [[ ! -z "$value" ]]; then
            export "$key=$value"
            # Show loaded keys (but not values for security)
            echo "  ✓ Loaded: $key"
        fi
    fi
done < "$CREDS_FILE"

echo "✅ AWS credentials loaded into environment"
echo ""
echo "Next steps:"
echo "1. Test connection: python setup_amazon_connect.py"
echo "2. Run the dialer with Amazon Connect: python main.py"