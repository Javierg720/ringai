"""
NeuralSync - Compliance Module Usage Examples
Demonstrates how to use the ComplianceChecker for DNC, TCPA, and opt-out tracking.
"""

import logging
from synergy_ai.core.compliance import get_compliance_checker
from synergy_ai.utils.storage import get_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

log = logging.getLogger(__name__)


def example_pre_call_check():
    """Example: Check compliance before making a call"""
    print("\n=== Pre-Call Compliance Check ===")

    checker = get_compliance_checker()
    test_phone = "5551234567"

    # Check if call is allowed
    allowed, reason = checker.check_number(test_phone)

    if allowed:
        print(f"✓ Call to {test_phone} is ALLOWED")
        print("  Proceeding with call...")
    else:
        print(f"✗ Call to {test_phone} is BLOCKED")
        print(f"  Reason: {reason}")
        print("  Auto-dispositioning call...")

        # Auto-disposition the blocked call
        checker.auto_disposition(
            call_id="call-12345",
            phone=test_phone,
            violation_type="COMPLIANCE_CHECK",
            reason=reason,
            duration_seconds=0
        )


def example_tcpa_time_check():
    """Example: Check TCPA calling hours"""
    print("\n=== TCPA Calling Hours Check ===")

    checker = get_compliance_checker()

    # Test various area codes
    test_phones = [
        ("2125551234", "New York"),
        ("4155551234", "San Francisco"),
        ("7025551234", "Las Vegas"),
        ("8085551234", "Hawaii"),
    ]

    for phone, location in test_phones:
        tz = checker.get_timezone_for_number(phone)
        in_hours = checker.is_calling_hours(phone)
        status = "✓ OK" if in_hours else "✗ BLOCKED"

        print(f"  {location:15} ({phone}): {status} - Timezone: {tz}")


def example_add_to_dnc():
    """Example: Add numbers to DNC list"""
    print("\n=== Adding Numbers to DNC ===")

    checker = get_compliance_checker()

    # Add number to DNC
    checker.add_to_dnc(
        phone="5559876543",
        reason="Customer requested via email",
        added_by="customer_service"
    )
    print("  Added 555-987-6543 to DNC list")

    # Verify it's on the list
    on_dnc, reason = checker.is_on_dnc("5559876543")
    print(f"  Verification: On DNC = {on_dnc}, Reason = {reason}")


def example_opt_out_detection():
    """Example: Detect opt-out phrases in conversation"""
    print("\n=== Opt-Out Phrase Detection ===")

    checker = get_compliance_checker()

    # Simulate conversation transcripts
    conversations = [
        {
            "phone": "5551111111",
            "call_id": "call-001",
            "transcript": "I appreciate the offer, but please remove me from your calling list."
        },
        {
            "phone": "5552222222",
            "call_id": "call-002",
            "transcript": "Stop calling me! I'm not interested."
        },
        {
            "phone": "5553333333",
            "call_id": "call-003",
            "transcript": "Thank you for the information. I'll think about it."
        },
    ]

    for conv in conversations:
        has_opt_out = checker.check_opt_out_phrases(conv["transcript"])

        if has_opt_out:
            print(f"  ✗ Opt-out detected in {conv['call_id']}")
            print(f"    Phone: {conv['phone']}")
            print(f"    Snippet: {conv['transcript'][:50]}...")

            # Handle the opt-out
            checker.handle_opt_out(
                phone=conv["phone"],
                transcript=conv["transcript"],
                call_id=conv["call_id"]
            )
            print("    → Added to DNC and logged opt-out")
        else:
            print(f"  ✓ No opt-out in {conv['call_id']}")


def example_compliance_stats():
    """Example: Get compliance statistics"""
    print("\n=== Compliance Statistics ===")

    checker = get_compliance_checker()
    stats = checker.get_violation_stats()

    print("  Violation Statistics:")
    for violation_type, count in stats.items():
        print(f"    {violation_type}: {count}")


def example_dnc_management():
    """Example: Manage DNC list"""
    print("\n=== DNC List Management ===")

    checker = get_compliance_checker()

    # Get DNC list
    dnc_entries = checker.get_dnc_list(limit=10)

    print(f"  Total DNC entries shown: {len(dnc_entries)}")
    for entry in dnc_entries[:5]:  # Show first 5
        print(f"    {entry['phone']}: {entry['reason']} (Added: {entry['added_at']})")

    # Remove a number from DNC
    if dnc_entries:
        test_phone = dnc_entries[0]['phone']
        print(f"\n  Removing {test_phone} from DNC...")
        checker.remove_from_dnc(test_phone)
        print("    Removed successfully")


def example_full_call_flow():
    """Example: Complete call flow with compliance"""
    print("\n=== Full Call Flow with Compliance ===")

    checker = get_compliance_checker()
    phone = "5554445555"
    call_id = "call-full-001"

    print(f"  Starting call to {phone} (Call ID: {call_id})")

    # Step 1: Pre-call compliance check
    print("\n  Step 1: Pre-call compliance check")
    allowed, reason = checker.check_number(phone)

    if not allowed:
        print(f"    ✗ Call blocked: {reason}")
        checker.auto_disposition(
            call_id=call_id,
            phone=phone,
            violation_type="PRE_CALL_BLOCK",
            reason=reason,
            duration_seconds=0
        )
        return

    print("    ✓ Compliance check passed")

    # Step 2: Make the call (simulated)
    print("\n  Step 2: Call in progress...")
    transcript = "Thank you for calling. Actually, please don't call me again."

    # Step 3: Monitor for opt-out during call
    print("\n  Step 3: Monitoring conversation...")
    if checker.check_opt_out_phrases(transcript):
        print("    ✗ Opt-out detected during call")
        checker.handle_opt_out(phone, transcript, call_id)
        checker.auto_disposition(
            call_id=call_id,
            phone=phone,
            violation_type="OPT_OUT",
            reason="Customer requested removal during call",
            duration_seconds=45
        )
        print("    → Call terminated, number added to DNC")
    else:
        print("    ✓ Call completed normally")


if __name__ == "__main__":
    print("=" * 60)
    print("NeuralSync - Compliance Module Examples")
    print("=" * 60)

    # Run all examples
    example_pre_call_check()
    example_tcpa_time_check()
    example_add_to_dnc()
    example_opt_out_detection()
    example_full_call_flow()
    example_compliance_stats()
    example_dnc_management()

    print("\n" + "=" * 60)
    print("All examples completed!")
    print("=" * 60)
