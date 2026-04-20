"""
Authentication and session management utilities for Sonus AI.
Provides login validation, password management, and Streamlit session helpers.
"""

import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Optional, Tuple
import streamlit as st

# Configure logger for auth module
log = logging.getLogger(__name__)


class AuthManager:
    """Handles authentication and user session management."""

    CREDENTIALS_FILE = Path(__file__).parent.parent / "data" / "credentials.json"
    DEFAULT_SECRET_PHRASE = "sonus-reset-2024"

    def __init__(self):
        """Initialize auth manager and ensure credentials file exists."""
        self._ensure_credentials_file()

    def _ensure_credentials_file(self):
        """Create credentials file with default admin user if it doesn't exist."""
        try:
            self.CREDENTIALS_FILE.parent.mkdir(parents=True, exist_ok=True)
        except (OSError, IOError) as e:
            log.error(f"Failed to create credentials directory: {e}")
            return

        if not self.CREDENTIALS_FILE.exists():
            # SECURITY: initial admin password must be provided via env var on first boot.
            # Set INITIAL_ADMIN_PASSWORD in .env, then delete it after first successful login.
            initial_admin_pw = os.getenv("INITIAL_ADMIN_PASSWORD")
            if not initial_admin_pw:
                raise RuntimeError(
                    "Cannot bootstrap admin user: set INITIAL_ADMIN_PASSWORD env var. "
                    "See SECURITY_ROTATION.md."
                )
            default_credentials = {
                "users": {
                    "admin": {
                        "password_hash": self._hash_password(initial_admin_pw),
                        "role": "admin",
                        "created_at": "2024-01-01T00:00:00",
                    }
                }
            }
            try:
                with open(self.CREDENTIALS_FILE, "w") as f:
                    json.dump(default_credentials, f, indent=2)
            except (OSError, IOError) as e:
                log.error(f"Failed to create credentials file: {e}")
            except (TypeError, ValueError) as e:
                log.error(f"Failed to serialize default credentials: {e}")

    def _hash_password(self, password: str) -> str:
        """Hash password using SHA-256.

        Args:
            password: Plain text password

        Returns:
            Hexadecimal hash string
        """
        return hashlib.sha256(password.encode()).hexdigest()

    def _load_credentials(self) -> dict:
        """Load credentials from JSON file.

        Returns:
            Dictionary containing user credentials, empty dict on failure
        """
        try:
            with open(self.CREDENTIALS_FILE, "r") as f:
                return json.load(f)
        except FileNotFoundError:
            log.warning(
                f"Credentials file not found, creating default: {self.CREDENTIALS_FILE}"
            )
            self._ensure_credentials_file()
            try:
                with open(self.CREDENTIALS_FILE, "r") as f:
                    return json.load(f)
            except (OSError, IOError, json.JSONDecodeError) as e:
                log.error(f"Failed to load credentials after recreation: {e}")
                return {"users": {}}
        except json.JSONDecodeError as e:
            log.error(f"Corrupt credentials file, attempting recreation: {e}")
            self._ensure_credentials_file()
            try:
                with open(self.CREDENTIALS_FILE, "r") as f:
                    return json.load(f)
            except (OSError, IOError, json.JSONDecodeError) as e:
                log.error(f"Failed to load credentials after recreation: {e}")
                return {"users": {}}
        except (OSError, IOError) as e:
            log.error(f"Failed to read credentials file: {e}")
            return {"users": {}}
        except Exception as e:
            log.error(f"Unexpected error loading credentials: {e}")
            return {"users": {}}

    def _save_credentials(self, credentials: dict) -> bool:
        """Save credentials to JSON file.

        Args:
            credentials: Dictionary containing user credentials

        Returns:
            True if save succeeded, False otherwise
        """
        try:
            with open(self.CREDENTIALS_FILE, "w") as f:
                json.dump(credentials, f, indent=2)
            return True
        except (OSError, IOError) as e:
            log.error(f"Failed to write credentials file: {e}")
            return False
        except (TypeError, ValueError) as e:
            log.error(f"Failed to serialize credentials to JSON: {e}")
            return False
        except Exception as e:
            log.error(f"Unexpected error saving credentials: {e}")
            return False

    def validate_login(
        self, username: str, password: str
    ) -> Tuple[bool, Optional[str]]:
        """Validate user login credentials.

        Args:
            username: Username to validate
            password: Password to validate

        Returns:
            Tuple of (success: bool, error_message: Optional[str])
        """
        try:
            if not username or not password:
                return False, "Username and password are required"

            credentials = self._load_credentials()
            users = credentials.get("users", {})

            if username not in users:
                return False, "Invalid username or password"

            user_data = users[username]
            if not isinstance(user_data, dict):
                log.error(f"Invalid user data format for user: {username}")
                return False, "Authentication error"

            password_hash = self._hash_password(password)

            if password_hash != user_data.get("password_hash"):
                return False, "Invalid username or password"

            return True, None
        except Exception as e:
            log.error(f"Unexpected error during login validation: {e}")
            return False, "Authentication error"

    def change_password(
        self, secret_phrase: str, new_password: str, username: str = "admin"
    ) -> Tuple[bool, Optional[str]]:
        """Change user password using secret phrase verification.

        Args:
            secret_phrase: Secret phrase for password reset authorization
            new_password: New password to set
            username: Username to change password for (default: admin)

        Returns:
            Tuple of (success: bool, error_message: Optional[str])
        """
        try:
            if secret_phrase != self.DEFAULT_SECRET_PHRASE:
                return False, "Invalid secret phrase"

            if not new_password or len(new_password) < 6:
                return False, "Password must be at least 6 characters long"

            credentials = self._load_credentials()
            users = credentials.get("users", {})

            if username not in users:
                return False, f"User '{username}' not found"

            if not isinstance(users[username], dict):
                log.error(f"Invalid user data format for user: {username}")
                return False, "Password change error"

            users[username]["password_hash"] = self._hash_password(new_password)
            credentials["users"] = users

            if not self._save_credentials(credentials):
                return False, "Failed to save new password"

            return True, None
        except Exception as e:
            log.error(f"Unexpected error during password change: {e}")
            return False, "Password change error"

    def is_authenticated(self) -> bool:
        """Check if current session is authenticated.

        Returns:
            True if user is authenticated, False otherwise
        """
        try:
            if "authenticated" not in st.session_state:
                return False
            return bool(st.session_state.authenticated)
        except Exception as e:
            log.error(f"Error checking authentication state: {e}")
            return False

    def login_user(self, username: str) -> bool:
        """Mark user as authenticated in session state.

        Args:
            username: Username to login

        Returns:
            True if login succeeded, False otherwise
        """
        try:
            st.session_state.authenticated = True
            st.session_state.username = username
            return True
        except Exception as e:
            log.error(f"Error setting login state: {e}")
            return False

    def logout_user(self) -> bool:
        """Clear authentication from session state.

        Returns:
            True if logout succeeded, False otherwise
        """
        try:
            st.session_state.authenticated = False
            if "username" in st.session_state:
                del st.session_state.username
            return True
        except Exception as e:
            log.error(f"Error clearing logout state: {e}")
            return False

    def get_current_user(self) -> Optional[str]:
        """Get currently logged in username.

        Returns:
            Username if authenticated, None otherwise
        """
        try:
            if self.is_authenticated():
                return st.session_state.get("username")
            return None
        except Exception as e:
            log.error(f"Error getting current user: {e}")
            return None

    def require_auth(self) -> bool:
        """Require authentication for a page. Redirects to login if not authenticated.

        Returns:
            True if authenticated, False otherwise
        """
        try:
            if not self.is_authenticated():
                st.warning("Please log in to access this page")
                return False
            return True
        except Exception as e:
            log.error(f"Error checking auth requirement: {e}")
            return False


# Global auth manager instance
_auth_manager = None


def get_auth_manager() -> AuthManager:
    """Get global auth manager instance (singleton pattern).

    Returns:
        AuthManager instance
    """
    global _auth_manager
    if _auth_manager is None:
        try:
            _auth_manager = AuthManager()
        except Exception as e:
            log.error(f"Failed to initialize AuthManager: {e}")
            raise
    return _auth_manager


# Convenience functions for common operations
def validate_login(username: str, password: str) -> Tuple[bool, Optional[str]]:
    """Validate user login credentials.

    Args:
        username: Username to validate
        password: Password to validate

    Returns:
        Tuple of (success: bool, error_message: Optional[str])
    """
    return get_auth_manager().validate_login(username, password)


def change_password(
    secret_phrase: str, new_password: str, username: str = "admin"
) -> Tuple[bool, Optional[str]]:
    """Change user password using secret phrase verification.

    Args:
        secret_phrase: Secret phrase for password reset authorization
        new_password: New password to set
        username: Username to change password for (default: admin)

    Returns:
        Tuple of (success: bool, error_message: Optional[str])
    """
    return get_auth_manager().change_password(secret_phrase, new_password, username)


def is_authenticated() -> bool:
    """Check if current session is authenticated.

    Returns:
        True if user is authenticated, False otherwise
    """
    return get_auth_manager().is_authenticated()


def login_user(username: str):
    """Mark user as authenticated in session state.

    Args:
        username: Username to login
    """
    get_auth_manager().login_user(username)


def logout_user():
    """Clear authentication from session state."""
    get_auth_manager().logout_user()


def get_current_user() -> Optional[str]:
    """Get currently logged in username.

    Returns:
        Username if authenticated, None otherwise
    """
    return get_auth_manager().get_current_user()


def require_auth() -> bool:
    """Require authentication for a page.

    Returns:
        True if authenticated, False otherwise
    """
    return get_auth_manager().require_auth()
