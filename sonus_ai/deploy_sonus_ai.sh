#!/bin/bash

# Sonus AI Website Deployment Script
# Deploy to sonus-ai.ringai.us

# Configuration
LOCAL_DIR="/home/ubuntu/Desktop/sonus/sonus_ai/sonus_ai_site/"
REMOTE_HOST="3.151.198.109"
REMOTE_USER="ubuntu"
REMOTE_DIR="/home/ubuntu/sonus_ai_site"
SSH_KEY="/home/ubuntu/Desktop/sonus/sonus_ai/keypair.pem"

echo "======================================================"
echo "SONUS AI WEBSITE DEPLOYMENT"
echo "======================================================"
echo ""
echo "Deploying to: sonus-ai.ringai.us"
echo "Server IP: $REMOTE_HOST"
echo "Remote directory: $REMOTE_DIR"
echo ""

# Check if SSH key exists
if [ ! -f "$SSH_KEY" ]; then
    echo "Error: SSH key not found at $SSH_KEY"
    exit 1
fi

# Check if local directory exists
if [ ! -d "$LOCAL_DIR" ]; then
    echo "Error: Local directory not found at $LOCAL_DIR"
    exit 1
fi

# Set correct permissions for SSH key
chmod 600 "$SSH_KEY"

echo "Uploading files to server..."
echo ""

# Use rsync to upload files
rsync -avz -e "ssh -i $SSH_KEY -o StrictHostKeyChecking=no" \
    "$LOCAL_DIR" \
    "$REMOTE_USER@$REMOTE_HOST:$REMOTE_DIR"

if [ $? -eq 0 ]; then
    echo ""
    echo "✓ Files uploaded successfully!"
    
    # Create nginx configuration on remote server
    echo ""
    echo "Setting up Nginx configuration..."
    
    ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no "$REMOTE_USER@$REMOTE_HOST" << 'ENDSSH'
# Create nginx config
sudo tee /etc/nginx/sites-available/sonus-ai.conf > /dev/null << 'NGINX'
server {
    listen 80;
    listen [::]:80;
    server_name sonus-ai.ringai.us;
    
    root /home/ubuntu/sonus_ai_site;
    index index.html;
    
    location / {
        try_files $uri $uri/ =404;
    }
    
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Enable gzip
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml application/xml+rss text/javascript;
}
NGINX

# Enable the site
sudo ln -sf /etc/nginx/sites-available/sonus-ai.conf /etc/nginx/sites-enabled/

# Test nginx config
sudo nginx -t

if [ $? -eq 0 ]; then
    # Reload nginx
    sudo systemctl reload nginx
    echo "✓ Nginx configured and reloaded"
else
    echo "✗ Nginx configuration error"
    exit 1
fi

# Set permissions
sudo chown -R www-data:www-data /home/ubuntu/sonus_ai_site
sudo chmod -R 755 /home/ubuntu/sonus_ai_site

echo "✓ Permissions set"
ENDSSH

    echo ""
    echo "======================================================"
    echo "DEPLOYMENT COMPLETE!"
    echo "======================================================"
    echo ""
    echo "Your site is now live at: http://sonus-ai.ringai.us"
    echo ""
    echo "To enable HTTPS, run on the server:"
    echo "sudo certbot --nginx -d sonus-ai.ringai.us"
    echo ""
    echo "Note: Make sure DNS A record for sonus-ai.ringai.us"
    echo "      points to IP: $REMOTE_HOST"
    
else
    echo ""
    echo "✗ Deployment failed!"
    exit 1
fi