"""
Sonus AI - Compliance Checker
Real-time DNC list checking, TCPA compliance (8am-9pm local time), and opt-out tracking.
Production-grade compliance enforcement for outbound calling.
"""

import re
import logging
from datetime import datetime, time
from typing import Tuple, Optional, List
from dataclasses import dataclass
import pytz

from utils.storage import get_db

log = logging.getLogger(__name__)


# US Area Code to Timezone Mapping (Major area codes)
AREA_CODE_TIMEZONES = {
    # Eastern Time (ET)
    "201": "America/New_York",
    "202": "America/New_York",
    "203": "America/New_York",
    "205": "America/New_York",
    "207": "America/New_York",
    "212": "America/New_York",
    "215": "America/New_York",
    "216": "America/New_York",
    "229": "America/New_York",
    "231": "America/New_York",
    "234": "America/New_York",
    "239": "America/New_York",
    "240": "America/New_York",
    "248": "America/New_York",
    "251": "America/New_York",
    "252": "America/New_York",
    "256": "America/New_York",
    "267": "America/New_York",
    "269": "America/New_York",
    "276": "America/New_York",
    "301": "America/New_York",
    "302": "America/New_York",
    "304": "America/New_York",
    "305": "America/New_York",
    "313": "America/New_York",
    "315": "America/New_York",
    "321": "America/New_York",
    "323": "America/New_York",
    "330": "America/New_York",
    "336": "America/New_York",
    "347": "America/New_York",
    "351": "America/New_York",
    "352": "America/New_York",
    "386": "America/New_York",
    "404": "America/New_York",
    "407": "America/New_York",
    "410": "America/New_York",
    "412": "America/New_York",
    "413": "America/New_York",
    "414": "America/New_York",
    "419": "America/New_York",
    "423": "America/New_York",
    "434": "America/New_York",
    "440": "America/New_York",
    "443": "America/New_York",
    "470": "America/New_York",
    "475": "America/New_York",
    "478": "America/New_York",
    "484": "America/New_York",
    "508": "America/New_York",
    "513": "America/New_York",
    "517": "America/New_York",
    "518": "America/New_York",
    "540": "America/New_York",
    "551": "America/New_York",
    "561": "America/New_York",
    "570": "America/New_York",
    "571": "America/New_York",
    "585": "America/New_York",
    "586": "America/New_York",
    "603": "America/New_York",
    "607": "America/New_York",
    "609": "America/New_York",
    "610": "America/New_York",
    "614": "America/New_York",
    "617": "America/New_York",
    "631": "America/New_York",
    "646": "America/New_York",
    "678": "America/New_York",
    "680": "America/New_York",
    "689": "America/New_York",
    "704": "America/New_York",
    "706": "America/New_York",
    "716": "America/New_York",
    "718": "America/New_York",
    "727": "America/New_York",
    "732": "America/New_York",
    "734": "America/New_York",
    "740": "America/New_York",
    "754": "America/New_York",
    "757": "America/New_York",
    "762": "America/New_York",
    "772": "America/New_York",
    "774": "America/New_York",
    "781": "America/New_York",
    "786": "America/New_York",
    "802": "America/New_York",
    "803": "America/New_York",
    "804": "America/New_York",
    "810": "America/New_York",
    "813": "America/New_York",
    "828": "America/New_York",
    "850": "America/New_York",
    "856": "America/New_York",
    "857": "America/New_York",
    "859": "America/New_York",
    "860": "America/New_York",
    "862": "America/New_York",
    "863": "America/New_York",
    "864": "America/New_York",
    "865": "America/New_York",
    "908": "America/New_York",
    "910": "America/New_York",
    "912": "America/New_York",
    "914": "America/New_York",
    "919": "America/New_York",
    "920": "America/New_York",
    "929": "America/New_York",
    "937": "America/New_York",
    "941": "America/New_York",
    "947": "America/New_York",
    "954": "America/New_York",
    "973": "America/New_York",
    "980": "America/New_York",
    "989": "America/New_York",
    # Central Time (CT)
    "205": "America/Chicago",
    "210": "America/Chicago",
    "214": "America/Chicago",
    "217": "America/Chicago",
    "218": "America/Chicago",
    "219": "America/Chicago",
    "224": "America/Chicago",
    "225": "America/Chicago",
    "228": "America/Chicago",
    "251": "America/Chicago",
    "254": "America/Chicago",
    "256": "America/Chicago",
    "260": "America/Chicago",
    "262": "America/Chicago",
    "281": "America/Chicago",
    "309": "America/Chicago",
    "312": "America/Chicago",
    "314": "America/Chicago",
    "316": "America/Chicago",
    "318": "America/Chicago",
    "319": "America/Chicago",
    "331": "America/Chicago",
    "334": "America/Chicago",
    "337": "America/Chicago",
    "346": "America/Chicago",
    "361": "America/Chicago",
    "402": "America/Chicago",
    "405": "America/Chicago",
    "409": "America/Chicago",
    "414": "America/Chicago",
    "417": "America/Chicago",
    "430": "America/Chicago",
    "432": "America/Chicago",
    "469": "America/Chicago",
    "479": "America/Chicago",
    "501": "America/Chicago",
    "504": "America/Chicago",
    "507": "America/Chicago",
    "512": "America/Chicago",
    "515": "America/Chicago",
    "563": "America/Chicago",
    "573": "America/Chicago",
    "574": "America/Chicago",
    "575": "America/Chicago",
    "580": "America/Chicago",
    "608": "America/Chicago",
    "612": "America/Chicago",
    "615": "America/Chicago",
    "618": "America/Chicago",
    "620": "America/Chicago",
    "630": "America/Chicago",
    "636": "America/Chicago",
    "641": "America/Chicago",
    "651": "America/Chicago",
    "660": "America/Chicago",
    "662": "America/Chicago",
    "682": "America/Chicago",
    "701": "America/Chicago",
    "708": "America/Chicago",
    "712": "America/Chicago",
    "713": "America/Chicago",
    "715": "America/Chicago",
    "731": "America/Chicago",
    "737": "America/Chicago",
    "763": "America/Chicago",
    "773": "America/Chicago",
    "785": "America/Chicago",
    "806": "America/Chicago",
    "815": "America/Chicago",
    "817": "America/Chicago",
    "832": "America/Chicago",
    "847": "America/Chicago",
    "872": "America/Chicago",
    "901": "America/Chicago",
    "903": "America/Chicago",
    "913": "America/Chicago",
    "915": "America/Chicago",
    "918": "America/Chicago",
    "920": "America/Chicago",
    "936": "America/Chicago",
    "940": "America/Chicago",
    "952": "America/Chicago",
    "956": "America/Chicago",
    "972": "America/Chicago",
    "979": "America/Chicago",
    "985": "America/Chicago",
    # Mountain Time (MT)
    "303": "America/Denver",
    "307": "America/Denver",
    "385": "America/Denver",
    "406": "America/Denver",
    "480": "America/Denver",
    "505": "America/Denver",
    "520": "America/Denver",
    "602": "America/Denver",
    "623": "America/Denver",
    "702": "America/Denver",
    "719": "America/Denver",
    "720": "America/Denver",
    "801": "America/Denver",
    "928": "America/Denver",
    "970": "America/Denver",
    # Pacific Time (PT)
    "206": "America/Los_Angeles",
    "209": "America/Los_Angeles",
    "213": "America/Los_Angeles",
    "253": "America/Los_Angeles",
    "310": "America/Los_Angeles",
    "323": "America/Los_Angeles",
    "360": "America/Los_Angeles",
    "408": "America/Los_Angeles",
    "415": "America/Los_Angeles",
    "424": "America/Los_Angeles",
    "425": "America/Los_Angeles",
    "442": "America/Los_Angeles",
    "503": "America/Los_Angeles",
    "510": "America/Los_Angeles",
    "530": "America/Los_Angeles",
    "541": "America/Los_Angeles",
    "559": "America/Los_Angeles",
    "562": "America/Los_Angeles",
    "619": "America/Los_Angeles",
    "626": "America/Los_Angeles",
    "628": "America/Los_Angeles",
    "650": "America/Los_Angeles",
    "657": "America/Los_Angeles",
    "661": "America/Los_Angeles",
    "669": "America/Los_Angeles",
    "707": "America/Los_Angeles",
    "714": "America/Los_Angeles",
    "747": "America/Los_Angeles",
    "760": "America/Los_Angeles",
    "805": "America/Los_Angeles",
    "818": "America/Los_Angeles",
    "831": "America/Los_Angeles",
    "858": "America/Los_Angeles",
    "909": "America/Los_Angeles",
    "916": "America/Los_Angeles",
    "925": "America/Los_Angeles",
    "949": "America/Los_Angeles",
    "951": "America/Los_Angeles",
    # Alaska Time (AKT)
    "907": "America/Anchorage",
    # Hawaii-Aleutian Time (HAT)
    "808": "Pacific/Honolulu",
}

# Opt-out phrases (case-insensitive regex patterns)
OPT_OUT_PATTERNS = [
    r"\bremove\s+me\b",
    r"\bstop\s+calling\b",
    r"\bdo\s+not\s+call\b",
    r"\bdon'?t\s+call\b",
    r"\btake\s+me\s+off\b",
    r"\bunsubscribe\b",
    r"\bopt\s+out\b",
    r"\bno\s+more\s+calls\b",
    r"\bnever\s+call\b",
    r"\bquit\s+calling\b",
    r"\bleave\s+me\s+alone\b",
    r"\bnot\s+interested\b.*\bstop\b",
    r"\bstop\b.*\bcalling\b",
]


@dataclass
class ComplianceResult:
    """Result of compliance check"""

    allowed: bool
    reason: str
    violation_type: Optional[str] = None


class ComplianceChecker:
    """
    Production-grade compliance checker for outbound calling.
    Enforces DNC lists, TCPA time restrictions, and opt-out tracking.
    """

    def __init__(self):
        """Initialize compliance checker"""
        self.calling_hours_start = time(8, 0)  # 8:00 AM
        self.calling_hours_end = time(21, 0)  # 9:00 PM
        log.info("ComplianceChecker initialized")

    def normalize_phone(self, phone: str) -> str:
        """
        Normalize phone number to E.164 format (or 10-digit)
        Removes all non-numeric characters
        """
        cleaned = re.sub(r"\D", "", phone)

        # Handle US numbers
        if len(cleaned) == 10:
            return cleaned
        elif len(cleaned) == 11 and cleaned.startswith("1"):
            return cleaned[1:]  # Remove country code

        return cleaned

    def extract_area_code(self, phone: str) -> Optional[str]:
        """Extract area code from normalized phone number"""
        normalized = self.normalize_phone(phone)
        if len(normalized) >= 3:
            return normalized[:3]
        return None

    def get_timezone_for_number(self, phone: str) -> str:
        """
        Get timezone for phone number based on area code.
        Returns timezone string (e.g., 'America/New_York') or default 'America/New_York'
        """
        area_code = self.extract_area_code(phone)

        if not area_code:
            log.warning(f"Could not extract area code from {phone}, defaulting to ET")
            return "America/New_York"

        timezone = AREA_CODE_TIMEZONES.get(area_code)

        if not timezone:
            log.warning(f"Unknown area code {area_code}, defaulting to ET")
            return "America/New_York"

        return timezone

    def is_calling_hours(self, phone: str) -> bool:
        """
        Check if current time is within TCPA calling hours (8am-9pm)
        for the phone number's local timezone.

        Returns:
            True if within calling hours, False otherwise
        """
        try:
            tz_name = self.get_timezone_for_number(phone)
            tz = pytz.timezone(tz_name)
            local_time = datetime.now(tz).time()

            is_valid = self.calling_hours_start <= local_time <= self.calling_hours_end

            log.debug(
                f"Calling hours check for {phone}: "
                f"TZ={tz_name}, Local={local_time.strftime('%H:%M')}, Valid={is_valid}"
            )

            return is_valid

        except Exception as e:
            # FAIL-CLOSED: Block call if calling hours check fails (TCPA liability)
            log.error(
                f"COMPLIANCE FAIL-CLOSED: Error checking calling hours for {phone}: {e} - BLOCKING CALL"
            )
            return False

    def is_on_dnc(self, phone: str) -> Tuple[bool, Optional[str]]:
        """
        Check if phone number is on the DNC list.

        Returns:
            (is_on_dnc, reason) tuple
        """
        normalized = self.normalize_phone(phone)

        try:
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT reason, added_by, added_at FROM dnc_list WHERE phone = ?",
                    (normalized,),
                )
                row = cursor.fetchone()

                if row:
                    reason = row["reason"] or "On DNC list"
                    added_by = (
                        row["added_by"] if "added_by" in row.keys() else "unknown"
                    )
                    log.debug(
                        f"DNC hit for {normalized}: reason={reason}, added_by={added_by}"
                    )
                    return True, reason
                return False, None

        except Exception as e:
            # FAIL-CLOSED: Block call if DNC check fails (TCPA liability)
            log.error(
                f"COMPLIANCE FAIL-CLOSED: Error checking DNC list for {phone}: {e} - BLOCKING CALL"
            )
            return True, f"Database error (fail-closed): {e}"

    def log_dnc_check_audit(
        self,
        phone: str,
        is_blocked: bool,
        reason: Optional[str] = None,
        campaign_id: Optional[str] = None,
        lead_id: Optional[str] = None,
    ) -> None:
        """
        Log a DNC check to the compliance audit trail.

        All DNC checks should be logged for TCPA compliance documentation.
        This creates an audit trail that can be used to demonstrate
        due diligence in DNC compliance.

        Args:
            phone: Phone number that was checked
            is_blocked: Whether the number was blocked
            reason: Reason for the block (if blocked)
            campaign_id: Associated campaign ID
            lead_id: Associated lead ID
        """
        normalized = self.normalize_phone(phone)

        try:
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()

                violation_type = "DNC_BLOCKED" if is_blocked else "DNC_CHECK_PASSED"
                violation_reason = (
                    reason if is_blocked else "Number not on DNC list - call allowed"
                )
                call_id = None
                if campaign_id or lead_id:
                    call_id = f"campaign_{campaign_id or 'unknown'}_lead_{lead_id or 'unknown'}"

                cursor.execute(
                    """
                    INSERT INTO compliance_violations
                    (phone, violation_type, violation_reason, call_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    (normalized, violation_type, violation_reason, call_id),
                )

            log.debug(f"DNC audit logged: {normalized} - {violation_type}")

        except Exception as e:
            log.error(f"Error logging DNC audit for {phone}: {e}")

    def check_number(self, phone: str) -> Tuple[bool, str]:
        """
        Comprehensive compliance check for a phone number.
        Checks DNC list and calling hours.

        Returns:
            (allowed, reason) tuple
        """
        normalized = self.normalize_phone(phone)

        # Check DNC list first
        on_dnc, dnc_reason = self.is_on_dnc(normalized)
        if on_dnc:
            log.warning(f"DNC violation for {normalized}: {dnc_reason}")
            self._log_violation(normalized, "DNC_LISTED", dnc_reason or "On DNC list")
            return False, f"DNC: {dnc_reason or 'On DNC list'}"

        # Check TCPA calling hours
        if not self.is_calling_hours(normalized):
            tz_name = self.get_timezone_for_number(normalized)
            tz = pytz.timezone(tz_name)
            local_time = datetime.now(tz).strftime("%I:%M %p %Z")

            reason = f"Outside calling hours (8am-9pm). Local time: {local_time}"
            log.warning(f"TCPA violation for {normalized}: {reason}")
            self._log_violation(normalized, "TCPA_TIME", reason)
            return False, reason

        # All checks passed
        log.info(f"Compliance check passed for {normalized}")
        return True, "OK"

    def add_to_dnc(self, phone: str, reason: str, added_by: str = "system"):
        """
        Add phone number to DNC list.

        Args:
            phone: Phone number to add
            reason: Reason for DNC listing
            added_by: Who/what added this number
        """
        normalized = self.normalize_phone(phone)

        try:
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT OR REPLACE INTO dnc_list (phone, reason, added_by)
                    VALUES (?, ?, ?)
                    """,
                    (normalized, reason, added_by),
                )

            log.info(f"Added {normalized} to DNC list: {reason}")

            # Log the DNC addition to audit trail
            self._log_violation(
                normalized, "DNC_ADDED", f"Added to DNC: {reason} (by {added_by})"
            )

        except Exception as e:
            log.error(f"Error adding {phone} to DNC: {e}")
            raise

    def register_dnc_request(
        self,
        phone: str,
        request_source: str = "customer_request",
        call_id: Optional[str] = None,
        transcript_snippet: Optional[str] = None,
    ) -> bool:
        """
        Register a DNC request from any source.

        Use this method when:
        - A customer verbally requests to be removed during a call
        - A customer sends an SMS with "STOP"
        - A customer fills out a web form requesting removal
        - An agent manually marks a number as DNC

        This method:
        1. Adds the number to the DNC list
        2. Logs the request for compliance audit trail
        3. Records any transcript evidence if available

        Args:
            phone: Phone number to add to DNC
            request_source: Source of the request (customer_request, sms_stop,
                          web_form, agent_manual, opt_out_detected)
            call_id: Optional call ID where request was made
            transcript_snippet: Optional transcript snippet with the request

        Returns:
            True if successfully registered, False otherwise
        """
        normalized = self.normalize_phone(phone)

        try:
            # Add to DNC list
            self.add_to_dnc(
                phone=normalized,
                reason=f"DNC request via {request_source}",
                added_by=request_source,
            )

            # Log the request with details
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()

                # Log to opt_outs table if we have transcript evidence
                if transcript_snippet:
                    cursor.execute(
                        """
                        INSERT INTO opt_outs
                        (phone, transcript_snippet, detected_phrase, call_id)
                        VALUES (?, ?, ?, ?)
                        """,
                        (normalized, transcript_snippet, request_source, call_id),
                    )

                # Log to compliance_violations for audit trail
                cursor.execute(
                    """
                    INSERT INTO compliance_violations
                    (phone, violation_type, violation_reason, call_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        normalized,
                        "DNC_REQUEST_REGISTERED",
                        f"DNC request registered via {request_source}",
                        call_id,
                    ),
                )

            log.info(f"DNC request registered for {normalized} via {request_source}")
            return True

        except Exception as e:
            log.error(f"Error registering DNC request for {phone}: {e}")
            return False

    def remove_from_dnc(self, phone: str):
        """
        Remove phone number from DNC list.

        Args:
            phone: Phone number to remove
        """
        normalized = self.normalize_phone(phone)

        try:
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM dnc_list WHERE phone = ?", (normalized,))

                if cursor.rowcount > 0:
                    log.info(f"Removed {normalized} from DNC list")
                else:
                    log.warning(f"{normalized} not found in DNC list")

        except Exception as e:
            log.error(f"Error removing {phone} from DNC: {e}")
            raise

    def check_opt_out_phrases(self, transcript: str) -> bool:
        """
        Check if transcript contains opt-out phrases.

        Args:
            transcript: Call transcript to analyze

        Returns:
            True if opt-out phrase detected, False otherwise
        """
        if not transcript:
            return False

        transcript_lower = transcript.lower()

        for pattern in OPT_OUT_PATTERNS:
            match = re.search(pattern, transcript_lower, re.IGNORECASE)
            if match:
                detected_phrase = match.group(0)
                log.warning(f"Opt-out phrase detected: '{detected_phrase}'")
                return True

        return False

    def handle_opt_out(
        self, phone: str, transcript: str, call_id: Optional[str] = None
    ):
        """
        Handle opt-out request from transcript.
        Adds to DNC and logs the opt-out.

        Args:
            phone: Phone number that opted out
            transcript: Full transcript containing opt-out
            call_id: Optional call identifier
        """
        normalized = self.normalize_phone(phone)

        # Find the specific phrase
        detected_phrase = None
        transcript_lower = transcript.lower()

        for pattern in OPT_OUT_PATTERNS:
            match = re.search(pattern, transcript_lower, re.IGNORECASE)
            if match:
                detected_phrase = match.group(0)
                break

        # Extract snippet around the phrase (100 chars before/after)
        snippet = transcript[:200] if len(transcript) > 200 else transcript

        try:
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()

                # Log opt-out
                cursor.execute(
                    """
                    INSERT INTO opt_outs
                    (phone, transcript_snippet, detected_phrase, call_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    (normalized, snippet, detected_phrase, call_id),
                )

            # Add to DNC
            self.add_to_dnc(
                normalized,
                f"Opt-out requested: '{detected_phrase}'",
                added_by="auto_opt_out",
            )

            log.warning(f"Opt-out processed for {normalized}: '{detected_phrase}'")

        except Exception as e:
            log.error(f"Error handling opt-out for {phone}: {e}")
            raise

    def auto_disposition(
        self,
        call_id: str,
        phone: str,
        violation_type: str,
        reason: str,
        duration_seconds: int = 0,
    ):
        """
        Auto-disposition a call due to compliance failure.

        Args:
            call_id: Unique call identifier
            phone: Phone number
            violation_type: Type of violation (DNC, TCPA_TIME, OPT_OUT)
            reason: Detailed reason
            duration_seconds: Call duration in seconds
        """
        normalized = self.normalize_phone(phone)

        try:
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT OR REPLACE INTO call_dispositions
                    (call_id, phone, disposition, reason, duration_seconds)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        call_id,
                        normalized,
                        f"COMPLIANCE_{violation_type}",
                        reason,
                        duration_seconds,
                    ),
                )

            log.info(f"Auto-dispositioned {call_id} for {normalized}: {violation_type}")

        except Exception as e:
            log.error(f"Error auto-dispositioning call {call_id}: {e}")
            raise

    def _log_violation(
        self,
        phone: str,
        violation_type: str,
        reason: str,
        call_id: Optional[str] = None,
    ):
        """
        Internal method to log compliance violations.

        Args:
            phone: Phone number
            violation_type: Type of violation
            reason: Reason for violation
            call_id: Optional call ID
        """
        try:
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO compliance_violations
                    (phone, violation_type, violation_reason, call_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    (phone, violation_type, reason, call_id),
                )
        except Exception as e:
            log.error(f"Error logging violation: {e}")

    def get_dnc_list(self, limit: int = 100, offset: int = 0) -> List[dict]:
        """
        Get DNC list entries.

        Args:
            limit: Maximum number of entries to return
            offset: Offset for pagination

        Returns:
            List of DNC entries as dictionaries
        """
        try:
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT phone, reason, added_at, added_by
                    FROM dnc_list
                    ORDER BY added_at DESC
                    LIMIT ? OFFSET ?
                    """,
                    (limit, offset),
                )

                return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            log.error(f"Error fetching DNC list: {e}")
            return []

    def get_violation_stats(self) -> dict:
        """
        Get compliance violation statistics.

        Returns:
            Dictionary with violation counts by type
        """
        try:
            db = get_db()
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT violation_type, COUNT(*) as count
                    FROM compliance_violations
                    GROUP BY violation_type
                    """
                )

                stats = {
                    row["violation_type"]: row["count"] for row in cursor.fetchall()
                }

                # Get total DNC entries
                cursor.execute("SELECT COUNT(*) as count FROM dnc_list")
                stats["total_dnc"] = cursor.fetchone()["count"]

                # Get total opt-outs
                cursor.execute("SELECT COUNT(*) as count FROM opt_outs")
                stats["total_opt_outs"] = cursor.fetchone()["count"]

                return stats

        except Exception as e:
            log.error(f"Error fetching violation stats: {e}")
            return {}


# Singleton instance
_compliance_checker: Optional[ComplianceChecker] = None


def get_compliance_checker() -> ComplianceChecker:
    """Get or create ComplianceChecker singleton"""
    global _compliance_checker
    if _compliance_checker is None:
        _compliance_checker = ComplianceChecker()
    return _compliance_checker
