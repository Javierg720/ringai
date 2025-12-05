"""
Sonus AI - Compliance Integration Example
Shows how to integrate ComplianceChecker with SignalWire for production calls.
"""

import asyncio
import logging
from typing import Optional
from sonus_ai.core.compliance import get_compliance_checker
from sonus_ai.core.signalwire_manager import get_signalwire_manager

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

log = logging.getLogger(__name__)


class ComplianceAwareDialer:
    """
    Production dialer with built-in compliance checking.
    Integrates ComplianceChecker with SignalWire for safe outbound calling.
    """

    def __init__(self):
        self.compliance = get_compliance_checker()
        self.signalwire = get_signalwire_manager()
        self.active_calls = {}

    async def make_compliant_call(
        self,
        phone: str,
        endpoint: str,
        exten: str,
        context: str = "sonus-bot",
        call_id: Optional[str] = None
    ) -> tuple[bool, str, Optional[dict]]:
        """
        Make an outbound call with full compliance checking.

        Args:
            phone: Phone number to call
            endpoint: SIP endpoint to use
            exten: Extension to dial
            context: Dialplan context
            call_id: Optional call identifier

        Returns:
            (success, reason, response) tuple
        """
        call_id = call_id or f"call-{phone}-{asyncio.get_event_loop().time()}"

        log.info(f"Attempting compliant call to {phone} (ID: {call_id})")

        # Step 1: Run compliance checks
        allowed, reason = self.compliance.check_number(phone)

        if not allowed:
            log.warning(f"Compliance check failed for {phone}: {reason}")

            # Auto-disposition the blocked call
            self.compliance.auto_disposition(
                call_id=call_id,
                phone=phone,
                violation_type="PRE_CALL_BLOCK",
                reason=reason,
                duration_seconds=0
            )

            return False, f"Compliance block: {reason}", None

        # Step 2: All compliance checks passed, make the call
        log.info(f"Compliance check passed for {phone}, originating call...")

        try:
            response = await self.signalwire.originate(
                endpoint=phone,
                variables={
                    "CALL_ID": call_id,
                    "COMPLIANCE_CHECKED": "true"
                }
            )

            if response.get("success") or response.get("call_sid"):
                self.active_calls[call_id] = {
                    "phone": phone,
                    "call_sid": response.get("call_sid"),
                    "started_at": asyncio.get_event_loop().time()
                }
                log.info(f"Call originated successfully to {phone}")
                return True, "Call originated", response
            else:
                log.error(f"Call origination failed: {response}")
                return False, f"SignalWire error: {response.get('error', 'Unknown')}", response

        except Exception as e:
            log.error(f"Exception during call origination: {e}")
            return False, f"Exception: {str(e)}", None

    async def monitor_call_for_optout(
        self,
        call_id: str,
        transcript_chunk: str
    ):
        """
        Monitor ongoing call transcript for opt-out phrases.

        Args:
            call_id: Call identifier
            transcript_chunk: New transcript chunk to analyze
        """
        if call_id not in self.active_calls:
            log.warning(f"Call {call_id} not found in active calls")
            return

        # Check for opt-out phrases
        if self.compliance.check_opt_out_phrases(transcript_chunk):
            log.warning(f"Opt-out detected in call {call_id}")

            call_info = self.active_calls[call_id]
            phone = call_info["phone"]

            # Handle the opt-out
            self.compliance.handle_opt_out(
                phone=phone,
                transcript=transcript_chunk,
                call_id=call_id
            )

            # Auto-disposition
            duration = int(asyncio.get_event_loop().time() - call_info["started_at"])
            self.compliance.auto_disposition(
                call_id=call_id,
                phone=phone,
                violation_type="OPT_OUT",
                reason="Opt-out requested during call",
                duration_seconds=duration
            )

            # Hangup the call
            log.info(f"Terminating call {call_id} due to opt-out")
            # Hangup via SignalWire using call_sid
            if call_id in self.active_calls:
                call_sid = self.active_calls[call_id].get("call_sid")
                if call_sid:
                    await self.signalwire.hangup(call_sid)

    def end_call(self, call_id: str):
        """Mark call as ended"""
        if call_id in self.active_calls:
            del self.active_calls[call_id]
            log.info(f"Call {call_id} ended")


async def example_campaign_dialer():
    """
    Example: Batch dialing with compliance checking.
    """
    print("\n=== Campaign Dialer with Compliance ===\n")

    dialer = ComplianceAwareDialer()

    # List of numbers to call
    campaign_list = [
        {"phone": "2125551234", "name": "John (NYC)"},
        {"phone": "4155555678", "name": "Jane (SF)"},
        {"phone": "5551234567", "name": "Bob (Unknown)"},
    ]

    results = {
        "attempted": 0,
        "connected": 0,
        "blocked": 0,
        "failed": 0
    }

    for contact in campaign_list:
        results["attempted"] += 1

        print(f"Dialing {contact['name']} at {contact['phone']}...")

        success, reason, response = await dialer.make_compliant_call(
            phone=contact["phone"],
            endpoint="bot-trunk",
            exten=contact["phone"],
            context="sonus-bot"
        )

        if success:
            print(f"  ✓ Call connected: {reason}")
            results["connected"] += 1
        elif "Compliance" in reason:
            print(f"  ✗ Compliance block: {reason}")
            results["blocked"] += 1
        else:
            print(f"  ✗ Failed: {reason}")
            results["failed"] += 1

        print()

    # Print summary
    print("Campaign Summary:")
    print(f"  Total attempted: {results['attempted']}")
    print(f"  Connected: {results['connected']}")
    print(f"  Blocked (compliance): {results['blocked']}")
    print(f"  Failed (technical): {results['failed']}")


async def example_live_monitoring():
    """
    Example: Monitor live call for opt-out.
    """
    print("\n=== Live Call Monitoring ===\n")

    dialer = ComplianceAwareDialer()

    # Simulate call in progress
    call_id = "call-monitor-001"
    phone = "5559998888"

    # Add to active calls (simulated)
    dialer.active_calls[call_id] = {
        "phone": phone,
        "started_at": asyncio.get_event_loop().time()
    }

    print(f"Monitoring call {call_id} to {phone}...")

    # Simulate transcript chunks
    transcript_chunks = [
        "Hello, this is regarding your account.",
        "Yes, I understand. Can you tell me more?",
        "Actually, I'm not interested. Please don't call me again.",
    ]

    for i, chunk in enumerate(transcript_chunks, 1):
        print(f"\n  Transcript chunk {i}: \"{chunk}\"")
        await dialer.monitor_call_for_optout(call_id, chunk)
        await asyncio.sleep(0.1)

    dialer.end_call(call_id)


async def example_schedule_aware_dialer():
    """
    Example: Smart dialer that respects time zones.
    """
    print("\n=== Schedule-Aware Dialer ===\n")

    checker = get_compliance_checker()

    # Test calls across time zones
    test_calls = [
        ("2125551234", "New York"),
        ("3125552345", "Chicago"),
        ("7205553456", "Denver"),
        ("4155554567", "San Francisco"),
    ]

    print("Checking calling hours for various time zones:\n")

    for phone, city in test_calls:
        tz = checker.get_timezone_for_number(phone)
        in_hours = checker.is_calling_hours(phone)

        if in_hours:
            print(f"  ✓ {city:15} ({phone}): Ready to call ({tz})")
        else:
            print(f"  ✗ {city:15} ({phone}): Outside hours ({tz})")
            print(f"     → Call will be queued for later")


if __name__ == "__main__":
    print("=" * 70)
    print("Sonus AI - Compliance Integration Examples")
    print("=" * 70)

    # Run async examples
    asyncio.run(example_campaign_dialer())
    asyncio.run(example_live_monitoring())
    asyncio.run(example_schedule_aware_dialer())

    print("\n" + "=" * 70)
    print("All integration examples completed!")
    print("=" * 70)
