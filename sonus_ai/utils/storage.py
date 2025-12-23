"""
Database storage management for Sonus AI.
Provides SQLite database operations and CRUD methods for all tables.

PII data (phone numbers) are encrypted at rest using Fernet symmetric encryption.
Legacy unencrypted data is handled transparently during read operations.
"""

import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, FrozenSet, List, Optional, Set, Tuple
import json

from utils.encryption import encrypt_phone, decrypt_phone


# Whitelist of allowed fields for UPDATE operations to prevent SQL injection
# These must match the actual column names in the database schema
ALLOWED_LEAD_FIELDS: FrozenSet[str] = frozenset(
    {
        "phone",
        "firstname",
        "lastname",
        "name",
        "email",
        "company",
        "address1",
        "city",
        "state",
        "zip",
        "data_source",
        "campaign_id",
        "status",
        "attempts",
        "last_called",
        "last_dial_attempt",
    }
)

ALLOWED_CAMPAIGN_FIELDS: FrozenSet[str] = frozenset(
    {
        "name",
        "status",
        "bot_count",
        "ratio",
        "agent_id",
        "total_calls",
        "answered",
        "converted",
    }
)

ALLOWED_AGENT_FIELDS: FrozenSet[str] = frozenset(
    {
        "name",
        "prompt",
        "voice_model",
        "speed",
        "pitch",
        "temperature",
        "interrupt_sensitivity",
        "vm_message",
        "llm_provider",
    }
)


def _validate_fields(
    fields: set, allowed_fields: FrozenSet[str], table_name: str
) -> None:
    """Validate that all field names are in the allowed whitelist.

    Args:
        fields: Set of field names to validate
        allowed_fields: Whitelist of allowed field names
        table_name: Name of the table (for error messages)

    Raises:
        ValueError: If any field is not in the whitelist
    """
    invalid_fields = fields - allowed_fields
    if invalid_fields:
        raise ValueError(
            f"Invalid field(s) for {table_name} table: {', '.join(sorted(invalid_fields))}. "
            f"Allowed fields: {', '.join(sorted(allowed_fields))}"
        )


class DatabaseManager:
    """Manages SQLite database operations for Sonus AI."""

    DB_PATH = Path(__file__).parent.parent / "data" / "sonus.db"

    def __init__(self):
        """Initialize database manager and ensure database exists."""
        self.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        # Thread-local storage for connection reuse within same thread
        self._local = threading.local()
        self.init_db()

    def _get_thread_connection(self) -> sqlite3.Connection:
        """Get or create a connection for the current thread.

        Returns:
            sqlite3.Connection: Thread-local database connection with WAL mode enabled
        """
        conn = getattr(self._local, "connection", None)
        if conn is None:
            # Create new connection for this thread
            # check_same_thread=False allows connection to be used across async contexts
            conn = sqlite3.connect(
                str(self.DB_PATH),
                check_same_thread=False,
                timeout=30.0,  # 30 second timeout for acquiring locks
            )
            conn.row_factory = sqlite3.Row  # Enable column access by name

            # Enable WAL mode for concurrent read/write access
            # WAL allows readers and writers to operate concurrently
            conn.execute("PRAGMA journal_mode=WAL")

            # Enable foreign key constraint enforcement
            conn.execute("PRAGMA foreign_keys=ON")

            # Set busy timeout to 30 seconds before giving up on locked database
            conn.execute("PRAGMA busy_timeout=30000")

            # Store in thread-local storage for reuse
            self._local.connection = conn
        return conn

    @contextmanager
    def get_connection(self):
        """Get database connection with context manager.

        Uses thread-local connections with WAL mode for concurrent access.
        Connections are reused within the same thread.

        Yields:
            sqlite3.Connection: Database connection
        """
        conn = self._get_thread_connection()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        # Note: Connection is NOT closed here - it's reused within the thread

    def init_db(self):
        """Initialize database schema if tables don't exist."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Leads table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone TEXT NOT NULL UNIQUE,
                    firstname TEXT,
                    lastname TEXT,
                    name TEXT,
                    email TEXT,
                    company TEXT,
                    address1 TEXT,
                    city TEXT,
                    state TEXT,
                    zip TEXT,
                    data_source TEXT,
                    campaign_id INTEGER,
                    status TEXT DEFAULT 'new',
                    attempts INTEGER DEFAULT 0,
                    last_called TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (campaign_id) REFERENCES campaigns(id)
                )
            """)

            # Add columns if they don't exist (migration for existing databases)
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN firstname TEXT")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN lastname TEXT")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN company TEXT")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN address1 TEXT")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN city TEXT")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN state TEXT")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN zip TEXT")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("ALTER TABLE leads ADD COLUMN data_source TEXT")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute(
                    "ALTER TABLE leads ADD COLUMN last_dial_attempt TIMESTAMP"
                )
            except sqlite3.OperationalError:
                pass

            # Campaigns table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS campaigns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    status TEXT DEFAULT 'paused',
                    bot_count INTEGER DEFAULT 1,
                    ratio REAL DEFAULT 1.0,
                    agent_id INTEGER,
                    total_calls INTEGER DEFAULT 0,
                    answered INTEGER DEFAULT 0,
                    converted INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (agent_id) REFERENCES agents(id)
                )
            """)

            # Add agent_id column to campaigns if it doesn't exist
            try:
                cursor.execute(
                    "ALTER TABLE campaigns ADD COLUMN agent_id INTEGER REFERENCES agents(id)"
                )
            except sqlite3.OperationalError:
                pass

            # Call history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS call_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lead_id INTEGER,
                    campaign_id INTEGER,
                    bot_id INTEGER,
                    phone TEXT NOT NULL,
                    duration INTEGER DEFAULT 0,
                    disposition TEXT,
                    recording_path TEXT,
                    transcript TEXT,
                    sentiment_score REAL,
                    sentiment_label TEXT,
                    conversion_score REAL,
                    conversion_label TEXT,
                    call_summary TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (lead_id) REFERENCES leads(id),
                    FOREIGN KEY (campaign_id) REFERENCES campaigns(id),
                    FOREIGN KEY (bot_id) REFERENCES agents(id)
                )
            """)

            # Add analytics columns if they don't exist (migration)
            try:
                cursor.execute(
                    "ALTER TABLE call_history ADD COLUMN sentiment_score REAL"
                )
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute(
                    "ALTER TABLE call_history ADD COLUMN sentiment_label TEXT"
                )
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute(
                    "ALTER TABLE call_history ADD COLUMN conversion_score REAL"
                )
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute(
                    "ALTER TABLE call_history ADD COLUMN conversion_label TEXT"
                )
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("ALTER TABLE call_history ADD COLUMN call_summary TEXT")
            except sqlite3.OperationalError:
                pass

            # Agents table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    prompt TEXT NOT NULL,
                    voice_model TEXT DEFAULT 'alloy',
                    speed REAL DEFAULT 1.0,
                    pitch REAL DEFAULT 1.0,
                    temperature REAL DEFAULT 0.7,
                    interrupt_sensitivity REAL DEFAULT 0.5,
                    vm_message TEXT,
                    llm_provider TEXT DEFAULT 'groq',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Add llm_provider column if it doesn't exist (migration)
            try:
                cursor.execute(
                    "ALTER TABLE agents ADD COLUMN llm_provider TEXT DEFAULT 'groq'"
                )
            except sqlite3.OperationalError:
                pass

            # DNC (Do Not Call) list table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dnc_list (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone TEXT NOT NULL UNIQUE,
                    reason TEXT,
                    added_by TEXT DEFAULT 'system',
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Add added_by column if it doesn't exist (migration)
            try:
                cursor.execute(
                    "ALTER TABLE dnc_list ADD COLUMN added_by TEXT DEFAULT 'system'"
                )
            except sqlite3.OperationalError:
                pass

            # Opt-outs tracking table (for TCPA compliance)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS opt_outs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    phone TEXT NOT NULL,
                    transcript_snippet TEXT,
                    detected_phrase TEXT,
                    call_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Compliance violations log table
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

            # Call dispositions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS call_dispositions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    call_id TEXT NOT NULL UNIQUE,
                    phone TEXT NOT NULL,
                    disposition TEXT NOT NULL,
                    reason TEXT,
                    duration_seconds INTEGER DEFAULT 0,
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

            # Create indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_leads_phone ON leads(phone)")
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_leads_campaign ON leads(campaign_id)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_call_history_lead ON call_history(lead_id)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_call_history_campaign ON call_history(campaign_id)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_dnc_phone ON dnc_list(phone)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_opt_outs_phone ON opt_outs(phone)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_compliance_violations_phone ON compliance_violations(phone)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_compliance_violations_type ON compliance_violations(violation_type)"
            )

            # Critical indexes for dialer hot path and query optimization
            # Dialer hot path: get next lead to call
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_leads_dialer_queue 
                ON leads(campaign_id, status, attempts, last_called)
                WHERE status IN ('new', 'retry')
            """)

            # Call history time queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_call_history_created 
                ON call_history(created_at DESC)
            """)

            # Call history by campaign with time ordering
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_call_history_campaign_time 
                ON call_history(campaign_id, created_at DESC)
            """)

            # Index for leads currently in dialing status (for crash recovery)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_leads_dialing_status 
                ON leads(status, last_dial_attempt)
                WHERE status = 'dialing'
            """)

            # Indexes for optimized call history filtering and stats
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_call_history_disposition 
                ON call_history(disposition)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_call_history_bot 
                ON call_history(bot_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_call_history_date 
                ON call_history(DATE(created_at))
            """)
            # Composite index for common filter combinations
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_call_history_filters 
                ON call_history(campaign_id, disposition, created_at DESC)
            """)

            conn.commit()

    # ==================== LEADS CRUD ====================

    def create_lead(
        self,
        phone: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        campaign_id: Optional[int] = None,
        firstname: Optional[str] = None,
        lastname: Optional[str] = None,
        company: Optional[str] = None,
        address1: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        zip_code: Optional[str] = None,
        data_source: Optional[str] = None,
    ) -> Optional[int]:
        """Create a new lead.

        Args:
            phone: Phone number (required, unique)
            name: Lead full name (can be auto-generated from firstname+lastname)
            email: Lead email
            campaign_id: Associated campaign ID
            firstname: First name
            lastname: Last name
            company: Company name
            address1: Street address
            city: City
            state: State
            zip_code: ZIP code
            data_source: Data source identifier

        Returns:
            Lead ID if successful, None otherwise
        """
        # Auto-generate name from firstname + lastname if not provided
        if not name and (firstname or lastname):
            name = f"{firstname or ''} {lastname or ''}".strip()

        # Encrypt phone number for PII protection
        encrypted_phone = encrypt_phone(phone) if phone else phone

        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO leads (phone, name, email, campaign_id, firstname, lastname,
                                      company, address1, city, state, zip, data_source)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        encrypted_phone,
                        name,
                        email,
                        campaign_id,
                        firstname,
                        lastname,
                        company,
                        address1,
                        city,
                        state,
                        zip_code,
                        data_source,
                    ),
                )
                return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

    def get_lead(self, lead_id: int) -> Optional[Dict[str, Any]]:
        """Get lead by ID.

        Args:
            lead_id: Lead ID

        Returns:
            Lead data as dictionary or None if not found
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
            row = cursor.fetchone()
            if row:
                lead = dict(row)
                # Decrypt phone number (handles legacy unencrypted data)
                if lead.get("phone"):
                    lead["phone"] = decrypt_phone(lead["phone"])
                return lead
            return None

    def get_lead_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Get lead by phone number.

        Args:
            phone: Phone number (plaintext)

        Returns:
            Lead data as dictionary or None if not found
        """
        # Try encrypted lookup first
        encrypted_phone = encrypt_phone(phone) if phone else phone
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM leads WHERE phone = ?", (encrypted_phone,))
            row = cursor.fetchone()

            # Fallback to unencrypted lookup for legacy data
            if not row:
                cursor.execute("SELECT * FROM leads WHERE phone = ?", (phone,))
                row = cursor.fetchone()

            if row:
                lead = dict(row)
                # Decrypt phone number (handles legacy unencrypted data)
                if lead.get("phone"):
                    lead["phone"] = decrypt_phone(lead["phone"])
                return lead
            return None

    def get_all_leads(
        self, campaign_id: Optional[int] = None, status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get all leads with optional filters.

        Args:
            campaign_id: Filter by campaign ID
            status: Filter by status

        Returns:
            List of lead dictionaries with decrypted phone numbers
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM leads WHERE 1=1"
            params = []

            if campaign_id is not None:
                query += " AND campaign_id = ?"
                params.append(campaign_id)

            if status is not None:
                query += " AND status = ?"
                params.append(status)

            query += " ORDER BY created_at DESC"
            cursor.execute(query, params)
            leads = []
            for row in cursor.fetchall():
                lead = dict(row)
                # Decrypt phone number (handles legacy unencrypted data)
                if lead.get("phone"):
                    lead["phone"] = decrypt_phone(lead["phone"])
                leads.append(lead)
            return leads

    def update_lead(self, lead_id: int, **kwargs) -> bool:
        """Update lead fields.

        Args:
            lead_id: Lead ID
            **kwargs: Fields to update (name, email, status, attempts, last_called, etc.)

        Returns:
            True if successful, False otherwise

        Raises:
            ValueError: If any field name is not in the allowed whitelist
        """
        if not kwargs:
            return False

        # Validate all field names against whitelist to prevent SQL injection
        _validate_fields(set(kwargs.keys()), ALLOWED_LEAD_FIELDS, "leads")

        # Encrypt phone if being updated
        if "phone" in kwargs and kwargs["phone"]:
            kwargs["phone"] = encrypt_phone(kwargs["phone"])

        fields = ", ".join([f"{k} = ?" for k in kwargs.keys()])
        values = list(kwargs.values()) + [lead_id]

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"UPDATE leads SET {fields} WHERE id = ?", values)
            return cursor.rowcount > 0

    def delete_lead(self, lead_id: int) -> bool:
        """Delete lead by ID.

        Args:
            lead_id: Lead ID

        Returns:
            True if successful, False otherwise
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM leads WHERE id = ?", (lead_id,))
            return cursor.rowcount > 0

    def bulk_create_leads(
        self, leads: List[Dict], campaign_id: Optional[int] = None
    ) -> Tuple[int, int]:
        """Bulk insert leads efficiently.

        Uses executemany with INSERT OR IGNORE for duplicate handling.
        All inserts happen in a single transaction for performance.

        Args:
            leads: List of lead dictionaries with keys matching lead fields
                   (phone, firstname, lastname, name, email, company, etc.)
            campaign_id: Optional campaign ID to assign to all leads

        Returns:
            Tuple of (inserted_count, skipped_count)
        """
        if not leads:
            return (0, 0)

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Get count before insert
            cursor.execute("SELECT COUNT(*) FROM leads")
            count_before = cursor.fetchone()[0]

            # Prepare data for bulk insert
            insert_data = []
            for lead in leads:
                # Auto-generate name from firstname + lastname if not provided
                name = lead.get("name")
                if not name and (lead.get("firstname") or lead.get("lastname")):
                    name = f"{lead.get('firstname', '')} {lead.get('lastname', '')}".strip()

                # Encrypt phone number for PII protection
                phone = lead.get("phone")
                encrypted_phone = encrypt_phone(phone) if phone else phone

                insert_data.append(
                    (
                        encrypted_phone,
                        name,
                        lead.get("email"),
                        campaign_id
                        if campaign_id is not None
                        else lead.get("campaign_id"),
                        lead.get("firstname"),
                        lead.get("lastname"),
                        lead.get("company"),
                        lead.get("address1"),
                        lead.get("city"),
                        lead.get("state"),
                        lead.get("zip") or lead.get("zip_code"),
                        lead.get("data_source"),
                    )
                )

            # Bulk insert with INSERT OR IGNORE to skip duplicates
            cursor.executemany(
                """
                INSERT OR IGNORE INTO leads 
                (phone, name, email, campaign_id, firstname, lastname,
                 company, address1, city, state, zip, data_source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                insert_data,
            )

            # Get count after insert
            cursor.execute("SELECT COUNT(*) FROM leads")
            count_after = cursor.fetchone()[0]

            inserted = count_after - count_before
            skipped = len(leads) - inserted

            return (inserted, skipped)

    # ==================== CAMPAIGNS CRUD ====================

    def create_campaign(
        self,
        name: str,
        bot_count: int = 1,
        ratio: float = 1.0,
        agent_id: Optional[int] = None,
    ) -> Optional[int]:
        """Create a new campaign.

        Args:
            name: Campaign name (unique)
            bot_count: Number of bots to use
            ratio: Bot-to-lead ratio
            agent_id: ID of agent to use for this campaign

        Returns:
            Campaign ID if successful, None otherwise
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO campaigns (name, bot_count, ratio, agent_id)
                    VALUES (?, ?, ?, ?)
                """,
                    (name, bot_count, ratio, agent_id),
                )
                return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

    def get_campaign(self, campaign_id: int) -> Optional[Dict[str, Any]]:
        """Get campaign by ID.

        Args:
            campaign_id: Campaign ID

        Returns:
            Campaign data as dictionary or None if not found
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM campaigns WHERE id = ?", (campaign_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_all_campaigns(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all campaigns with optional status filter.

        Args:
            status: Filter by status (active, paused, completed)

        Returns:
            List of campaign dictionaries
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if status:
                cursor.execute(
                    "SELECT * FROM campaigns WHERE status = ? ORDER BY created_at DESC",
                    (status,),
                )
            else:
                cursor.execute("SELECT * FROM campaigns ORDER BY created_at DESC")
            return [dict(row) for row in cursor.fetchall()]

    def update_campaign(self, campaign_id: int, **kwargs) -> bool:
        """Update campaign fields.

        Args:
            campaign_id: Campaign ID
            **kwargs: Fields to update

        Returns:
            True if successful, False otherwise

        Raises:
            ValueError: If any field name is not in the allowed whitelist
        """
        if not kwargs:
            return False

        # Validate all field names against whitelist to prevent SQL injection
        _validate_fields(set(kwargs.keys()), ALLOWED_CAMPAIGN_FIELDS, "campaigns")

        fields = ", ".join([f"{k} = ?" for k in kwargs.keys()])
        values = list(kwargs.values()) + [campaign_id]

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"UPDATE campaigns SET {fields} WHERE id = ?", values)
            return cursor.rowcount > 0

    def delete_campaign(self, campaign_id: int) -> bool:
        """Delete campaign by ID.

        Args:
            campaign_id: Campaign ID

        Returns:
            True if successful, False otherwise
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM campaigns WHERE id = ?", (campaign_id,))
            return cursor.rowcount > 0

    # ==================== CALL HISTORY CRUD ====================

    def create_call_record(
        self,
        phone: str,
        lead_id: Optional[int] = None,
        campaign_id: Optional[int] = None,
        bot_id: Optional[int] = None,
        duration: int = 0,
        disposition: Optional[str] = None,
        recording_path: Optional[str] = None,
        transcript: Optional[str] = None,
        call_sid: Optional[str] = None,
    ) -> Optional[int]:
        """Create a new call history record.

        Args:
            phone: Phone number called
            lead_id: Lead ID
            campaign_id: Campaign ID
            bot_id: Agent/bot ID
            duration: Call duration in seconds
            disposition: Call outcome (answered, no_answer, voicemail, etc.)
            recording_path: Path to recording file
            transcript: Call transcript
            call_sid: SignalWire call SID for linking recordings

        Returns:
            Call record ID if successful, None otherwise
        """
        # Encrypt phone number for PII protection
        encrypted_phone = encrypt_phone(phone) if phone else phone

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO call_history
                (lead_id, campaign_id, bot_id, phone, duration, disposition, recording_path, transcript, call_sid)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    lead_id,
                    campaign_id,
                    bot_id,
                    encrypted_phone,
                    duration,
                    disposition,
                    recording_path,
                    transcript,
                    call_sid,
                ),
            )
            return cursor.lastrowid

    def get_call_history(
        self,
        campaign_id: Optional[int] = None,
        lead_id: Optional[int] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Get call history with optional filters.

        Args:
            campaign_id: Filter by campaign ID
            lead_id: Filter by lead ID
            limit: Maximum number of records to return

        Returns:
            List of call history dictionaries with decrypted phone numbers
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM call_history WHERE 1=1"
            params = []

            if campaign_id is not None:
                query += " AND campaign_id = ?"
                params.append(campaign_id)

            if lead_id is not None:
                query += " AND lead_id = ?"
                params.append(lead_id)

            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            records = []
            for row in cursor.fetchall():
                record = dict(row)
                # Decrypt phone number (handles legacy unencrypted data)
                if record.get("phone"):
                    record["phone"] = decrypt_phone(record["phone"])
                records.append(record)
            return records

    def get_campaign_call_stats(self, campaign_id: int) -> Dict[str, Any]:
        """Get call statistics for a campaign from call_history table.

        This provides accurate counts based on actual call records,
        not the cached counts in the campaigns table.

        Args:
            campaign_id: Campaign ID

        Returns:
            Dictionary with:
                - total_calls: Total number of calls made
                - answered: Number of calls with answered/short_call disposition
                - leads_called: Number of unique leads called
                - avg_duration: Average call duration in seconds
                - total_duration: Total call duration in seconds
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Get aggregate stats
            cursor.execute(
                """
                SELECT 
                    COUNT(*) as total_calls,
                    COUNT(CASE WHEN disposition IN ('answered', 'short_call') THEN 1 END) as answered,
                    COUNT(DISTINCT lead_id) as leads_called,
                    COALESCE(AVG(duration), 0) as avg_duration,
                    COALESCE(SUM(duration), 0) as total_duration
                FROM call_history
                WHERE campaign_id = ?
                """,
                (campaign_id,),
            )
            row = cursor.fetchone()

            if row:
                return {
                    "total_calls": row[0] or 0,
                    "answered": row[1] or 0,
                    "leads_called": row[2] or 0,
                    "avg_duration": float(row[3] or 0),
                    "total_duration": int(row[4] or 0),
                }
            return {
                "total_calls": 0,
                "answered": 0,
                "leads_called": 0,
                "avg_duration": 0.0,
                "total_duration": 0,
            }

    def get_leads_called_count(self, campaign_id: int) -> int:
        """Get count of unique leads that have been called for a campaign.

        Args:
            campaign_id: Campaign ID

        Returns:
            Number of unique leads with call records
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT COUNT(DISTINCT lead_id) 
                FROM call_history 
                WHERE campaign_id = ? AND lead_id IS NOT NULL
                """,
                (campaign_id,),
            )
            row = cursor.fetchone()
            return row[0] if row else 0

    def get_call_history_filtered(
        self,
        status: Optional[str] = None,
        disposition: Optional[str] = None,
        campaign_id: Optional[int] = None,
        agent_id: Optional[int] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        search_phone: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "DESC",
        page: int = 1,
        limit: int = 50,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Get filtered and paginated call history with total count.

        Optimized query using SQL-level filtering, sorting, and pagination.
        Uses parameterized queries to prevent SQL injection.

        Args:
            status: Filter by lead status (if joined with leads table)
            disposition: Filter by call disposition
            campaign_id: Filter by campaign ID
            agent_id: Filter by agent/bot ID
            date_from: Filter calls on or after this date (ISO format: YYYY-MM-DD)
            date_to: Filter calls on or before this date (ISO format: YYYY-MM-DD)
            search_phone: Search by phone number (partial match)
            sort_by: Column to sort by (created_at, duration, disposition)
            sort_order: Sort direction (ASC or DESC)
            page: Page number (1-indexed)
            limit: Number of records per page

        Returns:
            Tuple of (list of call records with decrypted phones, total count)
        """
        # Whitelist allowed sort columns to prevent SQL injection
        allowed_sort_columns = frozenset(
            {
                "id",
                "created_at",
                "duration",
                "disposition",
                "campaign_id",
                "bot_id",
                "phone",
            }
        )
        if sort_by not in allowed_sort_columns:
            sort_by = "created_at"

        # Validate sort order
        sort_order = "DESC" if sort_order.upper() != "ASC" else "ASC"

        # Calculate offset for pagination
        offset = (max(1, page) - 1) * limit

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Build WHERE clauses dynamically
            where_clauses = ["1=1"]
            params: List[Any] = []

            if disposition is not None:
                where_clauses.append("ch.disposition = ?")
                params.append(disposition)

            if campaign_id is not None:
                where_clauses.append("ch.campaign_id = ?")
                params.append(campaign_id)

            if agent_id is not None:
                where_clauses.append("ch.bot_id = ?")
                params.append(agent_id)

            if date_from is not None:
                where_clauses.append("DATE(ch.created_at) >= DATE(?)")
                params.append(date_from)

            if date_to is not None:
                where_clauses.append("DATE(ch.created_at) <= DATE(?)")
                params.append(date_to)

            if search_phone is not None and search_phone.strip():
                # For encrypted phones, we need to search differently
                # Try to encrypt the search term for exact match
                encrypted_search = encrypt_phone(search_phone.strip())
                # Use OR to check both encrypted and legacy unencrypted
                where_clauses.append("(ch.phone = ? OR ch.phone LIKE ?)")
                params.append(encrypted_search)
                params.append(f"%{search_phone.strip()}%")

            where_sql = " AND ".join(where_clauses)

            # Get total count first (for pagination metadata)
            count_query = f"""
                SELECT COUNT(*) 
                FROM call_history ch
                WHERE {where_sql}
            """
            cursor.execute(count_query, params)
            total_count = cursor.fetchone()[0]

            # Get paginated results
            # Note: sort_by and sort_order are validated above, safe to use in f-string
            data_query = f"""
                SELECT ch.*, 
                       c.name as campaign_name,
                       a.name as agent_name
                FROM call_history ch
                LEFT JOIN campaigns c ON ch.campaign_id = c.id
                LEFT JOIN agents a ON ch.bot_id = a.id
                WHERE {where_sql}
                ORDER BY ch.{sort_by} {sort_order}
                LIMIT ? OFFSET ?
            """
            params.extend([limit, offset])
            cursor.execute(data_query, params)

            records = []
            for row in cursor.fetchall():
                record = dict(row)
                # Decrypt phone number (handles legacy unencrypted data)
                if record.get("phone"):
                    record["phone"] = decrypt_phone(record["phone"])
                records.append(record)

            return records, total_count

    def get_call_history_stats(
        self,
        disposition: Optional[str] = None,
        campaign_id: Optional[int] = None,
        agent_id: Optional[int] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get aggregated statistics for call history with optional filters.

        Optimized to run all aggregations in minimal queries.

        Args:
            disposition: Filter by call disposition
            campaign_id: Filter by campaign ID
            agent_id: Filter by agent/bot ID
            date_from: Filter calls on or after this date (ISO format: YYYY-MM-DD)
            date_to: Filter calls on or before this date (ISO format: YYYY-MM-DD)

        Returns:
            Dictionary containing:
                - total_calls: Total number of calls matching filters
                - calls_by_disposition: Dict mapping disposition -> count
                - calls_by_campaign: Dict mapping campaign_id -> {name, count}
                - calls_by_agent: Dict mapping agent_id -> {name, count}
                - average_duration: Average call duration in seconds
                - calls_per_day: List of {date, count} for charting
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Build base WHERE clause for all queries
            where_clauses = ["1=1"]
            params: List[Any] = []

            if disposition is not None:
                where_clauses.append("ch.disposition = ?")
                params.append(disposition)

            if campaign_id is not None:
                where_clauses.append("ch.campaign_id = ?")
                params.append(campaign_id)

            if agent_id is not None:
                where_clauses.append("ch.bot_id = ?")
                params.append(agent_id)

            if date_from is not None:
                where_clauses.append("DATE(ch.created_at) >= DATE(?)")
                params.append(date_from)

            if date_to is not None:
                where_clauses.append("DATE(ch.created_at) <= DATE(?)")
                params.append(date_to)

            where_sql = " AND ".join(where_clauses)

            # Query 1: Total calls and average duration
            summary_query = f"""
                SELECT 
                    COUNT(*) as total_calls,
                    COALESCE(AVG(ch.duration), 0) as avg_duration,
                    COALESCE(SUM(ch.duration), 0) as total_duration
                FROM call_history ch
                WHERE {where_sql}
            """
            cursor.execute(summary_query, params)
            summary_row = cursor.fetchone()
            total_calls = summary_row[0] or 0
            average_duration = float(summary_row[1] or 0)
            total_duration = int(summary_row[2] or 0)

            # Query 2: Calls by disposition
            disposition_query = f"""
                SELECT ch.disposition, COUNT(*) as count
                FROM call_history ch
                WHERE {where_sql}
                GROUP BY ch.disposition
                ORDER BY count DESC
            """
            cursor.execute(disposition_query, params)
            calls_by_disposition = {}
            for row in cursor.fetchall():
                disp = row[0] or "unknown"
                calls_by_disposition[disp] = row[1]

            # Query 3: Calls by campaign (with campaign name)
            campaign_query = f"""
                SELECT ch.campaign_id, c.name, COUNT(*) as count
                FROM call_history ch
                LEFT JOIN campaigns c ON ch.campaign_id = c.id
                WHERE {where_sql}
                GROUP BY ch.campaign_id
                ORDER BY count DESC
            """
            cursor.execute(campaign_query, params)
            calls_by_campaign = {}
            for row in cursor.fetchall():
                camp_id = row[0]
                if camp_id is not None:
                    calls_by_campaign[camp_id] = {
                        "name": row[1] or f"Campaign {camp_id}",
                        "count": row[2],
                    }

            # Query 4: Calls by agent (with agent name)
            agent_query = f"""
                SELECT ch.bot_id, a.name, COUNT(*) as count
                FROM call_history ch
                LEFT JOIN agents a ON ch.bot_id = a.id
                WHERE {where_sql}
                GROUP BY ch.bot_id
                ORDER BY count DESC
            """
            cursor.execute(agent_query, params)
            calls_by_agent = {}
            for row in cursor.fetchall():
                agent_id_val = row[0]
                if agent_id_val is not None:
                    calls_by_agent[agent_id_val] = {
                        "name": row[1] or f"Agent {agent_id_val}",
                        "count": row[2],
                    }

            # Query 5: Calls per day (for charting) - last 30 days by default
            # Using the same filters but grouping by date
            daily_query = f"""
                SELECT DATE(ch.created_at) as call_date, COUNT(*) as count
                FROM call_history ch
                WHERE {where_sql}
                GROUP BY DATE(ch.created_at)
                ORDER BY call_date ASC
            """
            cursor.execute(daily_query, params)
            calls_per_day = []
            for row in cursor.fetchall():
                calls_per_day.append({"date": row[0], "count": row[1]})

            return {
                "total_calls": total_calls,
                "average_duration": average_duration,
                "total_duration": total_duration,
                "calls_by_disposition": calls_by_disposition,
                "calls_by_campaign": calls_by_campaign,
                "calls_by_agent": calls_by_agent,
                "calls_per_day": calls_per_day,
            }

    # ==================== AGENTS CRUD ====================

    def create_agent(
        self,
        name: str,
        prompt: str,
        voice_model: str = "alloy",
        speed: float = 1.0,
        pitch: float = 1.0,
        temperature: float = 0.7,
        interrupt_sensitivity: float = 0.5,
        vm_message: Optional[str] = None,
        llm_provider: str = "groq",
    ) -> Optional[int]:
        """Create a new agent.

        Args:
            name: Agent name (unique)
            prompt: Agent system prompt
            voice_model: Voice model ID
            speed: Speech speed multiplier
            pitch: Voice pitch multiplier
            temperature: LLM temperature
            interrupt_sensitivity: Interrupt detection sensitivity
            vm_message: Voicemail message
            llm_provider: LLM provider (groq, gemini)

        Returns:
            Agent ID if successful, None otherwise
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO agents
                    (name, prompt, voice_model, speed, pitch, temperature, interrupt_sensitivity, vm_message, llm_provider)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        name,
                        prompt,
                        voice_model,
                        speed,
                        pitch,
                        temperature,
                        interrupt_sensitivity,
                        vm_message,
                        llm_provider,
                    ),
                )
                return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

    def get_agent(self, agent_id: int) -> Optional[Dict[str, Any]]:
        """Get agent by ID.

        Args:
            agent_id: Agent ID

        Returns:
            Agent data as dictionary or None if not found
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM agents WHERE id = ?", (agent_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_all_agents(self) -> List[Dict[str, Any]]:
        """Get all agents.

        Returns:
            List of agent dictionaries
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM agents ORDER BY created_at DESC")
            return [dict(row) for row in cursor.fetchall()]

    def update_agent(self, agent_id: int, **kwargs) -> bool:
        """Update agent fields.

        Args:
            agent_id: Agent ID
            **kwargs: Fields to update

        Returns:
            True if successful, False otherwise

        Raises:
            ValueError: If any field name is not in the allowed whitelist
        """
        if not kwargs:
            return False

        # Validate all field names against whitelist to prevent SQL injection
        _validate_fields(set(kwargs.keys()), ALLOWED_AGENT_FIELDS, "agents")

        fields = ", ".join([f"{k} = ?" for k in kwargs.keys()])
        values = list(kwargs.values()) + [agent_id]

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"UPDATE agents SET {fields} WHERE id = ?", values)
            return cursor.rowcount > 0

    def delete_agent(self, agent_id: int) -> bool:
        """Delete agent by ID.

        Args:
            agent_id: Agent ID

        Returns:
            True if successful, False otherwise
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM agents WHERE id = ?", (agent_id,))
            return cursor.rowcount > 0

    # ==================== DNC LIST CRUD ====================

    def add_to_dnc(self, phone: str, reason: Optional[str] = None) -> Optional[int]:
        """Add phone number to Do Not Call list.

        Args:
            phone: Phone number
            reason: Reason for adding to DNC

        Returns:
            DNC record ID if successful, None otherwise
        """
        # Encrypt phone number for PII protection
        encrypted_phone = encrypt_phone(phone) if phone else phone

        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO dnc_list (phone, reason)
                    VALUES (?, ?)
                """,
                    (encrypted_phone, reason),
                )
                return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

    def is_dnc(self, phone: str) -> bool:
        """Check if phone number is on DNC list.

        Args:
            phone: Phone number to check (plaintext)

        Returns:
            True if on DNC list, False otherwise
        """
        # Try encrypted lookup first
        encrypted_phone = encrypt_phone(phone) if phone else phone
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM dnc_list WHERE phone = ?", (encrypted_phone,))
            if cursor.fetchone() is not None:
                return True
            # Fallback to unencrypted lookup for legacy data
            cursor.execute("SELECT 1 FROM dnc_list WHERE phone = ?", (phone,))
            return cursor.fetchone() is not None

    def get_dnc_list(self) -> List[Dict[str, Any]]:
        """Get all DNC list entries.

        Returns:
            List of DNC entry dictionaries with decrypted phone numbers
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM dnc_list ORDER BY added_at DESC")
            entries = []
            for row in cursor.fetchall():
                entry = dict(row)
                # Decrypt phone number (handles legacy unencrypted data)
                if entry.get("phone"):
                    entry["phone"] = decrypt_phone(entry["phone"])
                entries.append(entry)
            return entries

    def remove_from_dnc(self, phone: str) -> bool:
        """Remove phone number from DNC list.

        Args:
            phone: Phone number to remove (plaintext)

        Returns:
            True if successful, False otherwise
        """
        # Try encrypted deletion first, then fallback to unencrypted for legacy data
        encrypted_phone = encrypt_phone(phone) if phone else phone
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM dnc_list WHERE phone = ?", (encrypted_phone,))
            if cursor.rowcount > 0:
                return True
            # Fallback to unencrypted deletion for legacy data
            cursor.execute("DELETE FROM dnc_list WHERE phone = ?", (phone,))
            return cursor.rowcount > 0

    def check_dnc_batch(self, phones: List[str]) -> Set[str]:
        """Check multiple phone numbers against DNC list in a single query.

        Args:
            phones: List of phone numbers to check (plaintext)

        Returns:
            Set of phone numbers (plaintext) that are on the DNC list
        """
        if not phones:
            return set()

        # Create encrypted versions for lookup
        encrypted_phones = [encrypt_phone(p) if p else p for p in phones]

        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Check both encrypted and unencrypted (for legacy data)
            all_search = encrypted_phones + phones
            placeholders = ",".join("?" * len(all_search))
            cursor.execute(
                f"SELECT phone FROM dnc_list WHERE phone IN ({placeholders})",
                all_search,
            )
            # Get matching encrypted/unencrypted phones and decrypt them
            dnc_phones = set()
            for row in cursor.fetchall():
                decrypted = decrypt_phone(row[0])
                dnc_phones.add(decrypted)
            # Return only phones from original input that are on DNC
            return set(phones) & dnc_phones

    def is_on_dnc_list(self, phone: str) -> Tuple[bool, Optional[str]]:
        """Check if phone number is on DNC list with reason.

        This is the primary method for DNC checks during dialing.
        Returns both the status and the reason for audit trails.

        Args:
            phone: Phone number to check (plaintext, should be normalized)

        Returns:
            Tuple of (is_on_dnc, reason) - reason is None if not on DNC
        """
        # Try encrypted lookup first
        encrypted_phone = encrypt_phone(phone) if phone else phone
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT reason, added_by, added_at FROM dnc_list WHERE phone = ?",
                (encrypted_phone,),
            )
            row = cursor.fetchone()
            if row:
                reason = row[0] or "On DNC list"
                return True, reason

            # Fallback to unencrypted lookup for legacy data
            cursor.execute(
                "SELECT reason, added_by, added_at FROM dnc_list WHERE phone = ?",
                (phone,),
            )
            row = cursor.fetchone()
            if row:
                reason = row[0] or "On DNC list"
                return True, reason
            return False, None

    def update_lead_status(
        self, lead_id: int, status: str, reason: Optional[str] = None
    ) -> bool:
        """Update lead status with optional reason tracking.

        Used for marking leads as dnc_blocked, completed, failed, etc.

        Args:
            lead_id: Lead ID to update
            status: New status (new, dialing, completed, failed, dnc_blocked, etc.)
            reason: Optional reason for status change

        Returns:
            True if updated successfully, False otherwise
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE leads SET status = ? WHERE id = ?", (status, lead_id)
            )
            return cursor.rowcount > 0

    # ==================== LEAD PERSISTENCE FOR CRASH RECOVERY ====================

    def set_lead_dialing(
        self,
        lead_id: int,
        campaign_id: int,
        bot_id: Optional[str] = None,
    ) -> bool:
        """Mark a lead as currently being dialed.

        Called when a lead enters leads_in_progress. Updates status to 'dialing'
        and sets last_dial_attempt timestamp for crash recovery.

        Args:
            lead_id: Lead ID
            campaign_id: Campaign ID
            bot_id: Bot ID handling this lead (optional, for debugging)

        Returns:
            True if updated successfully, False otherwise
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE leads 
                SET status = 'dialing', 
                    last_dial_attempt = CURRENT_TIMESTAMP,
                    campaign_id = ?
                WHERE id = ?
                """,
                (campaign_id, lead_id),
            )
            return cursor.rowcount > 0

    def complete_lead_call(
        self,
        lead_id: int,
        disposition: str,
        increment_attempts: bool = True,
    ) -> bool:
        """Mark a lead's call as completed with disposition.

        Called when a call completes (answered, no_answer, busy, failed, etc.).
        Updates status based on disposition and increments attempt count.

        Args:
            lead_id: Lead ID
            disposition: Call disposition (answered, no_answer, busy, failed, voicemail, etc.)
            increment_attempts: Whether to increment the attempts counter

        Returns:
            True if updated successfully, False otherwise
        """
        # Map dispositions to lead statuses
        status_map = {
            "answered": "completed",
            "completed": "completed",
            "no_answer": "retry",
            "busy": "retry",
            "failed": "retry",
            "voicemail": "voicemail",
            "dnc_blocked": "dnc_blocked",
        }
        new_status = status_map.get(disposition, "retry")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            if increment_attempts:
                cursor.execute(
                    """
                    UPDATE leads 
                    SET status = ?,
                        last_called = CURRENT_TIMESTAMP,
                        attempts = attempts + 1
                    WHERE id = ?
                    """,
                    (new_status, lead_id),
                )
            else:
                cursor.execute(
                    """
                    UPDATE leads 
                    SET status = ?,
                        last_called = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (new_status, lead_id),
                )
            return cursor.rowcount > 0

    def get_leads_in_dialing(
        self,
        campaign_id: Optional[int] = None,
        stale_threshold_seconds: int = 3600,
    ) -> List[Dict[str, Any]]:
        """Get leads that are currently marked as 'dialing'.

        Used for crash recovery - returns leads that were in progress when
        the system crashed. Optionally filters to only stale entries.

        Args:
            campaign_id: Optional filter by campaign ID
            stale_threshold_seconds: Only return leads older than this (default 1 hour)

        Returns:
            List of lead dictionaries with decrypted phone numbers
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT * FROM leads 
                WHERE status = 'dialing'
            """
            params = []

            if campaign_id is not None:
                query += " AND campaign_id = ?"
                params.append(campaign_id)

            if stale_threshold_seconds > 0:
                query += """ 
                    AND (last_dial_attempt IS NULL 
                         OR last_dial_attempt < datetime('now', ? || ' seconds'))
                """
                params.append(-stale_threshold_seconds)

            query += " ORDER BY last_dial_attempt ASC"
            cursor.execute(query, params)

            leads = []
            for row in cursor.fetchall():
                lead = dict(row)
                # Decrypt phone number (handles legacy unencrypted data)
                if lead.get("phone"):
                    lead["phone"] = decrypt_phone(lead["phone"])
                leads.append(lead)
            return leads

    def reset_stale_dialing_leads(
        self,
        stale_threshold_seconds: int = 3600,
        new_status: str = "retry",
    ) -> int:
        """Reset leads that have been in 'dialing' status too long.

        Used during startup to recover from crashes. Resets stale dialing
        leads back to retry status so they can be re-queued.

        Args:
            stale_threshold_seconds: Consider leads stale after this many seconds
            new_status: Status to set for stale leads (default 'retry')

        Returns:
            Number of leads reset
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE leads 
                SET status = ?
                WHERE status = 'dialing'
                  AND (last_dial_attempt IS NULL 
                       OR last_dial_attempt < datetime('now', ? || ' seconds'))
                """,
                (new_status, -stale_threshold_seconds),
            )
            return cursor.rowcount

    def sync_leads_in_progress(
        self,
        lead_ids_in_memory: List[int],
    ) -> Dict[str, int]:
        """Sync in-memory leads_in_progress with database state.

        Ensures database accurately reflects which leads are being dialed.
        Resets any DB leads marked as 'dialing' that are NOT in memory.

        Args:
            lead_ids_in_memory: List of lead IDs currently in leads_in_progress

        Returns:
            Dict with 'synced' (leads confirmed in DB) and 'reset' (stale leads reset)
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # First, ensure all in-memory leads are marked as dialing in DB
            synced = 0
            for lead_id in lead_ids_in_memory:
                cursor.execute(
                    """
                    UPDATE leads 
                    SET status = 'dialing', last_dial_attempt = CURRENT_TIMESTAMP
                    WHERE id = ? AND status != 'dialing'
                    """,
                    (lead_id,),
                )
                synced += cursor.rowcount

            # Reset any leads marked as 'dialing' in DB that are NOT in memory
            # (orphaned from previous crash)
            reset = 0
            if lead_ids_in_memory:
                placeholders = ",".join("?" * len(lead_ids_in_memory))
                cursor.execute(
                    f"""
                    UPDATE leads 
                    SET status = 'retry'
                    WHERE status = 'dialing' AND id NOT IN ({placeholders})
                    """,
                    lead_ids_in_memory,
                )
                reset = cursor.rowcount
            else:
                # No leads in memory, reset all dialing leads
                cursor.execute(
                    """
                    UPDATE leads 
                    SET status = 'retry'
                    WHERE status = 'dialing'
                    """
                )
                reset = cursor.rowcount

            return {"synced": synced, "reset": reset}

    def get_lead_id_by_phone(self, phone: str) -> Optional[int]:
        """Get lead ID by phone number.

        Args:
            phone: Phone number to look up (plaintext)

        Returns:
            Lead ID if found, None otherwise
        """
        # Try encrypted lookup first
        encrypted_phone = encrypt_phone(phone) if phone else phone
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM leads WHERE phone = ?", (encrypted_phone,))
            row = cursor.fetchone()
            if row:
                return row[0]
            # Fallback to unencrypted lookup for legacy data
            cursor.execute("SELECT id FROM leads WHERE phone = ?", (phone,))
            row = cursor.fetchone()
            return row[0] if row else None

    def log_dnc_check(
        self,
        phone: str,
        is_blocked: bool,
        reason: Optional[str] = None,
        campaign_id: Optional[int] = None,
        lead_id: Optional[int] = None,
    ) -> Optional[int]:
        """Log a DNC check for compliance audit trail.

        All DNC checks should be logged for TCPA compliance documentation.

        Args:
            phone: Phone number checked
            is_blocked: Whether the call was blocked
            reason: Reason for block (if blocked)
            campaign_id: Associated campaign ID
            lead_id: Associated lead ID

        Returns:
            Log entry ID if successful, None otherwise
        """
        # Encrypt phone number for PII protection
        encrypted_phone = encrypt_phone(phone) if phone else phone

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO compliance_violations
                (phone, violation_type, violation_reason, call_id)
                VALUES (?, ?, ?, ?)
                """,
                (
                    encrypted_phone,
                    "DNC_CHECK" if not is_blocked else "DNC_BLOCKED",
                    reason
                    or (
                        "Blocked - on DNC list"
                        if is_blocked
                        else "Allowed - not on DNC"
                    ),
                    f"campaign_{campaign_id}_lead_{lead_id}"
                    if campaign_id and lead_id
                    else None,
                ),
            )
            return cursor.lastrowid

    # ==================== SETTINGS CRUD ====================

    def set_setting(self, key: str, value: Any) -> bool:
        """Set a configuration setting.

        Args:
            key: Setting key
            value: Setting value (will be JSON serialized)

        Returns:
            True if successful, False otherwise
        """
        value_str = json.dumps(value) if not isinstance(value, str) else value

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO settings (key, value)
                VALUES (?, ?)
            """,
                (key, value_str),
            )
            return cursor.rowcount > 0

    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get a configuration setting.

        Args:
            key: Setting key
            default: Default value if setting not found

        Returns:
            Setting value (JSON deserialized) or default
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
            row = cursor.fetchone()

            if row is None:
                return default

            try:
                return json.loads(row[0])
            except (json.JSONDecodeError, TypeError):
                return row[0]

    def get_all_settings(self) -> Dict[str, Any]:
        """Get all settings as dictionary.

        Returns:
            Dictionary of all settings
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM settings")
            settings = {}
            for row in cursor.fetchall():
                try:
                    settings[row[0]] = json.loads(row[1])
                except (json.JSONDecodeError, TypeError):
                    settings[row[0]] = row[1]
            return settings

    # ==================== CONNECTION MANAGEMENT ====================

    def close_thread_connection(self) -> None:
        """Close the database connection for the current thread.

        Should be called when a thread is done with database operations
        to free up resources. The connection will be recreated automatically
        if the thread needs to access the database again.
        """
        conn = getattr(self._local, "connection", None)
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass  # Ignore errors on close
            finally:
                self._local.connection = None

    def checkpoint_and_close(self) -> None:
        """Checkpoint the WAL file and close all connections.

        This should be called during graceful shutdown to ensure all
        WAL data is written to the main database file. After calling
        this method, the database manager should not be used.
        """
        conn = getattr(self._local, "connection", None)
        if conn is None:
            # Create a temporary connection for checkpoint
            conn = sqlite3.connect(str(self.DB_PATH), timeout=30.0)

        try:
            # Checkpoint WAL to main database file
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            conn.commit()
        except Exception:
            pass  # Ignore checkpoint errors
        finally:
            try:
                conn.close()
            except Exception:
                pass
            self._local.connection = None


# Global database manager instance with thread-safe singleton
_db_manager = None
_db_manager_lock = threading.Lock()


def get_db() -> DatabaseManager:
    """Get global database manager instance (thread-safe singleton pattern).

    Uses double-check locking for thread-safe lazy initialization.

    Returns:
        DatabaseManager instance
    """
    global _db_manager
    # First check without lock (fast path)
    if _db_manager is None:
        # Acquire lock for thread-safe initialization
        with _db_manager_lock:
            # Double-check after acquiring lock
            if _db_manager is None:
                _db_manager = DatabaseManager()
    return _db_manager


def init_db():
    """Initialize database (create tables if they don't exist)."""
    get_db().init_db()
