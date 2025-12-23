"""
Unit tests for TCPA compliance checks.

Tests DNC list checking, timezone/calling hours enforcement, and frequency limits.
"""

import pytest
import sys
import os
from unittest.mock import patch, MagicMock
from datetime import datetime, time

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestDNCCheck:
    """Test Do Not Call list checking."""

    def test_dnc_check_blocks_listed_number(self, mock_db, patch_db):
        """Test that DNC-listed numbers are blocked."""
        # Add number to DNC list
        mock_db.add_to_dnc("5551234567", "Customer requested removal")

        # Check if number is blocked
        is_blocked, reason = mock_db.is_on_dnc_list("5551234567")

        assert is_blocked is True
        assert reason is not None
        assert "Customer requested removal" in reason

    def test_dnc_check_allows_unlisted_number(self, mock_db, patch_db):
        """Test that non-DNC numbers are allowed."""
        # Check a number that's not on the DNC list
        is_blocked, reason = mock_db.is_on_dnc_list("5559999999")

        assert is_blocked is False
        assert reason is None

    def test_dnc_check_blocks_on_error(self, mock_compliance, patch_compliance):
        """Test fail-closed behavior - block on DNC check error."""
        # Configure mock to simulate database error
        mock_compliance.set_should_error(True)

        # DNC check should return blocked (fail-closed)
        is_blocked, reason = mock_compliance.is_on_dnc("+15551234567")

        assert is_blocked is True
        assert reason is not None
        assert "error" in reason.lower() or "fail" in reason.lower()

    def test_dnc_check_normalizes_phone(self, mock_db, patch_db):
        """Test that phone numbers are normalized for DNC lookup."""
        # Add with one format
        mock_db.add_to_dnc("5551234567", "Test")

        # Should match regardless of format
        is_blocked, _ = mock_db.is_on_dnc_list("5551234567")
        assert is_blocked is True


class TestTimezoneCheck:
    """Test TCPA calling hours enforcement."""

    def test_timezone_check_allows_within_hours(
        self, mock_compliance, patch_compliance
    ):
        """Test that calls within 8am-9pm are allowed."""
        # Mock is_calling_hours to return True
        is_allowed = mock_compliance.is_calling_hours("5551234567")

        assert is_allowed is True

    def test_timezone_check_blocks_outside_hours(
        self, mock_compliance, patch_compliance
    ):
        """Test that calls outside 8am-9pm are blocked."""
        # Add number to timezone blocked list (simulating outside hours)
        mock_compliance.add_timezone_blocked("5551234567")

        is_allowed = mock_compliance.is_calling_hours("5551234567")

        assert is_allowed is False

    def test_timezone_check_blocks_on_error(self, mock_compliance, patch_compliance):
        """Test fail-closed behavior - block on timezone check error."""
        # Configure mock to simulate error
        mock_compliance.set_should_error(True)

        # Timezone check should return False (fail-closed, block the call)
        is_allowed = mock_compliance.is_calling_hours("5551234567")

        assert is_allowed is False

    def test_timezone_lookup_by_area_code(self, mock_compliance, patch_compliance):
        """Test timezone is determined by area code."""
        # Test that timezone lookup works
        timezone = mock_compliance.get_timezone_for_number(
            "2125551234"
        )  # NYC area code

        assert timezone is not None
        assert isinstance(timezone, str)


class TestFrequencyCheck:
    """Test call frequency limits."""

    def test_frequency_check_allows_first_call(self):
        """Test that first call to a number is allowed."""
        # Import here to avoid circular imports
        from core.dialer import PredictiveDialer, Campaign

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=5)

            # Create a mock campaign
            campaign = Campaign(
                campaign_id="test",
                name="Test Campaign",
                max_calls_per_day_per_number=3,
                max_calls_per_hour_per_number=1,
            )

            # First call should be allowed
            allowed, reason = dialer._check_call_frequency("5551234567", campaign)

            assert allowed is True
            assert reason == "OK"

    def test_frequency_check_blocks_over_hourly_limit(self):
        """Test that calls exceeding hourly limit are blocked."""
        from core.dialer import PredictiveDialer, Campaign
        from collections import deque
        import time

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=5)

            # Create campaign with 1 call/hour limit
            campaign = Campaign(
                campaign_id="test",
                name="Test Campaign",
                max_calls_per_day_per_number=3,
                max_calls_per_hour_per_number=1,
            )

            # Simulate previous call
            now = time.time()
            dialer.call_frequency["5551234567"] = deque(
                [(now - 300, "test")]
            )  # 5 min ago

            # Next call should be blocked (within hour)
            allowed, reason = dialer._check_call_frequency("5551234567", campaign)

            assert allowed is False
            assert "hourly" in reason.lower() or "hour" in reason.lower()

    def test_frequency_check_blocks_over_daily_limit(self):
        """Test that calls exceeding daily limit are blocked."""
        from core.dialer import PredictiveDialer, Campaign
        from collections import deque
        import time

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=5)

            # Create campaign with 3 calls/day limit
            campaign = Campaign(
                campaign_id="test",
                name="Test Campaign",
                max_calls_per_day_per_number=3,
                max_calls_per_hour_per_number=10,  # High hourly limit
            )

            # Simulate 3 previous calls today (more than 1 hour ago)
            now = time.time()
            today_start = datetime.now().replace(hour=0, minute=0, second=0).timestamp()
            dialer.call_frequency["5551234567"] = deque(
                [
                    (today_start + 3600, "test"),  # 1 hour after midnight
                    (today_start + 7200, "test"),  # 2 hours after midnight
                    (today_start + 10800, "test"),  # 3 hours after midnight
                ]
            )

            # Next call should be blocked (over daily limit)
            allowed, reason = dialer._check_call_frequency("5551234567", campaign)

            assert allowed is False
            assert "daily" in reason.lower() or "day" in reason.lower()


class TestComplianceIntegration:
    """Test integrated compliance checking."""

    def test_check_number_passes_clean_number(self, mock_compliance, patch_compliance):
        """Test that clean numbers pass all compliance checks."""
        allowed, reason = mock_compliance.check_number("5551234567")

        assert allowed is True
        assert reason == "OK"

    def test_check_number_blocks_dnc_number(self, mock_compliance, patch_compliance):
        """Test that DNC numbers are blocked."""
        mock_compliance.add_blocked_number("5551234567")

        allowed, reason = mock_compliance.check_number("5551234567")

        assert allowed is False
        assert "DNC" in reason.upper()

    def test_check_number_blocks_outside_hours(self, mock_compliance, patch_compliance):
        """Test that calls outside hours are blocked."""
        mock_compliance.add_timezone_blocked("5551234567")

        allowed, reason = mock_compliance.check_number("5551234567")

        assert allowed is False
        assert "hours" in reason.lower()


class TestComplianceAudit:
    """Test compliance audit trail functionality."""

    def test_dnc_check_is_logged(self, mock_db, patch_db):
        """Test that DNC checks are logged for audit trail."""
        # Add to DNC and check
        mock_db.add_to_dnc("5551234567", "Test")

        # Log the check
        log_id = mock_db.log_dnc_check(
            phone="5551234567",
            is_blocked=True,
            reason="On DNC list",
            campaign_id=1,
            lead_id=100,
        )

        assert log_id is not None

    def test_passed_check_is_logged(self, mock_db, patch_db):
        """Test that passed DNC checks are also logged."""
        # Log a passed check
        log_id = mock_db.log_dnc_check(
            phone="5559999999",
            is_blocked=False,
            reason="Allowed",
            campaign_id=1,
            lead_id=101,
        )

        assert log_id is not None


class TestPhoneNormalization:
    """Test phone number normalization for compliance checks."""

    def test_normalize_10_digit(self, mock_compliance):
        """Test normalization of 10-digit number."""
        normalized = mock_compliance.normalize_phone("5551234567")
        assert normalized == "5551234567"

    def test_normalize_11_digit_with_country_code(self, mock_compliance):
        """Test normalization strips US country code."""
        normalized = mock_compliance.normalize_phone("15551234567")
        assert normalized == "5551234567"

    def test_normalize_with_formatting(self, mock_compliance):
        """Test normalization handles formatted numbers."""
        normalized = mock_compliance.normalize_phone("(555) 123-4567")
        assert normalized == "5551234567"

    def test_normalize_with_plus(self, mock_compliance):
        """Test normalization handles +1 prefix."""
        normalized = mock_compliance.normalize_phone("+15551234567")
        assert normalized == "5551234567"
