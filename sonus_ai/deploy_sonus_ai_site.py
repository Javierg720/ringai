#!/usr/bin/env python3
"""
Deploy Sonus AI website to sonus-ai.ringai.us subdomain
"""

import os
import sys
import paramiko
from pathlib import Path
import time

# Configuration
LOCAL_DIR = "/home/ubuntu/Desktop/sonus/sonus_ai/sonus_ai_site"
REMOTE_HOST = "sonus-ai.ringai.us"  # Subdomain
REMOTE_USER = "ubuntu"  # Update if different
REMOTE_DIR = "/var/www/sonus-ai"  # Update to match your server config

# SSH Key path for AWS server
SSH_KEY_PATH = "/home/ubuntu/Desktop/sonus/sonus_ai/keypair.pem"


def create_ssh_client(host, user, key_path):
    """Create SSH client connection"""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        # Connect using SSH key
        key = paramiko.RSAKey.from_private_key_file(key_path)
        client.connect(hostname=host, username=user, pkey=key)
        print(f"✓ Connected to {host}")
        return client
    except Exception as e:
        print(f"✗ Failed to connect: {e}")
        sys.exit(1)


def upload_files(sftp, local_dir, remote_dir):
    """Upload all files from local to remote directory"""
    local_path = Path(local_dir)

    # Create remote directory if it doesn't exist
    try:
        sftp.stat(remote_dir)
    except FileNotFoundError:
        print(f"Creating remote directory: {remote_dir}")
        sftp.mkdir(remote_dir)

    files_uploaded = 0

    for file_path in local_path.glob("*"):
        if file_path.is_file():
            local_file = str(file_path)
            remote_file = f"{remote_dir}/{file_path.name}"

            print(f"Uploading: {file_path.name}")
            sftp.put(local_file, remote_file)
            files_uploaded += 1

    return files_uploaded


def setup_nginx_config(ssh):
    """Create Nginx configuration for subdomain"""
    nginx_config = """server {
    listen 80;
    listen [::]:80;
    server_name sonus-ai.ringai.us;
    
    root /var/www/sonus-ai;
    index index.html;
    
    location / {
        try_files $uri $uri/ =404;
    }
    
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
}
"""

    config_path = "/tmp/sonus-ai.conf"

    # Write config file
    stdin, stdout, stderr = ssh.exec_command(f"echo '{nginx_config}' > {config_path}")
    stdout.read()

    # Move to nginx sites-available
    stdin, stdout, stderr = ssh.exec_command(
        f"sudo mv {config_path} /etc/nginx/sites-available/sonus-ai.conf"
    )
    stdout.read()

    # Create symlink to sites-enabled
    stdin, stdout, stderr = ssh.exec_command(
        "sudo ln -sf /etc/nginx/sites-available/sonus-ai.conf /etc/nginx/sites-enabled/"
    )
    stdout.read()

    # Test nginx config
    stdin, stdout, stderr = ssh.exec_command("sudo nginx -t")
    result = stdout.read().decode()

    if "syntax is ok" in result:
        print("✓ Nginx configuration is valid")

        # Reload nginx
        stdin, stdout, stderr = ssh.exec_command("sudo systemctl reload nginx")
        stdout.read()
        print("✓ Nginx reloaded")
        return True
    else:
        print("✗ Nginx configuration error:")
        print(result)
        return False


def main():
    print("=" * 60)
    print("SONUS AI WEBSITE DEPLOYMENT")
    print("=" * 60)

    # Check if local files exist
    if not os.path.exists(LOCAL_DIR):
        print(f"✗ Local directory not found: {LOCAL_DIR}")
        sys.exit(1)

    if not os.path.exists(SSH_KEY_PATH):
        print(f"✗ SSH key not found: {SSH_KEY_PATH}")
        sys.exit(1)

    # Get AWS server IP from memory
    AWS_IP = "3.151.198.109"  # From memory.md

    print(f"\nDeploying to: {REMOTE_HOST}")
    print(f"Server IP: {AWS_IP}")
    print(f"Remote directory: {REMOTE_DIR}")

    response = input("\nProceed with deployment? (yes/no): ")
    if response.lower() != "yes":
        print("Deployment cancelled")
        sys.exit(0)

    # Connect to server
    ssh = create_ssh_client(AWS_IP, REMOTE_USER, SSH_KEY_PATH)
    sftp = ssh.open_sftp()

    # Upload files
    print("\nUploading files...")
    count = upload_files(sftp, LOCAL_DIR, REMOTE_DIR)
    print(f"✓ Uploaded {count} files")

    # Setup Nginx if needed
    print("\nSetting up Nginx configuration...")
    if setup_nginx_config(ssh):
        print("✓ Nginx configured successfully")

    # Set proper permissions
    print("\nSetting permissions...")
    stdin, stdout, stderr = ssh.exec_command(
        f"sudo chown -R www-data:www-data {REMOTE_DIR}"
    )
    stdout.read()
    stdin, stdout, stderr = ssh.exec_command(f"sudo chmod -R 755 {REMOTE_DIR}")
    stdout.read()
    print("✓ Permissions set")

    # Close connections
    sftp.close()
    ssh.close()

    print("\n" + "=" * 60)
    print("DEPLOYMENT COMPLETE!")
    print("=" * 60)
    print(f"\nYour site is now live at: https://sonus-ai.ringai.us")
    print("\nNote: DNS may take a few minutes to propagate.")
    print("Make sure the subdomain DNS record points to:", AWS_IP)


if __name__ == "__main__":
    main()
