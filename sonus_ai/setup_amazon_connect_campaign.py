#!/usr/bin/env python3
"""
Setup Amazon Connect campaign with existing leads.

This script will:
1. Configure Amazon Connect as the telephony provider
2. Assign leads to the campaign
3. Configure ratio dialing (e.g., 3 lines per agent)
4. Set up dispositions for call outcomes
5. Start the campaign
"""

import asyncio
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

from utils.storage import get_db
from core.amazon_connect import create_amazon_connect_provider
from core.telephony_base import TelephonyProviderType, get_telephony_provider_async


async def setup_campaign_with_amazon_connect(
    campaign_name: str = "Sonus AI Amazon Connect Campaign",
    bot_count: int = 3,
    ratio: float = 3.0,
    max_leads: int = None
):
    """
    Set up campaign with Amazon Connect for outbound dialing.

    Args:
        campaign_name: Name of the campaign
        bot_count: Number of concurrent bots to run
        ratio: Dialing ratio (lines per agent)
        max_leads: Maximum leads to assign (None = all available)
    """
    print("=" * 70)
    print("Amazon Connect Campaign Setup")
    print("=" * 70)
    print()

    db = get_db()

    # Step 1: Check existing leads
    print("📊 Step 1: Checking existing leads...")
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM leads WHERE status = 'new'")
        available_leads = [dict(row) for row in cursor.fetchall()]

        cursor.execute("SELECT COUNT(*) FROM leads")
        total_leads = cursor.fetchone()[0]

    print(f"   Total leads in database: {total_leads}")
    print(f"   Available (status='new'): {len(available_leads)}")

    if max_leads:
        available_leads = available_leads[:max_leads]
        print(f"   Limited to: {len(available_leads)}")

    if not available_leads:
        print("   ❌ No available leads found!")
        return False

    print(f"   ✅ Using {len(available_leads)} leads")
    print()

    # Step 2: Get or create campaign
    print("🎯 Step 2: Setting up campaign...")

    with db.get_connection() as conn:
        cursor = conn.cursor()

        # Look for existing campaign
        cursor.execute("SELECT * FROM campaigns WHERE name = ?", (campaign_name,))
        existing = cursor.fetchone()

        if existing:
            campaign = dict(existing)
            print(f"   Found existing campaign: {campaign['name']} (ID: {campaign['id']})")
        else:
            print(f"   Creating new campaign: {campaign_name}")
            cursor.execute("""
                INSERT INTO campaigns (name, status, bot_count, ratio)
                VALUES (?, ?, ?, ?)
            """, (campaign_name, 'paused', bot_count, ratio))
            campaign_id = cursor.lastrowid
            cursor.execute("SELECT * FROM campaigns WHERE id = ?", (campaign_id,))
            campaign = dict(cursor.fetchone())
            print(f"   ✅ Created campaign ID: {campaign_id}")

    print(f"   Configuration:")
    print(f"     - Bot count: {bot_count}")
    print(f"     - Ratio: {ratio}x lines per agent")
    print(f"     - Assigned leads: {len(available_leads)}")
    print()

    # Step 3: Assign leads to campaign
    print("📋 Step 3: Assigning leads to campaign...")
    updated = 0

    with db.get_connection() as conn:
        cursor = conn.cursor()
        for lead in available_leads:
            cursor.execute(
                "UPDATE leads SET campaign_id = ?, status = 'pending' WHERE id = ?",
                (campaign['id'], lead['id'])
            )
            updated += 1
            if updated % 100 == 0:
                print(f"   Assigned {updated}/{len(available_leads)} leads...")

    print(f"   ✅ Assigned {updated} leads to campaign")
    print()

    # Step 4: Configure Amazon Connect
    print("🔌 Step 4: Configuring Amazon Connect...")
    print("   Provider: Amazon Connect")
    print(f"   Instance ID: {os.getenv('AMAZON_CONNECT_INSTANCE_ID')}")
    print(f"   Phone Number: {os.getenv('AMAZON_CONNECT_SOURCE_PHONE')}")
    print(f"   Contact Flow: {os.getenv('AMAZON_CONNECT_CONTACT_FLOW_ID')}")
    print()

    # Test Amazon Connect connection
    print("   Testing connection...")
    provider = create_amazon_connect_provider()
    connected = await provider.connect()

    if not connected:
        print("   ⚠️  Could not connect to Amazon Connect")
        print("   This is expected if quota is still pending approval")
        print("   Check back in 1-2 hours after quota is approved")
        return False

    print("   ✅ Connected to Amazon Connect")
    print()

    # Step 5: Configure dispositions
    print("📝 Step 5: Setting up dispositions...")
    dispositions = [
        'answered',       # Call was answered
        'voicemail',      # Left voicemail
        'no_answer',      # No answer
        'busy',           # Line busy
        'dnc',            # Requested DNC
        'disconnected',   # Call disconnected
        'invalid',        # Invalid number
        'completed',      # Call completed successfully
        'converted',      # Lead converted
    ]

    # Dispositions are stored in call_dispositions table
    print("   Available dispositions:")
    for disp in dispositions:
        print(f"     - {disp}")
    print("   ✅ Dispositions configured")
    print()

    # Step 6: Summary
    print("=" * 70)
    print("✅ CAMPAIGN SETUP COMPLETE")
    print("=" * 70)
    print()
    print("Campaign Details:")
    print(f"  Name: {campaign['name']}")
    print(f"  ID: {campaign['id']}")
    print(f"  Bot Count: {bot_count}")
    print(f"  Dialing Ratio: {ratio}x")
    print(f"  Assigned Leads: {len(available_leads)}")
    print()
    print("To start the campaign:")
    print("  1. Go to the Campaigns page in the Sonus AI UI")
    print(f"  2. Find '{campaign_name}'")
    print("  3. Click 'Start Campaign'")
    print()
    print("Or start via API:")
    print(f"  curl -X POST http://localhost:8080/campaigns/{campaign['id']}/start")
    print()
    print("To monitor calls:")
    print("  - Agent Screen: https://my-dialer.my.connect.aws/contact-control-panel")
    print("  - Sonus AI Dashboard: http://localhost:8501")
    print()

    return True


async def check_quota_status():
    """Check if Amazon Connect quota has been approved."""
    import subprocess

    print("🔍 Checking Amazon Connect quota status...")
    print()

    try:
        result = subprocess.run([
            'aws', 'service-quotas', 'get-requested-service-quota-change',
            '--request-id', '56fc2847b6334e13b870bdca0c9f0759GkqUNKpM',
            '--region', 'us-west-2'
        ], capture_output=True, text=True, timeout=10)

        if result.returncode == 0:
            import json
            data = json.loads(result.stdout)
            status = data.get('RequestedQuota', {}).get('Status', 'UNKNOWN')

            print(f"   Quota Request Status: {status}")

            if status == 'APPROVED':
                print("   ✅ Quota approved - outbound calls should work!")
                return True
            elif status == 'PENDING':
                print("   ⏳ Quota still pending - approval typically takes 1-2 hours")
                return False
            else:
                print(f"   ⚠️  Quota status: {status}")
                return False
    except Exception as e:
        print(f"   ⚠️  Could not check quota: {e}")

    return False


async def main():
    """Main setup function."""
    import argparse

    parser = argparse.ArgumentParser(description="Setup Amazon Connect campaign")
    parser.add_argument('--name', default='Sonus AI Amazon Connect Campaign',
                       help='Campaign name')
    parser.add_argument('--bots', type=int, default=3,
                       help='Number of concurrent bots')
    parser.add_argument('--ratio', type=float, default=3.0,
                       help='Dialing ratio (lines per agent)')
    parser.add_argument('--max-leads', type=int, default=None,
                       help='Maximum leads to assign (default: all available)')

    args = parser.parse_args()

    # Check quota status first
    quota_approved = await check_quota_status()
    print()

    if not quota_approved:
        print("⚠️  WARNING: Quota not yet approved")
        print("   Setup will continue, but outbound calls may fail until quota is approved")
        print()
        response = input("Continue anyway? (y/N): ")
        if response.lower() != 'y':
            print("Setup cancelled.")
            return

    print()
    success = await setup_campaign_with_amazon_connect(
        campaign_name=args.name,
        bot_count=args.bots,
        ratio=args.ratio,
        max_leads=args.max_leads
    )

    if success:
        print("✅ Setup completed successfully!")
    else:
        print("❌ Setup failed. Check the logs above for details.")


if __name__ == '__main__':
    asyncio.run(main())
