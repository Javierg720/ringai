#!/usr/bin/env python3
"""
Test Amazon Connect outbound call integration.
"""
import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from core.amazon_connect import create_amazon_connect_provider


async def test_outbound_call(destination_phone: str):
    """Test making an outbound call through Amazon Connect."""
    print("=" * 60)
    print("Amazon Connect Outbound Call Test")
    print("=" * 60)
    print(f"Destination: {destination_phone}")
    print()

    # Create provider
    provider = create_amazon_connect_provider()

    # Connect
    print("Connecting to Amazon Connect...")
    connected = await provider.connect()

    if not connected:
        print("❌ Failed to connect to Amazon Connect")
        return False

    print("✅ Connected successfully")
    print()

    # Make the call
    print(f"Dialing {destination_phone}...")
    result = await provider.dial(
        destination=destination_phone,
        caller_id="+17864469359",
        variables={
            "test_call": "true",
            "source": "amazon_connect_test"
        }
    )

    if result.success:
        print(f"✅ Call initiated successfully!")
        print(f"   Contact ID: {result.call_id}")
        print(f"   Status: {result.status}")
        print(f"   Message: {result.message}")
        print()
        print("⏳ The call is now in progress. Check your phone!")
        print()
        print("To check call status later, use this Contact ID:")
        print(f"   {result.call_id}")

        # Wait a bit then check status
        await asyncio.sleep(3)
        call_info = await provider.get_call_info(result.call_id)
        if call_info:
            print(f"   Current status: {call_info.status}")

        return True
    else:
        print(f"❌ Failed to initiate call: {result.message}")
        return False


async def list_active_calls():
    """List active calls in Amazon Connect."""
    provider = create_amazon_connect_provider()
    await provider.connect()

    calls = await provider.get_active_calls()
    print(f"Active calls: {len(calls)}")
    for call in calls:
        print(f"  - {call.call_id}: {call.status} ({call.to_number})")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test Amazon Connect outbound calls")
    parser.add_argument("phone", help="Phone number to call (E.164 format, e.g. +1234567890)")
    parser.add_argument("--list", action="store_true", help="List active calls instead of making a call")

    args = parser.parse_args()

    if args.list:
        asyncio.run(list_active_calls())
    else:
        asyncio.run(test_outbound_call(args.phone))
