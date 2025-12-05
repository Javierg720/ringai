"""
Streamlit WebSocket Client for Real-time Dashboard Events.

Provides a production-grade WebSocket client that integrates with Streamlit's
session state and rerun mechanism for reactive UI updates.

Features:
- Automatic reconnection with exponential backoff
- Thread-safe event buffering
- Streamlit session state integration
- Connection health monitoring
- Graceful degradation on connection failure

Usage in Streamlit pages:
    from utils.websocket_client import get_event_client, EventClient

    # Get or create the event client
    client = get_event_client()

    # Check for new events (non-blocking)
    events = client.get_pending_events()
    for event in events:
        if event["type"] == "call.ringing":
            st.toast(f"New call: {event['data']['to_number']}")

    # Or use the reactive component
    from utils.websocket_client import use_realtime_events

    events = use_realtime_events(
        event_types=["call.ringing", "call.ended"],
        campaign_ids=[1, 2]
    )
"""

import asyncio
import json
import logging
import queue
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set
import streamlit as st

logger = logging.getLogger(__name__)


class ConnectionState(Enum):
    """WebSocket connection states."""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    FAILED = "failed"


@dataclass
class EventMessage:
    """Parsed event message from WebSocket."""

    type: str
    timestamp: str
    data: Dict[str, Any]
    received_at: float = field(default_factory=time.time)

    @classmethod
    def from_json(cls, json_str: str) -> Optional["EventMessage"]:
        """Parse JSON string into EventMessage."""
        try:
            obj = json.loads(json_str)
            return cls(
                type=obj.get("type", "unknown"),
                timestamp=obj.get("timestamp", ""),
                data=obj.get("data", {}),
            )
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            logger.warning(f"Failed to parse event message: {e}")
            return None


class EventClient:
    """
    Thread-safe WebSocket client for receiving real-time events.

    Runs in a background thread to avoid blocking Streamlit's main thread.
    Events are buffered in a thread-safe queue for consumption by the UI.

    Implements exponential backoff for reconnection attempts.
    """

    # Reconnection settings
    INITIAL_RECONNECT_DELAY = 1.0  # seconds
    MAX_RECONNECT_DELAY = 30.0  # seconds
    RECONNECT_MULTIPLIER = 2.0
    MAX_RECONNECT_ATTEMPTS = 10

    # Event buffer settings
    MAX_BUFFER_SIZE = 1000

    def __init__(
        self,
        ws_url: str = "ws://localhost:8080/events",
        event_types: Optional[List[str]] = None,
        campaign_ids: Optional[List[int]] = None,
        call_sids: Optional[List[str]] = None,
        on_event: Optional[Callable[[EventMessage], None]] = None,
        on_state_change: Optional[Callable[[ConnectionState], None]] = None,
    ):
        """
        Initialize event client.

        Args:
            ws_url: WebSocket server URL
            event_types: List of event types to subscribe to
            campaign_ids: List of campaign IDs to filter
            call_sids: List of call SIDs to filter
            on_event: Callback for each received event
            on_state_change: Callback for connection state changes
        """
        self.ws_url = self._build_url(ws_url, event_types, campaign_ids, call_sids)
        self.on_event = on_event
        self.on_state_change = on_state_change

        # Thread-safe event buffer
        self._event_queue: queue.Queue[EventMessage] = queue.Queue(
            maxsize=self.MAX_BUFFER_SIZE
        )

        # Connection state
        self._state = ConnectionState.DISCONNECTED
        self._state_lock = threading.Lock()
        self._subscriber_id: Optional[str] = None
        self._connected_at: Optional[float] = None
        self._last_event_at: Optional[float] = None
        self._events_received = 0
        self._reconnect_attempts = 0

        # Background thread
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._ws = None

    def _build_url(
        self,
        base_url: str,
        event_types: Optional[List[str]],
        campaign_ids: Optional[List[int]],
        call_sids: Optional[List[str]],
    ) -> str:
        """Build WebSocket URL with query parameters."""
        params = []
        if event_types:
            params.append(f"events={','.join(event_types)}")
        if campaign_ids:
            params.append(f"campaigns={','.join(str(c) for c in campaign_ids)}")
        if call_sids:
            params.append(f"calls={','.join(call_sids)}")

        if params:
            return f"{base_url}?{'&'.join(params)}"
        return base_url

    @property
    def state(self) -> ConnectionState:
        """Get current connection state."""
        with self._state_lock:
            return self._state

    @state.setter
    def state(self, value: ConnectionState):
        """Set connection state and notify callback."""
        with self._state_lock:
            if self._state != value:
                self._state = value
                if self.on_state_change:
                    try:
                        self.on_state_change(value)
                    except Exception as e:
                        logger.error(f"Error in state change callback: {e}")

    @property
    def is_connected(self) -> bool:
        """Check if currently connected."""
        return self.state == ConnectionState.CONNECTED

    @property
    def stats(self) -> Dict[str, Any]:
        """Get client statistics."""
        return {
            "state": self.state.value,
            "subscriber_id": self._subscriber_id,
            "connected_at": self._connected_at,
            "last_event_at": self._last_event_at,
            "events_received": self._events_received,
            "reconnect_attempts": self._reconnect_attempts,
            "buffer_size": self._event_queue.qsize(),
        }

    def start(self) -> "EventClient":
        """
        Start the background WebSocket connection.

        Returns self for chaining.
        """
        if self._thread and self._thread.is_alive():
            logger.warning("EventClient already running")
            return self

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop,
            name="EventClient-Worker",
            daemon=True,
        )
        self._thread.start()
        logger.info(f"EventClient started, connecting to {self.ws_url}")
        return self

    def stop(self):
        """Stop the background WebSocket connection."""
        self._stop_event.set()

        # Close WebSocket if open
        if self._ws:
            try:
                self._ws.close()
            except Exception:
                pass

        # Wait for thread to finish
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5.0)

        self.state = ConnectionState.DISCONNECTED
        logger.info("EventClient stopped")

    def get_pending_events(self, max_events: int = 100) -> List[EventMessage]:
        """
        Get all pending events from the buffer (non-blocking).

        Args:
            max_events: Maximum number of events to return

        Returns:
            List of EventMessage objects
        """
        events = []
        try:
            while len(events) < max_events:
                event = self._event_queue.get_nowait()
                events.append(event)
        except queue.Empty:
            pass
        return events

    def get_pending_events_raw(self, max_events: int = 100) -> List[Dict[str, Any]]:
        """
        Get pending events as raw dictionaries.

        Convenience method for Streamlit usage.
        """
        events = self.get_pending_events(max_events)
        return [
            {
                "type": e.type,
                "timestamp": e.timestamp,
                "data": e.data,
                "received_at": e.received_at,
            }
            for e in events
        ]

    def _run_loop(self):
        """Main event loop running in background thread."""
        try:
            import websocket
        except ImportError:
            logger.error(
                "websocket-client package not installed. "
                "Install with: pip install websocket-client"
            )
            self.state = ConnectionState.FAILED
            return

        reconnect_delay = self.INITIAL_RECONNECT_DELAY

        while not self._stop_event.is_set():
            try:
                self.state = (
                    ConnectionState.CONNECTING
                    if self._reconnect_attempts == 0
                    else ConnectionState.RECONNECTING
                )

                # Create WebSocket connection
                self._ws = websocket.create_connection(
                    self.ws_url,
                    timeout=10,
                    skip_utf8_validation=True,
                )

                # Connection successful
                self.state = ConnectionState.CONNECTED
                self._connected_at = time.time()
                self._reconnect_attempts = 0
                reconnect_delay = self.INITIAL_RECONNECT_DELAY

                logger.info(f"WebSocket connected to {self.ws_url}")

                # Start ping thread
                ping_thread = threading.Thread(
                    target=self._ping_loop,
                    daemon=True,
                )
                ping_thread.start()

                # Receive messages
                while not self._stop_event.is_set():
                    try:
                        self._ws.settimeout(1.0)  # 1 second timeout for receive
                        message = self._ws.recv()

                        if message:
                            self._handle_message(message)

                    except websocket.WebSocketTimeoutException:
                        continue
                    except websocket.WebSocketConnectionClosedException:
                        logger.info("WebSocket connection closed")
                        break
                    except Exception as e:
                        logger.error(f"Error receiving message: {e}")
                        break

            except Exception as e:
                logger.error(f"WebSocket connection error: {e}")

            finally:
                if self._ws:
                    try:
                        self._ws.close()
                    except Exception:
                        pass
                    self._ws = None

            # Handle reconnection
            if not self._stop_event.is_set():
                self._reconnect_attempts += 1

                if self._reconnect_attempts >= self.MAX_RECONNECT_ATTEMPTS:
                    self.state = ConnectionState.FAILED
                    logger.error(
                        f"Max reconnection attempts ({self.MAX_RECONNECT_ATTEMPTS}) reached"
                    )
                    break

                logger.info(
                    f"Reconnecting in {reconnect_delay:.1f}s (attempt {self._reconnect_attempts})"
                )
                self._stop_event.wait(timeout=reconnect_delay)

                # Exponential backoff
                reconnect_delay = min(
                    reconnect_delay * self.RECONNECT_MULTIPLIER,
                    self.MAX_RECONNECT_DELAY,
                )

        self.state = ConnectionState.DISCONNECTED

    def _ping_loop(self):
        """Send periodic pings to keep connection alive."""
        while not self._stop_event.is_set() and self._ws:
            try:
                self._stop_event.wait(timeout=25)  # Ping every 25 seconds
                if self._ws and not self._stop_event.is_set():
                    self._ws.send(json.dumps({"type": "ping"}))
            except Exception:
                break

    def _handle_message(self, message: str):
        """Handle received WebSocket message."""
        event = EventMessage.from_json(message)
        if not event:
            return

        self._last_event_at = time.time()
        self._events_received += 1

        # Handle special message types
        if event.type == "connection.ack":
            self._subscriber_id = event.data.get("subscriber_id")
            logger.info(f"Subscribed as {self._subscriber_id}")
            return

        if event.type in ("heartbeat", "pong"):
            logger.debug(f"Received {event.type}")
            return

        # Add to buffer for UI consumption
        try:
            self._event_queue.put_nowait(event)
        except queue.Full:
            # Drop oldest event to make room
            try:
                self._event_queue.get_nowait()
                self._event_queue.put_nowait(event)
            except queue.Empty:
                pass

        # Call event callback
        if self.on_event:
            try:
                self.on_event(event)
            except Exception as e:
                logger.error(f"Error in event callback: {e}")


# Streamlit session state integration


def get_event_client(
    event_types: Optional[List[str]] = None,
    campaign_ids: Optional[List[int]] = None,
    ws_url: str = "ws://localhost:8080/events",
    key: str = "_event_client",
) -> EventClient:
    """
    Get or create an EventClient in Streamlit session state.

    This ensures a single WebSocket connection is shared across reruns.
    The client runs in a background thread and doesn't block the UI.

    Args:
        event_types: Event types to subscribe to
        campaign_ids: Campaign IDs to filter
        ws_url: WebSocket server URL
        key: Session state key for the client

    Returns:
        EventClient instance
    """
    # Check if client exists in session state
    if key not in st.session_state:
        client = EventClient(
            ws_url=ws_url,
            event_types=event_types,
            campaign_ids=campaign_ids,
        )
        client.start()
        st.session_state[key] = client
        logger.info("Created new EventClient in session state")

    return st.session_state[key]


def use_realtime_events(
    event_types: Optional[List[str]] = None,
    campaign_ids: Optional[List[int]] = None,
    ws_url: str = "ws://localhost:8080/events",
    trigger_rerun: bool = False,
) -> List[Dict[str, Any]]:
    """
    Hook-like function for consuming real-time events in Streamlit.

    Call this at the start of your page to get any pending events.
    Events are returned as dictionaries ready for display.

    Args:
        event_types: Event types to subscribe to
        campaign_ids: Campaign IDs to filter
        ws_url: WebSocket server URL
        trigger_rerun: If True, triggers st.rerun() when new events arrive

    Returns:
        List of event dictionaries

    Example:
        events = use_realtime_events(event_types=["call.ringing", "call.ended"])
        for event in events:
            if event["type"] == "call.ringing":
                st.success(f"Incoming call to {event['data']['to_number']}")
    """
    client = get_event_client(
        event_types=event_types,
        campaign_ids=campaign_ids,
        ws_url=ws_url,
    )

    events = client.get_pending_events_raw()

    # Store events in session state for access across components
    if "_recent_events" not in st.session_state:
        st.session_state._recent_events = []

    if events:
        st.session_state._recent_events = events + st.session_state._recent_events
        # Keep only last 100 events
        st.session_state._recent_events = st.session_state._recent_events[:100]

        if trigger_rerun:
            st.rerun()

    return events


def get_connection_status() -> Dict[str, Any]:
    """
    Get the current WebSocket connection status.

    Returns dict with:
        - connected: bool
        - state: str (disconnected, connecting, connected, reconnecting, failed)
        - subscriber_id: str or None
        - events_received: int
        - last_event_at: float or None
    """
    if "_event_client" not in st.session_state:
        return {
            "connected": False,
            "state": "disconnected",
            "subscriber_id": None,
            "events_received": 0,
            "last_event_at": None,
        }

    client: EventClient = st.session_state._event_client
    stats = client.stats

    return {
        "connected": client.is_connected,
        "state": stats["state"],
        "subscriber_id": stats["subscriber_id"],
        "events_received": stats["events_received"],
        "last_event_at": stats["last_event_at"],
    }


def render_connection_indicator():
    """
    Render a small connection status indicator.

    Shows a colored dot and status text:
        - Green dot: Connected
        - Yellow dot: Connecting/Reconnecting
        - Red dot: Disconnected/Failed
    """
    status = get_connection_status()

    if status["connected"]:
        color = "#22c55e"  # Green
        text = "Live"
    elif status["state"] in ("connecting", "reconnecting"):
        color = "#eab308"  # Yellow
        text = "Connecting..."
    else:
        color = "#ef4444"  # Red
        text = "Offline"

    st.markdown(
        f"""
        <div style="display: flex; align-items: center; gap: 6px; padding: 4px 8px; 
                    background: rgba(255,255,255,0.05); border-radius: 12px; width: fit-content;">
            <span style="width: 8px; height: 8px; border-radius: 50%; background: {color};"></span>
            <span style="font-size: 0.75rem; color: rgba(255,255,255,0.8);">{text}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Streamlit component for live call updates
def live_events_container(
    event_types: Optional[List[str]] = None,
    max_display: int = 10,
):
    """
    Create a container that displays live events as they arrive.

    Updates automatically when new events come in.

    Args:
        event_types: Event types to display
        max_display: Maximum number of events to show

    Returns:
        Streamlit container with event display
    """
    events = use_realtime_events(event_types=event_types)
    recent = st.session_state.get("_recent_events", [])[:max_display]

    container = st.container()

    with container:
        if not recent:
            st.caption("Waiting for events...")
        else:
            for event in recent:
                event_type = event.get("type", "unknown")
                data = event.get("data", {})
                timestamp = event.get("timestamp", "")

                # Format based on event type
                if event_type == "call.ringing":
                    st.info(f"📞 Ringing: {data.get('to_number', 'Unknown')}")
                elif event_type == "call.answered":
                    st.success(f"✅ Answered: {data.get('to_number', 'Unknown')}")
                elif event_type == "call.ended":
                    st.warning(
                        f"📴 Ended: {data.get('to_number', 'Unknown')} ({data.get('disposition', 'unknown')})"
                    )
                elif event_type == "call.transcript":
                    speaker = data.get("speaker", "unknown")
                    text = data.get("text", "")
                    icon = "🎙️" if speaker == "user" else "🤖"
                    st.markdown(f"{icon} **{speaker}**: {text}")
                else:
                    st.caption(f"{event_type}: {json.dumps(data)[:100]}")

    return container
