"""
Unit tests for PredictiveDialer class.

Tests campaign management, lead validation, and bot limits.
"""

import pytest
import asyncio
import sys
import os
from unittest.mock import patch, MagicMock, AsyncMock

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestCreateCampaign:
    """Test campaign creation functionality."""

    @pytest.mark.asyncio
    async def test_create_campaign_success(self):
        """Test successful campaign creation."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            campaign = await dialer.create_campaign(
                campaign_id="test-001",
                name="Test Campaign",
                context="sonus-bot",
                extension="1000",
                caller_id="+15551234567",
            )

            assert campaign is not None
            assert campaign.campaign_id == "test-001"
            assert campaign.name == "Test Campaign"
            assert campaign.context == "sonus-bot"
            assert campaign.extension == "1000"
            assert campaign.caller_id == "+15551234567"

    @pytest.mark.asyncio
    async def test_create_campaign_with_agent(self):
        """Test campaign creation with agent ID."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            campaign = await dialer.create_campaign(
                campaign_id="test-002",
                name="Agent Campaign",
                agent_id=42,
            )

            assert campaign is not None
            assert campaign.agent_id == 42

    @pytest.mark.asyncio
    async def test_create_campaign_duplicate_fails(self):
        """Test that duplicate campaign IDs fail."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            # Create first campaign
            await dialer.create_campaign(
                campaign_id="duplicate-test",
                name="First Campaign",
            )

            # Second campaign with same ID should fail
            with pytest.raises(ValueError) as exc_info:
                await dialer.create_campaign(
                    campaign_id="duplicate-test",
                    name="Second Campaign",
                )

            assert "already exists" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_create_campaign_invalid_caller_id_fails(self):
        """Test that invalid caller ID format fails."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            with pytest.raises(ValueError) as exc_info:
                await dialer.create_campaign(
                    campaign_id="bad-caller-id",
                    name="Bad Campaign",
                    caller_id="not-a-valid-number",
                )

            assert "invalid" in str(exc_info.value).lower()


class TestAddLeads:
    """Test lead addition and validation."""

    @pytest.mark.asyncio
    async def test_add_leads_validates_phones(self):
        """Test that leads with valid phones are added."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            # Create campaign
            await dialer.create_campaign(
                campaign_id="leads-test",
                name="Leads Test",
            )

            # Add leads with valid phone numbers
            leads = [
                {"phone_number": "5551234567", "name": "John Doe"},
                {"phone_number": "(555) 987-6543", "name": "Jane Smith"},
                {"phone_number": "+15559876543", "name": "Bob Wilson"},
            ]

            added = await dialer.add_leads("leads-test", leads)

            assert added == 3

    @pytest.mark.asyncio
    async def test_add_leads_skips_invalid(self):
        """Test that invalid phone numbers are skipped."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            # Create campaign
            await dialer.create_campaign(
                campaign_id="skip-test",
                name="Skip Invalid Test",
            )

            # Mix of valid and invalid leads
            leads = [
                {"phone_number": "5551234567", "name": "Valid Lead"},
                {"phone_number": "123", "name": "Too Short"},  # Invalid - too short
                {"phone_number": "", "name": "Empty Phone"},  # Invalid - empty
                {"phone_number": "5559876543", "name": "Another Valid"},
                {"phone_number": "abcdefghij", "name": "Letters Only"},  # Invalid
            ]

            added = await dialer.add_leads("skip-test", leads)

            # Only 2 valid leads should be added
            assert added == 2

    @pytest.mark.asyncio
    async def test_add_leads_normalizes_phones(self):
        """Test that phone numbers are normalized when added."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            # Create campaign
            await dialer.create_campaign(
                campaign_id="normalize-test",
                name="Normalize Test",
            )

            # Add lead with formatted phone
            leads = [
                {"phone_number": "(555) 123-4567", "name": "Formatted"},
            ]

            await dialer.add_leads("normalize-test", leads)

            # Check that the lead was normalized
            campaign = dialer.campaigns["normalize-test"]
            assert len(campaign.leads) == 1
            assert campaign.leads[0].phone_number == "5551234567"

    @pytest.mark.asyncio
    async def test_add_leads_to_nonexistent_campaign(self):
        """Test adding leads to non-existent campaign returns 0."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            leads = [{"phone_number": "5551234567", "name": "Test"}]
            added = await dialer.add_leads("nonexistent", leads)

            assert added == 0

    @pytest.mark.asyncio
    async def test_add_leads_with_priority(self):
        """Test that lead priority is preserved."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            await dialer.create_campaign(
                campaign_id="priority-test",
                name="Priority Test",
            )

            leads = [
                {"phone_number": "5551111111", "name": "Low Priority", "priority": 1},
                {"phone_number": "5552222222", "name": "High Priority", "priority": 10},
                {
                    "phone_number": "5553333333",
                    "name": "Medium Priority",
                    "priority": 5,
                },
            ]

            await dialer.add_leads("priority-test", leads)

            campaign = dialer.campaigns["priority-test"]
            assert len(campaign.leads) == 3


class TestBotLimits:
    """Test bot pool limits enforcement."""

    @pytest.mark.asyncio
    async def test_bot_limit_enforced(self):
        """Test that max bot limit is enforced."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            # Create dialer with small bot limit
            dialer = PredictiveDialer(max_bots=3)

            # Add bots up to limit
            bot1 = await dialer.add_bot()
            bot2 = await dialer.add_bot()
            bot3 = await dialer.add_bot()

            assert len(dialer.bots) == 3

            # Adding another bot should fail
            with pytest.raises(ValueError) as exc_info:
                await dialer.add_bot()

            assert (
                "maximum" in str(exc_info.value).lower()
                or "limit" in str(exc_info.value).lower()
            )

    @pytest.mark.asyncio
    async def test_bot_limit_clamped_to_valid_range(self):
        """Test that max_bots is clamped to valid range."""
        from core.dialer import PredictiveDialer, MIN_ALLOWED_BOTS, MAX_ALLOWED_BOTS

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            # Test lower bound clamping
            dialer_low = PredictiveDialer(max_bots=0)
            assert dialer_low.max_bots == MIN_ALLOWED_BOTS

            # Test upper bound clamping
            dialer_high = PredictiveDialer(max_bots=10000)
            assert dialer_high.max_bots == MAX_ALLOWED_BOTS

    @pytest.mark.asyncio
    async def test_remove_bot(self):
        """Test bot removal."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            # Add bot
            bot_id = await dialer.add_bot()
            assert len(dialer.bots) == 1

            # Remove bot
            removed = await dialer.remove_bot(bot_id)
            assert removed is True
            assert len(dialer.bots) == 0

    @pytest.mark.asyncio
    async def test_remove_nonexistent_bot(self):
        """Test removing non-existent bot returns False."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            removed = await dialer.remove_bot("nonexistent-bot")
            assert removed is False


class TestCampaignOperations:
    """Test campaign start/pause/stop operations."""

    @pytest.mark.asyncio
    async def test_start_campaign(self):
        """Test starting a campaign."""
        from core.dialer import PredictiveDialer, CampaignState

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            await dialer.create_campaign(
                campaign_id="start-test",
                name="Start Test",
            )

            started = await dialer.start_campaign("start-test")

            assert started is True
            assert dialer.campaigns["start-test"].state == CampaignState.RUNNING

    @pytest.mark.asyncio
    async def test_pause_campaign(self):
        """Test pausing a running campaign."""
        from core.dialer import PredictiveDialer, CampaignState

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            await dialer.create_campaign(
                campaign_id="pause-test",
                name="Pause Test",
            )

            await dialer.start_campaign("pause-test")
            paused = await dialer.pause_campaign("pause-test")

            assert paused is True
            assert dialer.campaigns["pause-test"].state == CampaignState.PAUSED

    @pytest.mark.asyncio
    async def test_stop_campaign(self):
        """Test stopping a campaign."""
        from core.dialer import PredictiveDialer, CampaignState

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            await dialer.create_campaign(
                campaign_id="stop-test",
                name="Stop Test",
            )

            await dialer.start_campaign("stop-test")
            stopped = await dialer.stop_campaign("stop-test")

            assert stopped is True
            assert dialer.campaigns["stop-test"].state == CampaignState.STOPPED


class TestBotAssignment:
    """Test bot-to-campaign assignment."""

    @pytest.mark.asyncio
    async def test_assign_bot_to_campaign(self):
        """Test assigning a bot to a campaign."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            await dialer.create_campaign(
                campaign_id="assign-test",
                name="Assign Test",
            )

            bot_id = await dialer.add_bot()

            assigned = await dialer.assign_bot_to_campaign(bot_id, "assign-test")

            assert assigned is True
            assert dialer.bots[bot_id].campaign_id == "assign-test"
            assert bot_id in dialer.campaigns["assign-test"].assigned_bots

    @pytest.mark.asyncio
    async def test_reassign_bot_to_different_campaign(self):
        """Test reassigning a bot to a different campaign."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            await dialer.create_campaign(campaign_id="campaign-1", name="Campaign 1")
            await dialer.create_campaign(campaign_id="campaign-2", name="Campaign 2")

            bot_id = await dialer.add_bot()

            # Assign to first campaign
            await dialer.assign_bot_to_campaign(bot_id, "campaign-1")
            assert bot_id in dialer.campaigns["campaign-1"].assigned_bots

            # Reassign to second campaign
            await dialer.assign_bot_to_campaign(bot_id, "campaign-2")
            assert bot_id not in dialer.campaigns["campaign-1"].assigned_bots
            assert bot_id in dialer.campaigns["campaign-2"].assigned_bots


class TestDialerStats:
    """Test dialer statistics."""

    @pytest.mark.asyncio
    async def test_get_stats(self):
        """Test retrieving dialer statistics."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            # Add some bots
            await dialer.add_bot()
            await dialer.add_bot()

            stats = await dialer.get_stats()

            assert "total_bots" in stats
            assert stats["total_bots"] == 2
            assert "active_bots" in stats
            assert "idle_bots" in stats
            assert "ratio" in stats


class TestRatioManagement:
    """Test dialing ratio management."""

    @pytest.mark.asyncio
    async def test_set_valid_ratio(self):
        """Test setting a valid dialing ratio."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            success = await dialer.set_ratio(3.0)

            assert success is True
            assert dialer.get_ratio() == 3.0

    @pytest.mark.asyncio
    async def test_reject_invalid_ratio(self):
        """Test that invalid ratios are rejected."""
        from core.dialer import PredictiveDialer

        with (
            patch("core.dialer.get_db") as mock_get_db,
            patch("core.dialer.get_compliance_checker") as mock_get_compliance,
        ):
            mock_db = MagicMock()
            mock_db.reset_stale_dialing_leads.return_value = 0
            mock_get_db.return_value = mock_db

            mock_compliance = MagicMock()
            mock_get_compliance.return_value = mock_compliance

            dialer = PredictiveDialer(max_bots=10)

            # Too low
            success = await dialer.set_ratio(0.5)
            assert success is False

            # Too high
            success = await dialer.set_ratio(10.0)
            assert success is False
