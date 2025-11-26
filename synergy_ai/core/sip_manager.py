"""
NeuralSync - SIP Manager
Async AMI connection to Asterisk 20+ PJSIP
Handles: Originate, ChanSpy (via Originate to spy context), Takeover, Hangup
"""

import asyncio
import logging
from typing import Dict, Callable, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

log = logging.getLogger(__name__)


@dataclass
class Channel:
    """Represents an active Asterisk channel"""
    channel_id: str
    caller_id: str
    state: str
    created_at: datetime = field(default_factory=datetime.now)
    linked_channel: Optional[str] = None
    bot_id: Optional[str] = None


class AMIProtocol(asyncio.Protocol):
    """Low-level AMI protocol handler for maximum speed"""

    def __init__(self, manager: 'SIPManager'):
        self.manager = manager
        self.buffer = b""
        self.transport: Optional[asyncio.Transport] = None

    def connection_made(self, transport: asyncio.Transport):
        self.transport = transport
        log.info("AMI connection established")

    def data_received(self, data: bytes):
        self.buffer += data
        while b"\r\n\r\n" in self.buffer:
            message, self.buffer = self.buffer.split(b"\r\n\r\n", 1)
            self.manager._handle_message(message.decode('utf-8'))

    def connection_lost(self, exc):
        log.warning(f"AMI connection lost: {exc}")
        self.manager._on_disconnect()


class SIPManager:
    """
    Async AMI manager for Asterisk 20+ PJSIP
    Optimized for <200ms action dispatch
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 5038,
                 username: str = "admin", secret: str = ""):
        self.host = host
        self.port = port
        self.username = username
        self.secret = secret

        self.protocol: Optional[AMIProtocol] = None
        self.transport: Optional[asyncio.Transport] = None
        self.connected = False
        self.authenticated = False

        self.action_id = 0
        self.pending_actions: Dict[str, asyncio.Future] = {}
        self.event_handlers: Dict[str, list[Callable]] = {}

        self.channels: Dict[str, Channel] = {}
        self.reconnect_task: Optional[asyncio.Task] = None

    async def connect(self) -> bool:
        """Establish AMI connection with auto-retry"""
        try:
            loop = asyncio.get_event_loop()
            self.transport, self.protocol = await asyncio.wait_for(
                loop.create_connection(
                    lambda: AMIProtocol(self),
                    self.host, self.port
                ),
                timeout=5.0
            )
            self.connected = True
            await self._login()
            return True
        except Exception as e:
            log.error(f"AMI connect failed: {e}")
            self._schedule_reconnect()
            return False

    async def _login(self):
        """Authenticate with AMI"""
        response = await self.send_action({
            "Action": "Login",
            "Username": self.username,
            "Secret": self.secret
        })
        if response.get("Response") == "Success":
            self.authenticated = True
            log.info("AMI authenticated")
            await self._subscribe_events()
        else:
            raise Exception(f"AMI auth failed: {response}")

    async def _subscribe_events(self):
        """Subscribe to relevant AMI events"""
        await self.send_action({
            "Action": "Events",
            "EventMask": "call,agent"
        })

    def _schedule_reconnect(self, delay: float = 5.0):
        """Schedule reconnection attempt"""
        if self.reconnect_task is None or self.reconnect_task.done():
            self.reconnect_task = asyncio.create_task(self._reconnect(delay))

    async def _reconnect(self, delay: float):
        """Reconnect after delay"""
        await asyncio.sleep(delay)
        await self.connect()

    def _on_disconnect(self):
        """Handle disconnection"""
        self.connected = False
        self.authenticated = False
        for future in self.pending_actions.values():
            if not future.done():
                future.set_exception(ConnectionError("AMI disconnected"))
        self.pending_actions.clear()
        self._schedule_reconnect()

    def _handle_message(self, message: str):
        """Parse and route AMI message"""
        lines = message.strip().split("\r\n")
        data: Dict[str, str] = {}
        for line in lines:
            if ": " in line:
                key, value = line.split(": ", 1)
                data[key] = value

        if "ActionID" in data and data["ActionID"] in self.pending_actions:
            future = self.pending_actions.pop(data["ActionID"])
            if not future.done():
                future.set_result(data)
        elif "Event" in data:
            self._dispatch_event(data)

    def _dispatch_event(self, event: Dict[str, str]):
        """Dispatch event to registered handlers"""
        event_name = event.get("Event", "")

        if event_name == "Newchannel":
            self._track_channel(event)
        elif event_name == "Hangup":
            self._untrack_channel(event)
        elif event_name == "Bridge":
            self._link_channels(event)

        if event_name in self.event_handlers:
            for handler in self.event_handlers[event_name]:
                try:
                    handler(event)
                except Exception as e:
                    log.error(f"Event handler error: {e}")

    def _track_channel(self, event: Dict[str, str]):
        """Track new channel"""
        channel_id = event.get("Channel", "")
        if channel_id:
            self.channels[channel_id] = Channel(
                channel_id=channel_id,
                caller_id=event.get("CallerIDNum", ""),
                state=event.get("ChannelStateDesc", "")
            )

    def _untrack_channel(self, event: Dict[str, str]):
        """Remove channel from tracking"""
        channel_id = event.get("Channel", "")
        self.channels.pop(channel_id, None)

    def _link_channels(self, event: Dict[str, str]):
        """Link bridged channels"""
        ch1 = event.get("Channel1", "")
        ch2 = event.get("Channel2", "")
        if ch1 in self.channels:
            self.channels[ch1].linked_channel = ch2
        if ch2 in self.channels:
            self.channels[ch2].linked_channel = ch1

    async def send_action(self, action: Dict[str, Any], timeout: float = 0.2) -> Dict[str, str]:
        """
        Send AMI action with <200ms target response
        """
        if not self.connected or not self.transport:
            raise ConnectionError("AMI not connected")

        self.action_id += 1
        action_id = f"synergy-{self.action_id}"
        action["ActionID"] = action_id

        lines = [f"{k}: {v}" for k, v in action.items()]
        message = "\r\n".join(lines) + "\r\n\r\n"

        future: asyncio.Future = asyncio.get_event_loop().create_future()
        self.pending_actions[action_id] = future

        self.transport.write(message.encode('utf-8'))

        try:
            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError:
            self.pending_actions.pop(action_id, None)
            return {"Response": "Timeout"}

    async def originate(self, endpoint: str, exten: str, context: str = "synergy-bot",
                       caller_id: str = "", variables: Dict[str, str] = None,
                       timeout_ms: int = 30000) -> Dict[str, str]:
        """
        Originate outbound call
        Target: <200ms action dispatch, 30s ring timeout
        """
        action = {
            "Action": "Originate",
            "Channel": f"PJSIP/{endpoint}",
            "Exten": exten,
            "Context": context,
            "Priority": "1",
            "Timeout": str(timeout_ms),
            "Async": "true"
        }
        if caller_id:
            action["CallerID"] = caller_id
        if variables:
            var_str = ",".join(f"{k}={v}" for k, v in variables.items())
            action["Variable"] = var_str

        return await self.send_action(action, timeout=0.3)

    async def originate_to_app(self, endpoint: str, application: str,
                               data: str = "", caller_id: str = "") -> Dict[str, str]:
        """
        Originate call directly to dialplan application
        Used for ChanSpy, Playback, etc.
        """
        action = {
            "Action": "Originate",
            "Channel": f"PJSIP/{endpoint}",
            "Application": application,
            "Data": data,
            "Async": "true"
        }
        if caller_id:
            action["CallerID"] = caller_id
        return await self.send_action(action, timeout=0.3)

    async def spy_listen(self, spy_endpoint: str, target_channel: str) -> Dict[str, str]:
        """
        ChanSpy in listen-only mode (qB flags)
        q = quiet, B = barge in both directions (but read-only with q)
        """
        return await self.originate_to_app(
            endpoint=spy_endpoint,
            application="ChanSpy",
            data=f"{target_channel},qB"
        )

    async def spy_whisper(self, spy_endpoint: str, target_channel: str) -> Dict[str, str]:
        """
        ChanSpy in whisper mode (qwB flags)
        w = whisper to spied channel only
        """
        return await self.originate_to_app(
            endpoint=spy_endpoint,
            application="ChanSpy",
            data=f"{target_channel},qwB"
        )

    async def takeover(self, bot_channel: str, human_channel: str,
                       takeover_endpoint: str) -> bool:
        """
        Take over call from bot:
        1. Hangup bot leg
        2. Redirect human to bridge with takeover endpoint

        Returns True if successful
        """
        try:
            await self.hangup(bot_channel)
            await self.redirect(
                channel=human_channel,
                context="synergy-takeover",
                exten=takeover_endpoint,
                priority="1"
            )
            return True
        except Exception as e:
            log.error(f"Takeover failed: {e}")
            return False

    async def redirect(self, channel: str, context: str, exten: str,
                       priority: str = "1") -> Dict[str, str]:
        """Redirect channel to new context/extension"""
        return await self.send_action({
            "Action": "Redirect",
            "Channel": channel,
            "Context": context,
            "Exten": exten,
            "Priority": priority
        })

    async def hangup(self, channel: str) -> Dict[str, str]:
        """Hangup channel"""
        return await self.send_action({
            "Action": "Hangup",
            "Channel": channel
        })

    async def get_channel_status(self, channel: str = "") -> Dict[str, str]:
        """Get status of channel(s)"""
        action = {"Action": "Status"}
        if channel:
            action["Channel"] = channel
        return await self.send_action(action, timeout=1.0)

    def on_event(self, event_name: str, handler: Callable):
        """Register event handler"""
        if event_name not in self.event_handlers:
            self.event_handlers[event_name] = []
        self.event_handlers[event_name].append(handler)

    def get_active_channels(self) -> Dict[str, Channel]:
        """Get all active channels"""
        return self.channels.copy()

    def get_channel_by_bot(self, bot_id: str) -> Optional[Channel]:
        """Find channel by bot ID"""
        for channel in self.channels.values():
            if channel.bot_id == bot_id:
                return channel
        return None

    async def close(self):
        """Close AMI connection"""
        if self.reconnect_task:
            self.reconnect_task.cancel()
        if self.transport:
            self.transport.close()
        self.connected = False
        self.authenticated = False


# Singleton instance
_sip_manager: Optional[SIPManager] = None


def get_sip_manager() -> SIPManager:
    """Get or create SIP manager singleton"""
    global _sip_manager
    if _sip_manager is None:
        _sip_manager = SIPManager()
    return _sip_manager


async def init_sip_manager(host: str, port: int, username: str, secret: str) -> SIPManager:
    """Initialize SIP manager with credentials"""
    global _sip_manager
    _sip_manager = SIPManager(host, port, username, secret)
    await _sip_manager.connect()
    return _sip_manager
