"""
Asterisk AMI (Manager Interface) client for Sonus AI.

Provides call control via Asterisk:
- Originate outbound calls
- Redirect calls to AVR bot extensions
- Monitor call status
- Hangup calls
"""

import asyncio
import logging
import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from core.telephony_base import (
    TelephonyProvider,
    CallInfo,
    DialResult,
    HangupResult,
)

logger = logging.getLogger(__name__)

# ========== Input Validation Constants (WHITELIST APPROACH) ==========
PHONE_MIN_DIGITS = 10
PHONE_MAX_DIGITS = 15

# Whitelist patterns - ONLY these formats are allowed (prevents command injection)
# Phone number: optional + prefix followed by 10-15 digits only
PHONE_WHITELIST_PATTERN = re.compile(r"^\+?[0-9]{10,15}$")
# E.164 format: + followed by 10-15 digits
E164_WHITELIST_PATTERN = re.compile(r"^\+[0-9]{10,15}$")
# Alphanumeric caller ID (for internal names): letters, numbers, max 32 chars
ALPHANUMERIC_CALLER_ID_PATTERN = re.compile(r"^[a-zA-Z0-9]{1,32}$")
# Extension whitelist: alphanumeric with underscore/hyphen, 1-32 chars
EXTENSION_WHITELIST_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")
# Context whitelist: alphanumeric with underscore/hyphen, 1-64 chars
CONTEXT_WHITELIST_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
# Trunk name whitelist: alphanumeric with underscore/hyphen, 1-32 chars
TRUNK_WHITELIST_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")
# Channel name whitelist: PJSIP/SIP channel format
CHANNEL_WHITELIST_PATTERN = re.compile(r"^[a-zA-Z0-9/_.-]{1,128}$")


class InputValidationError(ValueError):
    """Raised when input validation fails."""

    pass


def validate_phone_number(phone: str) -> Tuple[bool, str, str]:
    """
    Validate and normalize a phone number using WHITELIST approach.

    Only allows digits 0-9 and optional + prefix, length 10-15 digits.
    This prevents command injection by rejecting any non-whitelisted characters.

    Args:
        phone: Raw phone number string

    Returns:
        Tuple of (is_valid, normalized_number, error_message)
    """
    if not phone:
        return False, "", "Phone number cannot be empty"

    if not isinstance(phone, str):
        return False, "", f"Phone number must be a string, got {type(phone).__name__}"

    # Strip whitespace only
    phone = phone.strip()

    # WHITELIST CHECK FIRST: Reject if contains ANY non-whitelisted characters
    # Only allow: digits, +, and common separators (-, space, parens, dots) for flexibility
    # Then we extract just digits for the normalized form
    allowed_chars_pattern = re.compile(r"^[\+0-9()\-\.\s]+$")
    if not allowed_chars_pattern.match(phone):
        return (
            False,
            "",
            "Phone number rejected: contains invalid characters. Only digits, +, -, (), ., and spaces allowed.",
        )

    # Extract only digits for normalization
    digits_only = re.sub(r"[^0-9]", "", phone)

    # Handle US numbers with country code (11 digits starting with 1)
    if len(digits_only) == 11 and digits_only.startswith("1"):
        digits_only = digits_only[1:]

    # Build normalized form
    normalized = digits_only

    # WHITELIST CHECK: Must match strict digit pattern
    if not PHONE_WHITELIST_PATTERN.match(normalized):
        return (
            False,
            "",
            f"Phone number rejected: must be 10-15 digits only (got {len(digits_only)} digits)",
        )

    # Validate length explicitly
    if len(normalized) < PHONE_MIN_DIGITS:
        return (
            False,
            "",
            f"Phone number too short: {len(normalized)} digits (minimum {PHONE_MIN_DIGITS})",
        )

    if len(normalized) > PHONE_MAX_DIGITS:
        return (
            False,
            "",
            f"Phone number too long: {len(normalized)} digits (maximum {PHONE_MAX_DIGITS})",
        )

    return True, normalized, "OK"


def validate_caller_id(caller_id: str) -> Tuple[bool, str]:
    """
    Validate caller ID format using WHITELIST approach.

    Allowed formats:
    - E.164: + followed by 10-15 digits
    - Alphanumeric: letters and numbers only, max 32 chars (for internal names)
    - Empty string (uses default)

    This prevents command injection by rejecting any non-whitelisted characters.

    Args:
        caller_id: Caller ID string

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not caller_id:
        return True, "OK"

    if not isinstance(caller_id, str):
        return False, f"Caller ID must be a string, got {type(caller_id).__name__}"

    # Strip whitespace
    caller_id = caller_id.strip()

    # WHITELIST CHECK 1: E.164 format (+ followed by 10-15 digits)
    if E164_WHITELIST_PATTERN.match(caller_id):
        return True, "OK"

    # WHITELIST CHECK 2: Alphanumeric internal name (letters/numbers only, max 32 chars)
    if ALPHANUMERIC_CALLER_ID_PATTERN.match(caller_id):
        return True, "OK"

    return (
        False,
        f"Invalid caller_id format: '{caller_id}'. Must be E.164 format (+XXXXXXXXXXX with 10-15 digits) or alphanumeric (max 32 chars)",
    )


def sanitize_for_asterisk(value: str, value_type: str = "phone") -> str:
    """
    Validate a string value for Asterisk CLI using WHITELIST approach.

    REJECTS (does not sanitize) any value that doesn't match the whitelist.
    This prevents command injection by only allowing known-safe patterns.

    Args:
        value: Raw string value
        value_type: Type of value - "phone", "extension", "context", or "trunk"

    Returns:
        The original value if it passes whitelist validation

    Raises:
        InputValidationError: If value doesn't match the whitelist pattern
    """
    if not value:
        return ""

    if not isinstance(value, str):
        raise InputValidationError(
            f"Value must be a string, got {type(value).__name__}"
        )

    # Strip whitespace
    value = value.strip()

    # WHITELIST VALIDATION based on type - REJECT if no match
    if value_type == "phone":
        # Phone numbers: optional + followed by 10-15 digits only
        if not PHONE_WHITELIST_PATTERN.match(value):
            raise InputValidationError(
                f"Phone number rejected: must match pattern +?[0-9]{{10,15}}, got '{value}'"
            )
    elif value_type == "extension":
        # Extensions: alphanumeric with underscore/hyphen, 1-32 chars
        if not EXTENSION_WHITELIST_PATTERN.match(value):
            raise InputValidationError(
                f"Extension rejected: must match pattern [a-zA-Z0-9_-]{{1,32}}, got '{value}'"
            )
    elif value_type == "context":
        # Contexts: alphanumeric with underscore/hyphen, 1-64 chars
        if not CONTEXT_WHITELIST_PATTERN.match(value):
            raise InputValidationError(
                f"Context rejected: must match pattern [a-zA-Z0-9_-]{{1,64}}, got '{value}'"
            )
    elif value_type == "trunk":
        # Trunk names: alphanumeric with underscore/hyphen, 1-32 chars
        if not TRUNK_WHITELIST_PATTERN.match(value):
            raise InputValidationError(
                f"Trunk name rejected: must match pattern [a-zA-Z0-9_-]{{1,32}}, got '{value}'"
            )
    else:
        raise InputValidationError(f"Unknown value_type: {value_type}")

    # Value passed whitelist - return as-is (no sanitization needed)
    return value


def validate_extension(extension: str) -> Tuple[bool, str]:
    """
    Validate Asterisk extension format using WHITELIST approach.

    Only allows alphanumeric characters, underscore, and hyphen.
    Maximum 32 characters.
    """
    if not extension:
        return False, "Extension cannot be empty"

    if not isinstance(extension, str):
        return False, f"Extension must be a string, got {type(extension).__name__}"

    # Strip whitespace
    extension = extension.strip()

    # WHITELIST CHECK: alphanumeric with underscore/hyphen, 1-32 chars
    if not EXTENSION_WHITELIST_PATTERN.match(extension):
        return (
            False,
            f"Extension rejected: must be alphanumeric with _/- only, 1-32 chars. Got: '{extension}'",
        )

    return True, "OK"


def validate_context(context: str) -> Tuple[bool, str]:
    """
    Validate Asterisk context format using WHITELIST approach.

    Only allows alphanumeric characters, underscore, and hyphen.
    Maximum 64 characters.
    """
    if not context:
        return False, "Context cannot be empty"

    if not isinstance(context, str):
        return False, f"Context must be a string, got {type(context).__name__}"

    # Strip whitespace
    context = context.strip()

    # WHITELIST CHECK: alphanumeric with underscore/hyphen, 1-64 chars
    if not CONTEXT_WHITELIST_PATTERN.match(context):
        return (
            False,
            f"Context rejected: must be alphanumeric with _/- only, 1-64 chars. Got: '{context}'",
        )

    return True, "OK"


def validate_trunk_name(trunk: str) -> Tuple[bool, str]:
    """
    Validate Asterisk trunk name using WHITELIST approach.

    Only allows alphanumeric characters, underscore, and hyphen.
    Maximum 32 characters.
    """
    if not trunk:
        return False, "Trunk name cannot be empty"

    if not isinstance(trunk, str):
        return False, f"Trunk name must be a string, got {type(trunk).__name__}"

    # Strip whitespace
    trunk = trunk.strip()

    # WHITELIST CHECK: alphanumeric with underscore/hyphen, 1-32 chars
    if not TRUNK_WHITELIST_PATTERN.match(trunk):
        return (
            False,
            f"Trunk name rejected: must be alphanumeric with _/- only, 1-32 chars. Got: '{trunk}'",
        )

    return True, "OK"


def validate_channel_name(channel: str) -> Tuple[bool, str]:
    """
    Validate Asterisk channel name using WHITELIST approach.

    Only allows alphanumeric characters, underscore, hyphen, slash, and dot.
    Maximum 128 characters.
    """
    if not channel:
        return False, "Channel name cannot be empty"

    if not isinstance(channel, str):
        return False, f"Channel name must be a string, got {type(channel).__name__}"

    # Strip whitespace
    channel = channel.strip()

    # WHITELIST CHECK: channel format (PJSIP/xxx, SIP/xxx, etc.)
    if not CHANNEL_WHITELIST_PATTERN.match(channel):
        return (
            False,
            f"Channel name rejected: must be alphanumeric with /_.- only, 1-128 chars. Got: '{channel}'",
        )

    return True, "OK"


@dataclass
class AMIConfig:
    """Asterisk AMI connection configuration."""

    host: str = "127.0.0.1"
    port: int = 5038
    username: str = "admin"
    # SECURITY: no default; must be provided via utils.config.Config.ASTERISK_AMI_PASSWORD (env var).
    password: str = ""
    timeout: float = 10.0


class AsteriskAMI(TelephonyProvider):
    """
    Async Asterisk Manager Interface client.

    Provides call control for AVR bot integration:
    - Originate calls via SIP trunk
    - Route calls to AudioSocket bot extensions
    - Monitor and manage call state

    Inherits from TelephonyProvider for unified telephony abstraction.
    """

    def __init__(self, config: Optional[AMIConfig] = None):
        self.config = config or AMIConfig()
        self._reader: Optional[asyncio.StreamReader] = None
        self._writer: Optional[asyncio.StreamWriter] = None
        self._connected = False
        self._action_id = 0
        self._lock = asyncio.Lock()
        self._pending_responses: Dict[str, asyncio.Future] = {}
        self._event_handlers: Dict[str, Callable] = {}
        self._read_task: Optional[asyncio.Task] = None
        self._active_channels: Dict[str, Dict[str, Any]] = {}

    @property
    def provider_name(self) -> str:
        """Return the name of this telephony provider."""
        return "asterisk"

    @property
    def connected(self) -> bool:
        """Legacy property for backward compatibility."""
        return self._connected

    async def connect(self) -> bool:
        """Connect and authenticate to Asterisk AMI."""
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.config.host, self.config.port),
                timeout=self.config.timeout,
            )

            # Read initial banner
            banner = await self._reader.readline()
            logger.debug(f"AMI banner: {banner.decode().strip()}")

            # Send login action directly (can't use _send_action yet as _read_loop isn't started)
            action_id = self._next_action_id()
            login_msg = (
                f"Action: Login\r\n"
                f"ActionID: {action_id}\r\n"
                f"Username: {self.config.username}\r\n"
                f"Secret: {self.config.password}\r\n"
                f"\r\n"
            )
            self._writer.write(login_msg.encode())
            await self._writer.drain()

            # Read login response directly
            response_text = ""
            while True:
                line = await asyncio.wait_for(
                    self._reader.readline(), timeout=self.config.timeout
                )
                line_str = line.decode().strip()
                if not line_str:  # Empty line = end of response
                    break
                response_text += line_str + "\n"

            # Parse response
            response = {}
            for line in response_text.split("\n"):
                if ": " in line:
                    key, value = line.split(": ", 1)
                    response[key] = value

            if response.get("Response") == "Success":
                self._connected = True
                # Start background reader for events
                self._read_task = asyncio.create_task(self._read_loop())
                logger.info(
                    f"Connected to Asterisk AMI at {self.config.host}:{self.config.port}"
                )
                return True
            else:
                logger.error(f"AMI login failed: {response}")
                await self.disconnect()
                return False

        except asyncio.TimeoutError:
            logger.error(
                f"AMI connection timeout to {self.config.host}:{self.config.port}"
            )
            return False
        except Exception as e:
            logger.error(f"AMI connection error: {e}")
            return False

    async def disconnect(self):
        """Disconnect from AMI."""
        self._connected = False

        if self._read_task:
            self._read_task.cancel()
            try:
                await self._read_task
            except asyncio.CancelledError:
                pass

        if self._writer:
            try:
                # Send logoff
                self._writer.write(b"Action: Logoff\r\n\r\n")
                await self._writer.drain()
                self._writer.close()
                await self._writer.wait_closed()
            except Exception:
                pass

        self._reader = None
        self._writer = None
        logger.info("Disconnected from Asterisk AMI")

    def _next_action_id(self) -> str:
        """Generate unique action ID."""
        self._action_id += 1
        return f"sonus-{self._action_id}"

    async def _send_action(self, action: Dict) -> Dict:
        """
        Send an AMI action and wait for response.

        Args:
            action: Dictionary of action parameters

        Returns:
            Response dictionary
        """
        if not self._writer:
            raise ConnectionError("Not connected to AMI")

        async with self._lock:
            action_id = self._next_action_id()
            action["ActionID"] = action_id

            # Format action
            lines = [f"{k}: {v}" for k, v in action.items()]
            message = "\r\n".join(lines) + "\r\n\r\n"

            # Create future for response
            future = asyncio.get_event_loop().create_future()
            self._pending_responses[action_id] = future

            # Send
            self._writer.write(message.encode())
            await self._writer.drain()

        # Wait for response
        try:
            response = await asyncio.wait_for(future, timeout=self.config.timeout)
            return response
        except asyncio.TimeoutError:
            self._pending_responses.pop(action_id, None)
            raise TimeoutError(f"AMI action timed out: {action.get('Action')}")

    async def _read_loop(self):
        """Background task to read AMI responses and events."""
        buffer = ""
        while self._connected and self._reader:
            try:
                data = await self._reader.read(4096)
                if not data:
                    logger.warning("AMI connection closed by server")
                    self._connected = False
                    break

                buffer += data.decode()

                # Process complete messages (separated by \r\n\r\n)
                while "\r\n\r\n" in buffer:
                    message, buffer = buffer.split("\r\n\r\n", 1)
                    await self._process_message(message)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"AMI read error: {e}")
                self._connected = False
                break

    async def _process_message(self, message: str):
        """Process a single AMI message."""
        # Parse key-value pairs
        parsed = {}
        for line in message.split("\r\n"):
            if ": " in line:
                key, value = line.split(": ", 1)
                parsed[key] = value

        # Check if response to pending action
        action_id = parsed.get("ActionID")
        if action_id and action_id in self._pending_responses:
            future = self._pending_responses.pop(action_id)
            if not future.done():
                future.set_result(parsed)
            return

        # Handle events
        event = parsed.get("Event")
        if event:
            handler = self._event_handlers.get(event)
            if handler:
                try:
                    await handler(parsed)
                except Exception as e:
                    logger.error(f"Event handler error for {event}: {e}")

    def on_event(self, event_name: str, handler: Callable):
        """Register an event handler."""
        self._event_handlers[event_name] = handler

    async def originate_call(
        self,
        destination: str,
        caller_id: str,
        extension: str,
        context: str = "audiosocket-dial",
        variables: Optional[Dict[str, str]] = None,
        timeout: int = 30000,
    ) -> Dict:
        """
        Originate an outbound call with input validation.

        Args:
            destination: Phone number to call (e.g., "15551234567")
            caller_id: Caller ID to show
            extension: Extension to connect call to (e.g., "9092" for bot)
            context: Dialplan context
            variables: Channel variables to set
            timeout: Dial timeout in milliseconds

        Returns:
            AMI response with "Response" key ("Success" or "Error")
        """
        import os
        import subprocess

        # Validate destination phone number
        is_valid, clean_dest, error_msg = validate_phone_number(destination)
        if not is_valid:
            logger.error(f"Invalid destination phone: {error_msg}")
            return {"Response": "Error", "Message": f"Invalid destination: {error_msg}"}

        # Validate caller_id
        valid, reason = validate_caller_id(caller_id)
        if not valid:
            logger.error(f"Invalid caller_id: {reason}")
            return {"Response": "Error", "Message": f"Invalid caller_id: {reason}"}

        # Validate extension
        valid, reason = validate_extension(extension)
        if not valid:
            logger.error(f"Invalid extension: {reason}")
            return {"Response": "Error", "Message": f"Invalid extension: {reason}"}

        # Validate context
        valid, reason = validate_context(context)
        if not valid:
            logger.error(f"Invalid context: {reason}")
            return {"Response": "Error", "Message": f"Invalid context: {reason}"}

        trunk = os.getenv("ASTERISK_SIP_TRUNK", "voipstudio")

        # Validate trunk name using whitelist (from env var, but still validate)
        valid, reason = validate_trunk_name(trunk)
        if not valid:
            logger.error(f"Invalid trunk name: {reason}")
            return {
                "Response": "Error",
                "Message": f"Invalid trunk configuration: {reason}",
            }

        logger.info(
            f"Originating call to {clean_dest} via {trunk} extension {extension}"
        )

        # Build CLI command with validated/sanitized inputs
        # All inputs have been validated above - safe to use in command
        cmd = f"channel originate PJSIP/{clean_dest}@{trunk} extension {extension}@{context}"

        try:
            # SECURITY: sudo password is loaded from environment.
            # Preferred: configure passwordless sudo for the asterisk CLI via /etc/sudoers.d/
            # and set SUDO_PASSWORD to an empty string. See SECURITY_ROTATION.md.
            sudo_password = os.getenv("SUDO_PASSWORD")
            sudo_stdin = f"{sudo_password}\n" if sudo_password else None
            # Try with sudo -S (password via stdin) or direct asterisk call
            result = subprocess.run(
                ["sudo", "-S", "asterisk", "-rx", cmd],
                capture_output=True,
                text=True,
                input=sudo_stdin,
                timeout=10,
            )

            if result.returncode == 0:
                logger.info(f"Call originated successfully: {result.stdout}")
                return {
                    "Response": "Success",
                    "Message": "Originate successfully queued",
                }
            else:
                logger.error(f"Call origination failed: {result.stderr}")
                return {"Response": "Error", "Message": result.stderr}

        except subprocess.TimeoutExpired:
            logger.error("Asterisk CLI command timed out")
            return {"Response": "Error", "Message": "Command timed out"}
        except Exception as e:
            logger.error(f"Error originating call: {e}")
            return {"Response": "Error", "Message": str(e)}

    async def redirect_call(
        self,
        channel: str,
        extension: str,
        context: str = "audiosocket-dial",
        priority: int = 1,
    ) -> Dict:
        """
        Redirect an existing call to a different extension with validation.

        Args:
            channel: Channel name (e.g., "PJSIP/signalwire-00000001")
            extension: Target extension
            context: Target context
            priority: Target priority

        Returns:
            AMI response
        """
        # Validate channel name using whitelist
        valid, reason = validate_channel_name(channel)
        if not valid:
            logger.error(f"Invalid channel name: {reason}")
            return {"Response": "Error", "Message": f"Invalid channel name: {reason}"}

        # Validate extension
        valid, reason = validate_extension(extension)
        if not valid:
            logger.error(f"Invalid extension: {reason}")
            return {"Response": "Error", "Message": f"Invalid extension: {reason}"}

        # Validate context
        valid, reason = validate_context(context)
        if not valid:
            logger.error(f"Invalid context: {reason}")
            return {"Response": "Error", "Message": f"Invalid context: {reason}"}

        # Validate priority
        if not isinstance(priority, int) or priority < 1 or priority > 1000:
            return {"Response": "Error", "Message": "Invalid priority (must be 1-1000)"}

        action = {
            "Action": "Redirect",
            "Channel": channel,
            "Context": context,
            "Exten": extension,
            "Priority": str(priority),
        }

        logger.info(f"Redirecting channel {channel} to {context}/{extension}")
        return await self._send_action(action)

    async def hangup_channel(self, channel: str, cause: int = 16) -> Dict:
        """
        Hangup a call by channel name with validation.

        Args:
            channel: Channel name
            cause: Hangup cause code (16 = normal clearing)

        Returns:
            AMI response
        """
        # Validate channel name using whitelist
        valid, reason = validate_channel_name(channel)
        if not valid:
            logger.error(f"Invalid channel name: {reason}")
            return {"Response": "Error", "Message": f"Invalid channel name: {reason}"}

        # Validate cause code
        if not isinstance(cause, int) or cause < 0 or cause > 127:
            return {
                "Response": "Error",
                "Message": "Invalid cause code (must be 0-127)",
            }

        action = {
            "Action": "Hangup",
            "Channel": channel,
            "Cause": str(cause),
        }

        logger.info(f"Hanging up channel {channel}")
        return await self._send_action(action)

    async def get_channels(self) -> Dict:
        """Get list of active channels."""
        return await self._send_action({"Action": "CoreShowChannels"})

    async def ping(self) -> bool:
        """Check AMI connection with ping."""
        try:
            response = await self._send_action({"Action": "Ping"})
            return response.get("Response") == "Success"
        except Exception:
            return False

    # =========================================================================
    # TelephonyProvider Abstract Method Implementations
    # =========================================================================

    async def dial(
        self,
        destination: str,
        caller_id: Optional[str] = None,
        timeout_ms: int = 60000,
        variables: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> DialResult:
        """
        Originate an outbound call via Asterisk.

        Args:
            destination: Phone number to call
            caller_id: Caller ID to display
            timeout_ms: Dial timeout in milliseconds
            variables: Custom variables to pass
            **kwargs: Additional options (extension, context)

        Returns:
            DialResult with call information
        """
        extension = kwargs.get("extension", "9092")
        context = kwargs.get("context", "audiosocket-dial")

        response = await self.originate_call(
            destination=destination,
            caller_id=caller_id or "sonus",
            extension=extension,
            context=context,
            variables=variables,
            timeout=timeout_ms,
        )

        success = response.get("Response") == "Success"
        return DialResult(
            success=success,
            call_id=None,  # Asterisk doesn't return channel ID on originate
            status="queued" if success else "failed",
            message=response.get("Message"),
            raw_response=response,
        )

    async def hangup(self, call_id: str, **kwargs) -> HangupResult:
        """
        Hangup an active call.

        Args:
            call_id: Channel name for Asterisk
            **kwargs: Additional options (cause code)

        Returns:
            HangupResult indicating success/failure
        """
        cause = kwargs.get("cause", 16)
        response = await self.hangup_channel(call_id, cause=cause)

        success = response.get("Response") == "Success"
        return HangupResult(
            success=success,
            call_id=call_id,
            message=response.get("Message"),
        )

    async def is_connected(self) -> bool:
        """
        Check if connected to Asterisk AMI.

        Returns:
            True if connected
        """
        if not self._connected:
            return False
        # Verify with a ping
        return await self.ping()

    async def get_active_calls(self) -> List[CallInfo]:
        """
        Get list of all active calls/channels.

        Returns:
            List of CallInfo objects for active channels
        """
        calls: List[CallInfo] = []
        try:
            response = await self.get_channels()
            # Parse channel list from response
            # Note: CoreShowChannels returns multiple events, this is simplified
            if response.get("Response") == "Success":
                # Active channels would be tracked via events in a full implementation
                for channel_id, channel_data in self._active_channels.items():
                    calls.append(
                        CallInfo(
                            call_id=channel_id,
                            status=channel_data.get("state", "unknown"),
                            from_number=channel_data.get("caller_id"),
                            to_number=channel_data.get("destination"),
                            direction=channel_data.get("direction", "outbound"),
                            provider="asterisk",
                            raw_data=channel_data,
                        )
                    )
        except Exception as e:
            logger.error(f"Error getting active calls: {e}")
        return calls


# Global singleton
_ami_client: Optional[AsteriskAMI] = None


async def get_ami_client() -> AsteriskAMI:
    """Get or create the global AMI client."""
    global _ami_client
    if _ami_client is None:
        _ami_client = AsteriskAMI()
        connected = await _ami_client.connect()
        if not connected:
            logger.error("Failed to connect to Asterisk AMI")
    return _ami_client


async def close_ami_client():
    """Close the global AMI client."""
    global _ami_client
    if _ami_client:
        await _ami_client.disconnect()
        _ami_client = None
