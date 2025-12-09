"""
Async Database Manager for Sonus AI.

Non-blocking wrapper for DatabaseManager with thread-safety and retries.
Uses asyncio.to_thread() to offload sync SQLite operations to thread pool,
preventing event loop blocking during database operations.

Includes retry logic for handling "database is locked" errors in high-concurrency.
"""

import asyncio
import logging
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from tenacity import (
    retry,
    stop_after_attempt,
    wait_fixed,
    retry_if_exception_type,
)

from utils.storage import get_db

log = logging.getLogger(__name__)


class AsyncDatabaseManager:
    """
    Non-blocking wrapper for DatabaseManager with thread-safety and retries.

    All methods offload synchronous SQLite operations to asyncio's thread pool
    using asyncio.to_thread(), which prevents blocking the event loop during
    database I/O.

    Features:
    - Automatic retry (3 attempts) for database lock errors
    - Proper error logging for debugging
    - Thread-safe operation with SQLite's check_same_thread=False

    Usage:
        db = get_async_db()
        lead = await db.get_lead_async(123)
    """

    def __init__(self):
        """Initialize async database manager."""
        pass

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_fixed(0.1),
        retry=retry_if_exception_type(sqlite3.OperationalError),
        reraise=True,
    )
    async def _run_in_thread(self, func_name: str, *args, **kwargs) -> Any:
        """Run DB operation in a separate thread to unblock the event loop.

        Args:
            func_name: Name of the method on DatabaseManager to call
            *args: Positional arguments to pass to the method
            **kwargs: Keyword arguments to pass to the method

        Returns:
            Result from the database operation

        Raises:
            sqlite3.ProgrammingError: If thread safety violation occurs
            sqlite3.OperationalError: If database is locked (after 3 retries)
        """

        def wrapper():
            # Get the global DB instance (thread-local connection)
            db = get_db()
            func = getattr(db, func_name)
            return func(*args, **kwargs)

        try:
            # Offload to thread pool - this is the key async operation
            return await asyncio.to_thread(wrapper)
        except sqlite3.ProgrammingError as e:
            log.critical(f"Thread safety violation in DB access: {e}")
            raise
        except sqlite3.OperationalError as e:
            # Will be retried by tenacity if it's a lock error
            log.warning(f"Database operational error calling {func_name}: {e}")
            raise
        except Exception as e:
            log.error(f"Async DB error calling {func_name}: {e}")
            raise

    # =========================================================================
    # Lead Operations
    # =========================================================================

    async def get_lead_async(self, lead_id: int) -> Optional[Dict[str, Any]]:
        """Get a lead by ID asynchronously."""
        return await self._run_in_thread("get_lead", lead_id)

    async def get_lead_by_phone_async(self, phone: str) -> Optional[Dict[str, Any]]:
        """Get a lead by phone number asynchronously."""
        return await self._run_in_thread("get_lead_by_phone", phone)

    async def get_lead_id_by_phone_async(self, phone: str) -> Optional[int]:
        """Get lead ID by phone number asynchronously."""
        return await self._run_in_thread("get_lead_id_by_phone", phone)

    async def create_lead_async(self, **kwargs) -> Optional[int]:
        """Create a new lead asynchronously."""
        return await self._run_in_thread("create_lead", **kwargs)

    async def update_lead_async(self, lead_id: int, **kwargs) -> bool:
        """Update a lead asynchronously."""
        return await self._run_in_thread("update_lead", lead_id, **kwargs)

    async def update_lead_status_async(
        self, lead_id: int, status: str, reason: Optional[str] = None
    ) -> bool:
        """Update lead status asynchronously."""
        return await self._run_in_thread("update_lead_status", lead_id, status, reason)

    async def get_all_leads_async(
        self, campaign_id: Optional[int] = None, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get all leads with optional filters asynchronously."""
        return await self._run_in_thread("get_all_leads", campaign_id, status)

    # =========================================================================
    # Campaign Operations
    # =========================================================================

    async def get_campaign_async(self, campaign_id: int) -> Optional[Dict[str, Any]]:
        """Get a campaign by ID asynchronously."""
        return await self._run_in_thread("get_campaign", campaign_id)

    async def get_all_campaigns_async(self) -> List[Dict[str, Any]]:
        """Get all campaigns asynchronously."""
        return await self._run_in_thread("get_all_campaigns")

    async def create_campaign_async(self, **kwargs) -> Optional[int]:
        """Create a new campaign asynchronously."""
        return await self._run_in_thread("create_campaign", **kwargs)

    async def update_campaign_async(self, campaign_id: int, **kwargs) -> bool:
        """Update a campaign asynchronously."""
        return await self._run_in_thread("update_campaign", campaign_id, **kwargs)

    # =========================================================================
    # Agent Operations
    # =========================================================================

    async def get_agent_async(self, agent_id: int) -> Optional[Dict[str, Any]]:
        """Get an agent by ID asynchronously."""
        return await self._run_in_thread("get_agent", agent_id)

    async def get_all_agents_async(self) -> List[Dict[str, Any]]:
        """Get all agents asynchronously."""
        return await self._run_in_thread("get_all_agents")

    async def create_agent_async(self, **kwargs) -> Optional[int]:
        """Create a new agent asynchronously."""
        return await self._run_in_thread("create_agent", **kwargs)

    async def update_agent_async(self, agent_id: int, **kwargs) -> bool:
        """Update an agent asynchronously."""
        return await self._run_in_thread("update_agent", agent_id, **kwargs)

    # =========================================================================
    # Call History Operations
    # =========================================================================

    async def create_call_record_async(self, **kwargs) -> Optional[int]:
        """Create a call history record asynchronously."""
        return await self._run_in_thread("create_call_record", **kwargs)

    async def get_call_history_async(
        self,
        campaign_id: Optional[int] = None,
        lead_id: Optional[int] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Get call history with optional filters asynchronously."""
        return await self._run_in_thread(
            "get_call_history", campaign_id, lead_id, limit
        )

    async def update_call_record_async(self, call_id: int, **kwargs) -> bool:
        """Update a call record asynchronously."""
        return await self._run_in_thread("update_call_record", call_id, **kwargs)

    # =========================================================================
    # DNC Operations
    # =========================================================================

    async def is_on_dnc_list_async(self, phone: str) -> Tuple[bool, Optional[str]]:
        """Check if phone is on DNC list asynchronously."""
        return await self._run_in_thread("is_on_dnc_list", phone)

    async def add_to_dnc_async(
        self, phone: str, reason: Optional[str] = None, added_by: str = "system"
    ) -> bool:
        """Add phone to DNC list asynchronously."""
        return await self._run_in_thread("add_to_dnc", phone, reason, added_by)

    async def remove_from_dnc_async(self, phone: str) -> bool:
        """Remove phone from DNC list asynchronously."""
        return await self._run_in_thread("remove_from_dnc", phone)

    async def get_dnc_list_async(self) -> List[Dict[str, Any]]:
        """Get full DNC list asynchronously."""
        return await self._run_in_thread("get_dnc_list")

    async def log_dnc_check_async(
        self,
        phone: str,
        is_blocked: bool,
        reason: Optional[str] = None,
        campaign_id: Optional[int] = None,
        lead_id: Optional[int] = None,
    ) -> Optional[int]:
        """Log a DNC check for compliance audit trail asynchronously."""
        return await self._run_in_thread(
            "log_dnc_check", phone, is_blocked, reason, campaign_id, lead_id
        )

    # =========================================================================
    # Settings Operations
    # =========================================================================

    async def get_setting_async(self, key: str) -> Optional[str]:
        """Get a setting value asynchronously."""
        return await self._run_in_thread("get_setting", key)

    async def set_setting_async(self, key: str, value: str) -> bool:
        """Set a setting value asynchronously."""
        return await self._run_in_thread("set_setting", key, value)


# Singleton instance
_async_db: Optional[AsyncDatabaseManager] = None


def get_async_db() -> AsyncDatabaseManager:
    """Get the global async database manager instance.

    Returns:
        AsyncDatabaseManager: Singleton async database manager
    """
    global _async_db
    if _async_db is None:
        _async_db = AsyncDatabaseManager()
    return _async_db
