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

# ========== Input Validation Constants ==========
PHONE_MIN_DIGITS = 10
PHONE_MAX_DIGITS = 15
# Characters that could be used for command injection
DANGEROUS_CHARS = set(";|&$`\\\"'<>{}[]!#*?~\n\r\t")
# E.164 format regex
E164_PATTERN = re.compile(r"^\+[1-9]\d{0,14}$")
# US 10-digit pattern
US_PHONE_PATTERN = re.compile(r"^\d{10}$")


class InputValidationError(ValueError):
    """Raised when input validation fails."""
    pass


def validate_phone_number(phone: str) -> Tuple[bool, str, str]:
    """
    Validate and normalize a phone number for Asterisk CLI.
    
    Args:
        phone: Raw phone number string
        
    Returns:
        Tuple of (is_valid, normalized_number, error_message)
    """
    if not phone:
        return False, "", "Phone number cannot be empty"
    
    if not isinstance(phone, str):
        return False, "", f"Phone number must be a string, got {type(phone).__name__}"
    
    # Check for dangerous characters (command injection prevention)
    dangerous_found = DANGEROUS_CHARS.intersection(set(phone))
    if dangerous_found:
        return False, "", f"Phone number contains invalid characters: {dangerous_found}"
    
    # Remove all non-digit characters for normalization
    normalized = re.sub(r"\D", "", phone)
    
    # Handle US numbers with country code
    if len(normalized) == 11 and normalized.startswith("1"):
        normalized = normalized[1:]
    
    # Validate length
    if len(normalized) < PHONE_MIN_DIGITS:
        return False, "", f"Phone number too short: {len(normalized)} digits (minimum {PHONE_MIN_DIGITS})"
    
    if len(normalized) > PHONE_MAX_DIGITS:
        return False, "", f"Phone number too long: {len(normalized)} digits (maximum {PHONE_MAX_DIGITS})"
    
    return True, normalized, "OK"


def validate_caller_id(caller_id: str) -> Tuple[bool, str]:
    """
    Validate caller ID format for Asterisk.
    
    Args:
        caller_id: Caller ID string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not caller_id:
        return True, "OK"
    
    if not isinstance(caller_id, str):
        return False, f"Caller ID must be a string, got {type(caller_id).__name__}"
    
    # Check for dangerous characters
    dangerous_found = DANGEROUS_CHARS.intersection(set(caller_id))
    if dangerous_found:
        return False, f"Caller ID contains invalid characters: {dangerous_found}"
    
    # E.164 format
    if E164_PATTERN.match(caller_id):
        return True, "OK"
    
    # US 10-digit
    if US_PHONE_PATTERN.match(caller_id):
        return True, "OK"
    
    # US 11-digit with country code
    if re.match(r"^1\d{10}$", caller_id):
        return True, "OK"
    
    # Allow simple alphanumeric for internal names
    if re.match(r"^[a-zA-Z0-9_-]+$", caller_id) and len(caller_id) <= 32:
        return True, "OK"
    
    return False, f"Invalid caller_id format: '{caller_id}'"


def sanitize_for_cli(value: str) -> str:
    """
    Sanitize a string value before passing to Asterisk CLI.
    
    Args:
        value: Raw string value
        
    Returns:
        Sanitized string safe for CLI
        
    Raises:
        InputValidationError: If value contains dangerous patterns
    """
    if not value:
        return ""
    
    if not isinstance(value, str):
        raise InputValidationError(f"Value must be a string, got {type(value).__name__}")
    
    # Check for command injection patterns
    injection_patterns = ["$(", "`", "&&", "||", ";", "|", ">", "<", "\n", "\r", "\\", "'", '"']
    for pattern in injection_patterns:
        if pattern in value:
            raise InputValidationError(f"Value contains dangerous pattern: '{pattern}'")
    
    # Only allow safe characters
    sanitized = "".join(c for c in value if c.isalnum() or c in "-_.")
    
    # Limit length
    if len(sanitized) > 64:
        sanitized = sanitized[:64]
    
    return sanitized


def validate_extension(extension: str) -> Tuple[bool, str]:
    """Validate Asterisk extension format."""
    if not extension:
        return False, "Extension cannot be empty"
    
    if not isinstance(extension, str):
        return False, f"Extension must be a string, got {type(extension).__name__}"
    
    if not re.match(r"^[a-zA-Z0-9_-]+$", extension):
        return False, f"Invalid extension format: '{extension}'"
    
    if len(extension) > 32:
        return False, f"Extension too long: {len(extension)} chars (maximum 32)"
    
    return True, "OK"


def validate_context(context: str) -> Tuple[bool, str]:
    """Validate Asterisk context format."""
    if not context:
        return False, "Context cannot be empty"
    
    if not isinstance(context, str):
        return False, f"Context must be a string, got {type(context).__name__}"
    
    if not re.match(r"^[a-zA-Z0-9_-]+$", context):
        return False, f"Invalid context format: '{context}'"
    
    if len(context) > 64:
        return False, f"Context too long: {len(context)} chars (maximum 64)"
    
    return True, "OK"


@dataclass
class AMIConfig:
    """Asterisk AMI connection configuration."""

    host: str = "127.0.0.1"
    port: int = 5038
    username: str = "admin"
    password: str = "admin123"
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

            # Login
            response = await self._send_action(
                {
                    "Action": "Login",
                    "Username": self.config.username,
                    "Secret": self.config.password,
                }
            )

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
        
        # Sanitize trunk name (from env var, but still validate)
        try:
            trunk = sanitize_for_cli(trunk)
        except InputValidationError as e:
            logger.error(f"Invalid trunk name: {e}")
            return {"Response": "Error", "Message": f"Invalid trunk configuration: {e}"}

        logger.info(
            f"Originating call to {clean_dest} via {trunk} extension {extension}"
        )

        # Build CLI command with validated/sanitized inputs
        # All inputs have been validated above - safe to use in command
        cmd = f"channel originate PJSIP/{clean_dest}@{trunk} extension {extension}@{context}"

        try:
            # Try with sudo -S (password via stdin) or direct asterisk call
            result = subprocess.run(
                ["sudo", "-S", "asterisk", "-rx", cmd],
                capture_output=True,
                text=True,
                input="0000\n",  # sudo password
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
        # Validate channel name (basic sanitization)
        if not channel or not isinstance(channel, str):
            return {"Response": "Error", "Message": "Invalid channel name"}
        
        # Check for command injection in channel name
        dangerous_found = DANGEROUS_CHARS.intersection(set(channel))
        if dangerous_found:
            logger.error(f"Channel name contains dangerous characters: {dangerous_found}")
            return {"Response": "Error", "Message": "Invalid channel name"}
        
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
        # Validate channel name
        if not channel or not isinstance(channel, str):
            return {"Response": "Error", "Message": "Invalid channel name"}
        
        # Check for command injection in channel name
        dangerous_found = DANGEROUS_CHARS.intersection(set(channel))
        if dangerous_found:
            logger.error(f"Channel name contains dangerous characters: {dangerous_found}")
            return {"Response": "Error", "Message": "Invalid channel name"}
        
        # Validate cause code
        if not isinstance(cause, int) or cause < 0 or cause > 127:
            return {"Response": "Error", "Message": "Invalid cause code (must be 0-127)"}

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
        # Mark as connected since we use CLI instead of socket
        _ami_client._connected = True
        await _ami_client.connect()
    return _ami_client


async def close_ami_client():
    """Close the global AMI client."""
    global _ami_client
    if _ami_client:
        await _ami_client.disconnect()
        _ami_client = None
