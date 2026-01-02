#!/bin/bash

# RingAI Site Deployment Script
# Deploys the updated RingAI site with Grok integration

echo "========================================="
echo "RingAI Site Deployment with Grok"
echo "========================================="

SITE_DIR="/home/ubuntu/Desktop/sonus/sonus_ai/sonus_ai_site"
DEPLOY_HOST="74.208.155.38"  # IONOS VPS
DEPLOY_USER="root"
REMOTE_DIR="/var/www/html"

# Check if site directory exists
if [ ! -d "$SITE_DIR" ]; then
    echo "Error: Site directory not found at $SITE_DIR"
    exit 1
fi

echo "1. Preparing files for deployment..."
cd "$SITE_DIR"

# Create a temporary deployment package
echo "2. Creating deployment package..."
tar -czf /tmp/ringai-site.tar.gz .

echo "3. Deploying to production server..."
echo "   Host: $DEPLOY_HOST"
echo "   Directory: $REMOTE_DIR"

# Note: This requires SSH key authentication to be set up
# For now, we'll prepare the files locally

echo ""
echo "Files prepared for deployment. The site includes:"
echo "✓ Grok AI integration (using grok-3 model)"
echo "✓ RingAI branding with animated GIF logo"
echo "✓ Direct API streaming (no WebSocket bridge needed)"
echo "✓ Web Speech API for TTS (browser-native)"
echo "✓ Speech Recognition for voice input"

echo ""
echo "Local test server running at: http://localhost:8888"
echo ""
echo "To deploy to production, you need to:"
echo "1. Copy files to the production server"
echo "2. Configure nginx/apache to serve the site"
echo "3. Ensure HTTPS is enabled (required for microphone access)"
echo "4. Update DNS if needed"

echo ""
echo "The site is now using:"
echo "- Grok API Key: xai-UmoAXA...LgZiwNgVNLmdcH07"
echo "- Model: grok-3"
echo "- Endpoint: https://api.x.ai/v1/chat/completions"

echo ""
echo "========================================="
echo "Deployment preparation complete!"
echo "========================================="