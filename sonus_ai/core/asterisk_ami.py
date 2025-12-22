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
from dataclasses import dataclass
from typing import Callable, Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class AMIConfig:
    """Asterisk AMI connection configuration."""

    host: str = "127.0.0.1"
    port: int = 5038
    username: str = "admin"
    password: str = "admin123"
    timeout: float = 10.0


class AsteriskAMI:
    """
    Async Asterisk Manager Interface client.

    Provides call control for AVR bot integration:
    - Originate calls via SIP trunk
    - Route calls to AudioSocket bot extensions
    - Monitor and manage call state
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

    @property
    def is_connected(self) -> bool:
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
        Originate an outbound call.

        Args:
            destination: Phone number to call (e.g., "15551234567")
            caller_id: Caller ID to show
            extension: Extension to connect call to (e.g., "9092" for bot)
            context: Dialplan context
            variables: Channel variables to set
            timeout: Dial timeout in milliseconds

        Returns:
            AMI response
        """
        import os
        import subprocess

        trunk = os.getenv("ASTERISK_SIP_TRUNK", "voipstudio")

        # Clean the destination number
        clean_dest = destination.replace("+", "").replace("-", "").replace(" ", "")

        logger.info(
            f"Originating call to {clean_dest} via {trunk} extension {extension}"
        )

        # Use CLI command which is more reliable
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
        Redirect an existing call to a different extension.

        Args:
            channel: Channel name (e.g., "PJSIP/signalwire-00000001")
            extension: Target extension
            context: Target context
            priority: Target priority

        Returns:
            AMI response
        """
        action = {
            "Action": "Redirect",
            "Channel": channel,
            "Context": context,
            "Exten": extension,
            "Priority": str(priority),
        }

        logger.info(f"Redirecting channel {channel} to {context}/{extension}")
        return await self._send_action(action)

    async def hangup(self, channel: str, cause: int = 16) -> Dict:
        """
        Hangup a call.

        Args:
            channel: Channel name
            cause: Hangup cause code (16 = normal clearing)

        Returns:
            AMI response
        """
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
