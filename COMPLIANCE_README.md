# Synergy AI - Compliance Module

Production-grade compliance checker for outbound calling with DNC list management, TCPA enforcement, and opt-out tracking.

## Files Created

### Core Module
- `/synergy_ai/core/compliance.py` (551 lines)
  - Main compliance checker implementation
  - DNC list checking
  - TCPA time enforcement (8am-9pm local time)
  - Opt-out phrase detection
  - Auto-disposition for compliance failures

### Storage Layer
- `/synergy_ai/utils/storage.py` (116 lines)
  - SQLite database management
  - DNC list storage
  - Compliance violation logging
  - Call disposition tracking

### Database
- `/synergy_ai/data/synergy.db`
  - SQLite database with 4 tables:
    - `dnc_list` - Do Not Call registry
    - `opt_outs` - Opt-out request tracking
    - `compliance_violations` - Violation log
    - `call_dispositions` - Call outcome tracking

## Features

### 1. DNC (Do Not Call) List Management
```python
from synergy_ai.core.compliance import get_compliance_checker

checker = get_compliance_checker()

# Add number to DNC
checker.add_to_dnc("5551234567", "Customer requested", "support_team")

# Check if number is on DNC
on_dnc, reason = checker.is_on_dnc("5551234567")

# Remove from DNC
checker.remove_from_dnc("5551234567")
```

### 2. TCPA Compliance (8am-9pm Local Time)
```python
# Check if within calling hours for number's timezone
is_valid = checker.is_calling_hours("2125551234")  # NYC number

# Get timezone for any US number
timezone = checker.get_timezone_for_number("4155551234")  # Returns: America/Los_Angeles
```

**Area Code Coverage:**
- Eastern Time: 120+ area codes
- Central Time: 80+ area codes
- Mountain Time: 15+ area codes
- Pacific Time: 30+ area codes
- Alaska Time: 1 area code
- Hawaii Time: 1 area code

### 3. Opt-Out Phrase Detection
```python
# Check transcript for opt-out phrases
transcript = "Please remove me from your calling list"
has_opt_out = checker.check_opt_out_phrases(transcript)

# Handle opt-out (adds to DNC automatically)
checker.handle_opt_out(
    phone="5551234567",
    transcript=transcript,
    call_id="call-12345"
)
```

**Detected Phrases:**
- "remove me"
- "stop calling"
- "do not call"
- "don't call"
- "take me off"
- "unsubscribe"
- "opt out"
- "no more calls"
- "never call"
- "quit calling"
- "leave me alone"
- "not interested...stop"

### 4. Comprehensive Compliance Check
```python
# Single method checks both DNC and calling hours
allowed, reason = checker.check_number("5551234567")

if allowed:
    # Proceed with call
    print("Call allowed")
else:
    # Block call and log violation
    print(f"Blocked: {reason}")
```

### 5. Auto-Disposition
```python
# Automatically disposition blocked calls
checker.auto_disposition(
    call_id="call-12345",
    phone="5551234567",
    violation_type="TCPA_TIME",
    reason="Outside calling hours",
    duration_seconds=0
)
```

## Integration with SIP Manager

```python
from synergy_ai.core.compliance import get_compliance_checker
from synergy_ai.core.sip_manager import get_sip_manager

async def make_compliant_call(phone: str):
    checker = get_compliance_checker()
    sip = get_sip_manager()

    # Pre-call compliance check
    allowed, reason = checker.check_number(phone)

    if not allowed:
        print(f"Call blocked: {reason}")
        checker.auto_disposition(
            call_id=f"call-{phone}",
            phone=phone,
            violation_type="PRE_CALL_BLOCK",
            reason=reason,
            duration_seconds=0
        )
        return False

    # Make the call
    response = await sip.originate(
        endpoint="bot-trunk",
        exten=phone,
        context="synergy-bot"
    )

    return response.get("Response") == "Success"
```

## Database Schema

### dnc_list
- `id` - Primary key
- `phone` - Normalized phone number (unique)
- `reason` - Why number was added
- `added_at` - Timestamp
- `added_by` - Who/what added it

### opt_outs
- `id` - Primary key
- `phone` - Phone number
- `transcript_snippet` - Context of opt-out
- `detected_phrase` - Specific phrase detected
- `call_id` - Associated call
- `opted_out_at` - Timestamp

### compliance_violations
- `id` - Primary key
- `phone` - Phone number
- `violation_type` - Type (DNC_LISTED, TCPA_TIME, etc.)
- `violation_reason` - Details
- `call_id` - Associated call
- `detected_at` - Timestamp

### call_dispositions
- `id` - Primary key
- `call_id` - Unique call identifier
- `phone` - Phone number
- `disposition` - Outcome (COMPLIANCE_DNC, COMPLIANCE_TCPA_TIME, etc.)
- `reason` - Details
- `duration_seconds` - Call duration
- `created_at` - Timestamp

## Statistics & Reporting

```python
# Get violation statistics
stats = checker.get_violation_stats()
print(f"Total DNC entries: {stats['total_dnc']}")
print(f"Total opt-outs: {stats['total_opt_outs']}")
print(f"TCPA violations: {stats.get('TCPA_TIME', 0)}")

# Get DNC list with pagination
dnc_entries = checker.get_dnc_list(limit=50, offset=0)
for entry in dnc_entries:
    print(f"{entry['phone']}: {entry['reason']}")
```

## API Reference

### ComplianceChecker Class

#### Methods

- `check_number(phone: str) -> tuple[bool, str]`
  - Comprehensive compliance check
  - Returns: (allowed, reason)

- `add_to_dnc(phone: str, reason: str, added_by: str = "system")`
  - Add number to DNC list

- `remove_from_dnc(phone: str)`
  - Remove number from DNC list

- `is_on_dnc(phone: str) -> tuple[bool, Optional[str]]`
  - Check if number is on DNC
  - Returns: (is_on_dnc, reason)

- `is_calling_hours(phone: str) -> bool`
  - Check TCPA calling hours (8am-9pm local)

- `get_timezone_for_number(phone: str) -> str`
  - Get timezone for area code
  - Returns: timezone string (e.g., "America/New_York")

- `check_opt_out_phrases(transcript: str) -> bool`
  - Detect opt-out phrases in text
  - Returns: True if opt-out detected

- `handle_opt_out(phone: str, transcript: str, call_id: str = None)`
  - Process opt-out request
  - Automatically adds to DNC

- `auto_disposition(call_id: str, phone: str, violation_type: str, reason: str, duration_seconds: int = 0)`
  - Auto-disposition compliance failures

- `get_dnc_list(limit: int = 100, offset: int = 0) -> List[dict]`
  - Retrieve DNC entries with pagination

- `get_violation_stats() -> dict`
  - Get compliance statistics

## Examples

See these files for complete working examples:
- `/synergy_ai/core/compliance_example.py` - Basic usage examples
- `/synergy_ai/core/compliance_integration.py` - Integration with SIP Manager

Run examples:
```bash
cd /home/ubuntu/Desktop/synergy
python3 -m synergy_ai.core.compliance_example
python3 -m synergy_ai.core.compliance_integration
```

## Logging

The module uses Python's logging framework:

```python
import logging

# Enable compliance logging
logging.basicConfig(level=logging.INFO)

# Logs include:
# - Compliance check results
# - DNC additions/removals
# - TCPA violations
# - Opt-out detections
# - Database operations
```

## Production Notes

1. **Thread Safety**: Uses SQLite with connection pooling via context managers
2. **Performance**:
   - DNC lookups: ~1ms (indexed)
   - Timezone lookups: O(1) dictionary lookup
   - Opt-out detection: Compiled regex patterns
3. **Error Handling**: Fail-safe approach - blocks calls on errors
4. **Timezone Data**: Covers 250+ major US area codes
5. **Database**: Auto-initialized on first import

## Requirements

```python
# Required packages
pytz  # For timezone handling
```

Install:
```bash
pip3 install pytz
```

## License & Compliance

This module helps enforce:
- **TCPA (Telephone Consumer Protection Act)**: 8am-9pm local time restrictions
- **DNC (Do Not Call) Registry**: Internal opt-out tracking
- **Consumer Consent**: Opt-out phrase detection and automatic DNC addition

**Note**: This module provides tools for compliance but does not guarantee legal compliance. Consult with legal counsel for complete TCPA/DNC compliance requirements.
