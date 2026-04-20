#!/usr/bin/env python3
"""
Automatically create AWS Access Keys using Playwright
"""

import asyncio
import json
import time
from pathlib import Path

try:
    from playwright.async_api import async_playwright
except ImportError:
    import subprocess

    print("Installing playwright...")
    subprocess.check_call(["pip3", "install", "playwright"])
    subprocess.check_call(["playwright", "install", "chromium"])
    from playwright.async_api import async_playwright


async def create_aws_access_keys():
    """Automatically create AWS access keys using browser automation."""

    print("🚀 Starting automated AWS access key creation...")
    print("=" * 60)

    # AWS Console credentials - SECURITY: loaded from env.
    import os as _os
    console_url = "https://275044119689.signin.aws.amazon.com/console"
    username = _os.getenv("AWS_CONSOLE_USERNAME", "connectcredentials")
    password = _os.getenv("AWS_CONSOLE_PASSWORD")
    if not password:
        raise RuntimeError(
            "Missing required environment variable: AWS_CONSOLE_PASSWORD"
        )

    async with async_playwright() as p:
        # Launch browser in headless mode
        print("🌐 Launching browser...")
        browser = await p.chromium.launch(
            headless=False,  # Set to False to see what's happening
            args=["--no-sandbox", "--disable-setuid-sandbox"],
        )

        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080}, ignore_https_errors=True
        )

        page = await context.new_page()

        try:
            # Step 1: Navigate to AWS Console
            print(f"📝 Navigating to AWS Console...")
            await page.goto(console_url, wait_until="networkidle")
            await page.wait_for_timeout(2000)

            # Step 2: Login
            print(f"🔑 Logging in as {username}...")

            # Try to find and fill username field
            try:
                # Look for username/email field
                await page.fill('input[name="username"]', username)
            except:
                try:
                    await page.fill('input[id="username"]', username)
                except:
                    await page.fill('input[type="email"]', username)

            # Fill password
            await page.fill('input[type="password"]', password)

            # Click sign in button
            await page.click(
                'button[type="submit"], input[type="submit"], button:has-text("Sign in")'
            )

            # Wait for login to complete
            print("⏳ Waiting for login to complete...")
            await page.wait_for_timeout(5000)

            # Step 3: Navigate to IAM
            print("📋 Navigating to IAM...")
            iam_url = "https://console.aws.amazon.com/iam/"
            await page.goto(iam_url, wait_until="networkidle")
            await page.wait_for_timeout(3000)

            # Step 4: Go to Users
            print("👤 Finding connectcredentials user...")

            # Click on Users in sidebar
            await page.click('a:has-text("Users"), span:has-text("Users")')
            await page.wait_for_timeout(2000)

            # Click on connectcredentials user
            await page.click(f'a:has-text("{username}"), td:has-text("{username}")')
            await page.wait_for_timeout(2000)

            # Step 5: Go to Security Credentials tab
            print("🔐 Navigating to Security credentials...")
            await page.click(
                'a:has-text("Security credentials"), button:has-text("Security credentials")'
            )
            await page.wait_for_timeout(2000)

            # Step 6: Create Access Key
            print("🔑 Creating new access key...")

            # Look for Create access key button
            await page.click('button:has-text("Create access key")')
            await page.wait_for_timeout(2000)

            # Step 7: Select use case
            print("📱 Selecting 'Application running outside AWS'...")

            # Select the radio button for CLI/SDK access
            await page.click(
                'input[value="cli"], label:has-text("Command Line Interface"), label:has-text("Application running")'
            )
            await page.wait_for_timeout(1000)

            # Click Next
            await page.click('button:has-text("Next")')
            await page.wait_for_timeout(2000)

            # Step 8: Add description (optional)
            print("📝 Adding description...")
            try:
                await page.fill(
                    'input[placeholder*="Description"], input[name="description"]',
                    "Sonus AI Connect Integration",
                )
            except:
                print("   (Description field not found, skipping)")

            # Click Create access key
            await page.click('button:has-text("Create access key")')
            await page.wait_for_timeout(3000)

            # Step 9: Extract the credentials
            print("📋 Extracting access keys...")

            # Try to find and extract the access key ID
            access_key_element = await page.query_selector(
                'div:has-text("Access key ID") + div, span:has-text("AKIA")'
            )
            access_key_id = None
            if access_key_element:
                access_key_id = await access_key_element.text_content()
            else:
                # Try to find it in a code block or span
                elements = await page.query_selector_all("code, span")
                for elem in elements:
                    text = await elem.text_content()
                    if text and text.startswith("AKIA"):
                        access_key_id = text.strip()
                        break

            # Try to find the secret access key (usually hidden behind a Show button)
            secret_key = None

            # Click Show button if it exists
            try:
                await page.click('button:has-text("Show")')
                await page.wait_for_timeout(1000)
            except:
                pass

            # Now try to find the secret key
            secret_elements = await page.query_selector_all("div, span, code")
            for elem in secret_elements:
                text = await elem.text_content()
                if text and len(text) == 40 and "/" not in text and " " not in text:
                    # Likely a secret key
                    secret_key = text.strip()
                    break

            # Step 10: Download CSV (backup)
            print("💾 Downloading CSV file...")
            try:
                # Start waiting for download before clicking
                async with page.expect_download() as download_info:
                    await page.click(
                        'button:has-text("Download .csv"), a:has-text("Download")'
                    )
                    download = await download_info.value

                    # Save the file
                    csv_path = Path("aws_credentials.csv")
                    await download.save_as(str(csv_path))
                    print(f"   ✅ CSV saved to {csv_path}")

                    # Try to extract credentials from CSV
                    if csv_path.exists():
                        with open(csv_path, "r") as f:
                            lines = f.readlines()
                            if len(lines) > 1:
                                # Usually second line has the credentials
                                parts = lines[1].strip().split(",")
                                if len(parts) >= 2:
                                    if not access_key_id:
                                        access_key_id = parts[0].strip('"')
                                    if not secret_key:
                                        secret_key = parts[1].strip('"')
            except Exception as e:
                print(f"   ⚠️ Could not download CSV: {e}")

            # Display results
            print("\n" + "=" * 60)
            if access_key_id and secret_key:
                print("✅ SUCCESS! Access keys created:")
                print(f"\n📋 Access Key ID: {access_key_id}")
                print(f"🔐 Secret Access Key: {secret_key}")

                # Save to credentials file
                print("\n💾 Saving to .aws_credentials_secure...")
                creds_file = Path(".aws_credentials_secure")
                if creds_file.exists():
                    content = creds_file.read_text()
                    content = content.replace(
                        "AWS_ACCESS_KEY_ID=", f"AWS_ACCESS_KEY_ID={access_key_id}"
                    )
                    content = content.replace(
                        "AWS_SECRET_ACCESS_KEY=", f"AWS_SECRET_ACCESS_KEY={secret_key}"
                    )
                    creds_file.write_text(content)

                    # Secure the file
                    import os

                    os.chmod(creds_file, 0o600)
                    print("✅ Credentials saved and secured!")

                # Also configure AWS CLI
                print("\n🔧 Configuring AWS CLI...")
                import subprocess

                subprocess.run(
                    f"aws configure set aws_access_key_id {access_key_id}", shell=True
                )
                subprocess.run(
                    f"aws configure set aws_secret_access_key {secret_key}", shell=True
                )
                subprocess.run("aws configure set default.region us-west-2", shell=True)
                subprocess.run("aws configure set output json", shell=True)
                print("✅ AWS CLI configured!")

                return access_key_id, secret_key
            else:
                print("⚠️ Could not extract credentials automatically")
                print("Please check the browser window and copy them manually")
                return None, None

        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("\nPlease complete the process manually in the browser window")
            # Keep browser open for manual completion
            await page.wait_for_timeout(60000)  # Wait 60 seconds
            return None, None

        finally:
            await browser.close()


async def test_credentials():
    """Test the AWS credentials."""
    import subprocess

    print("\n🧪 Testing AWS credentials...")

    # Test basic AWS connection
    result = subprocess.run(
        "aws sts get-caller-identity", shell=True, capture_output=True, text=True
    )
    if result.returncode == 0:
        print("✅ AWS credentials working!")
        print(result.stdout)

        # Test Amazon Connect access
        print("\n🔗 Testing Amazon Connect access...")
        result = subprocess.run(
            "aws connect describe-instance --instance-id 7a962bab-e31d-4563-97b2-90e116e7c501 --region us-west-2",
            shell=True,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            print("✅ Amazon Connect access confirmed!")
        else:
            print("⚠️ Could not access Amazon Connect")
            print(result.stderr)
    else:
        print("❌ AWS credentials not working")
        print(result.stderr)


async def main():
    """Main function."""
    access_key, secret_key = await create_aws_access_keys()

    if access_key and secret_key:
        await test_credentials()
        print("\n🎉 Setup complete! You can now use Amazon Connect.")
        print("\nNext steps:")
        print("1. Run: source load_aws_credentials.sh")
        print("2. Run: python3 setup_amazon_connect.py")
    else:
        print("\n⚠️ Please complete the access key creation manually")


if __name__ == "__main__":
    asyncio.run(main())
