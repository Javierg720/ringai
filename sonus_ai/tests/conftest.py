"""
Pytest fixtures for Sonus AI tests.

Provides mock database and telephony fixtures for unit testing.
"""

import pytest
import sqlite3
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
from contextlib import contextmanager
from typing import Dict, Any, Optional, Tuple, List, Set
import threading


class MockDatabaseManager:
    """Mock database manager for testing.

    Provides an in-memory SQLite database with the same schema as production.
    """

    def __init__(self):
        self._local = threading.local()
        self._dnc_list: Dict[str, str] = {}  # phone -> reason
        self._leads: Dict[int, Dict] = {}
        self._lead_counter = 0
        self._settings: Dict[str, Any] = {}

    def _get_thread_connection(self) -> sqlite3.Connection:
        """Get thread-local in-memory connection."""
        conn = getattr(self._local, "connection", None)
        if conn is None:
            conn = sqlite3.connect(":memory:", check_same_thread=False)
            conn.row_factory = sqlite3.Row
            self._init_schema(conn)
            self._local.connection = conn
        return conn

    def _init_schema(self, conn: sqlite3.Connection):
        """Initialize database schema."""
        cursor = conn.cursor()

        # DNC list table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dnc_list (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT NOT NULL UNIQUE,
                reason TEXT,
                added_by TEXT DEFAULT 'system',
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Leads table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT NOT NULL UNIQUE,
                name TEXT,
                campaign_id INTEGER,
                status TEXT DEFAULT 'new',
                attempts INTEGER DEFAULT 0,
                last_called TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Compliance violations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS compliance_violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT NOT NULL,
                violation_type TEXT NOT NULL,
                violation_reason TEXT,
                call_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Settings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        conn.commit()

    @contextmanager
    def get_connection(self):
        """Get database connection context manager."""
        conn = self._get_thread_connection()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e

    def add_to_dnc(self, phone: str, reason: Optional[str] = None) -> Optional[int]:
        """Add phone to DNC list."""
        self._dnc_list[phone] = reason or "On DNC list"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO dnc_list (phone, reason) VALUES (?, ?)",
                    (phone, reason),
                )
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                return None

    def is_on_dnc_list(self, phone: str) -> Tuple[bool, Optional[str]]:
        """Check if phone is on DNC list."""
        if phone in self._dnc_list:
            return True, self._dnc_list[phone]
        return False, None

    def is_dnc(self, phone: str) -> bool:
        """Check if phone is on DNC list (simple bool version)."""
        return phone in self._dnc_list

    def log_dnc_check(
        self,
        phone: str,
        is_blocked: bool,
        reason: Optional[str] = None,
        campaign_id: Optional[int] = None,
        lead_id: Optional[int] = None,
    ) -> Optional[int]:
        """Log DNC check for audit trail."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO compliance_violations
                (phone, violation_type, violation_reason, call_id)
                VALUES (?, ?, ?, ?)
                """,
                (
                    phone,
                    "DNC_CHECK" if not is_blocked else "DNC_BLOCKED",
                    reason or ("Blocked" if is_blocked else "Allowed"),
                    f"campaign_{campaign_id}_lead_{lead_id}"
                    if campaign_id and lead_id
                    else None,
                ),
            )
            return cursor.lastrowid

    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get a setting value."""
        return self._settings.get(key, default)

    def set_setting(self, key: str, value: Any) -> bool:
        """Set a setting value."""
        self._settings[key] = value
        return True

    def set_lead_dialing(
        self, lead_id: int, campaign_id: int, bot_id: Optional[str] = None
    ) -> bool:
        """Mark lead as dialing."""
        return True

    def complete_lead_call(
        self, lead_id: int, disposition: str, increment_attempts: bool = True
    ) -> bool:
        """Complete lead call."""
        return True

    def reset_stale_dialing_leads(
        self, stale_threshold_seconds: int = 60, new_status: str = "retry"
    ) -> int:
        """Reset stale dialing leads."""
        return 0

    def sync_leads_in_progress(self, lead_ids_in_memory: List[int]) -> Dict[str, int]:
        """Sync leads in progress."""
        return {"synced": 0, "reset": 0}

    def get_lead_id_by_phone(self, phone: str) -> Optional[int]:
        """Get lead ID by phone."""
        return None

    def update_lead_status(
        self, lead_id: int, status: str, reason: Optional[str] = None
    ) -> bool:
        """Update lead status."""
        return True


class MockTelephonyManager:
    """Mock telephony manager for testing."""

    def __init__(self):
        self.connected = True
        self.calls_made: List[Dict] = []
        self._should_fail = False

    async def connect(self):
        """Mock connect."""
        self.connected = True

    async def originate(
        self,
        endpoint: str,
        exten: str = "1000",
        context: str = "default",
        caller_id: str = "Sonus AI",
        variables: Optional[Dict] = None,
        timeout_ms: int = 30000,
    ) -> Dict[str, Any]:
        """Mock originate call."""
        if self._should_fail:
            return {"Response": "Error", "Message": "Call failed"}

        call_record = {
            "endpoint": endpoint,
            "exten": exten,
            "context": context,
            "caller_id": caller_id,
            "variables": variables,
        }
        self.calls_made.append(call_record)
        return {"Response": "Success"}

    def set_should_fail(self, should_fail: bool):
        """Set whether calls should fail."""
        self._should_fail = should_fail


class MockComplianceChecker:
    """Mock compliance checker for testing."""

    def __init__(self):
        self._blocked_numbers: Set[str] = set()
        self._timezone_blocked: Set[str] = set()
        self._should_error = False

    def check_number(self, phone: str) -> Tuple[bool, str]:
        """Check if number passes compliance."""
        if self._should_error:
            raise Exception("Compliance check error")
        if phone in self._blocked_numbers:
            return False, "DNC: On DNC list"
        if phone in self._timezone_blocked:
            return False, "Outside calling hours"
        return True, "OK"

    def is_on_dnc(self, phone: str) -> Tuple[bool, Optional[str]]:
        """Check DNC status."""
        if self._should_error:
            return True, "Database error (fail-closed)"
        if phone in self._blocked_numbers:
            return True, "On DNC list"
        return False, None

    def is_calling_hours(self, phone: str) -> bool:
        """Check calling hours."""
        if self._should_error:
            return False  # Fail-closed
        return phone not in self._timezone_blocked

    def get_timezone_for_number(self, phone: str) -> str:
        """Get timezone for phone number."""
        return "America/New_York"

    def normalize_phone(self, phone: str) -> str:
        """Normalize phone number."""
        import re

        cleaned = re.sub(r"\D", "", phone)
        if len(cleaned) == 11 and cleaned.startswith("1"):
            return cleaned[1:]
        return cleaned

    def add_blocked_number(self, phone: str):
        """Add number to blocked list (for testing)."""
        self._blocked_numbers.add(phone)

    def add_timezone_blocked(self, phone: str):
        """Add number to timezone blocked list (for testing)."""
        self._timezone_blocked.add(phone)

    def set_should_error(self, should_error: bool):
        """Set whether compliance checks should error."""
        self._should_error = should_error


@pytest.fixture
def mock_db():
    """Fixture providing a mock database manager."""
    return MockDatabaseManager()


@pytest.fixture
def mock_telephony():
    """Fixture providing a mock telephony manager."""
    return MockTelephonyManager()


@pytest.fixture
def mock_compliance():
    """Fixture providing a mock compliance checker."""
    return MockComplianceChecker()


@pytest.fixture
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def patch_db(mock_db):
    """Fixture that patches the global database manager."""
    with patch("utils.storage.get_db", return_value=mock_db):
        with patch("utils.storage._db_manager", mock_db):
            yield mock_db


@pytest.fixture
def patch_compliance(mock_compliance):
    """Fixture that patches the compliance checker."""
    with patch("core.compliance.get_compliance_checker", return_value=mock_compliance):
        with patch("core.dialer.get_compliance_checker", return_value=mock_compliance):
            yield mock_compliance


@pytest.fixture
def patch_telephony(mock_telephony):
    """Fixture that patches the telephony manager."""
    with patch("core.dialer.get_telephony_manager", return_value=mock_telephony):
        yield mock_telephony
