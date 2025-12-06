"""
Sonus AI - Live Calls Monitoring
Real-time call monitoring via WebSocket events and SignalWire Cloud.

This page uses WebSocket events for instant updates instead of polling,
providing a smooth, responsive experience without page refreshes.
"""

import streamlit as st
import time
import json
from datetime import datetime
from typing import Dict, List, Any, Optional

from utils.styling import apply_ios_styling, render_sidebar
from utils.storage import get_db

# Apply styling first
apply_ios_styling()
render_sidebar("Live Calls")

# Initialize session state
if "selected_call" not in st.session_state:
    st.session_state.selected_call = None
if "live_transcripts" not in st.session_state:
    st.session_state.live_transcripts = {}  # call_sid -> list of transcript entries
if "call_cache" not in st.session_state:
    st.session_state.call_cache = {}  # call_sid -> call data (updated by events)
if "last_event_time" not in st.session_state:
    st.session_state.last_event_time = None
if "use_websocket" not in st.session_state:
    st.session_state.use_websocket = True  # Enable WebSocket by default


def format_duration(seconds: int) -> str:
    """Format seconds as MM:SS or HH:MM:SS."""
    if seconds < 3600:
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"
    else:
        hours, remainder = divmod(seconds, 3600)
        mins, secs = divmod(remainder, 60)
        return f"{hours:02d}:{mins:02d}:{secs:02d}"


def get_status_color(status: str) -> str:
    """Get color for call status indicator."""
    colors = {
        "queued": "#b8b8b8",
        "ringing": "#FF9F0A",
        "in-progress": "#30D158",
        "completed": "#3b82f6",
        "busy": "#e85d04",
        "failed": "#ef4444",
        "no-answer": "#ef4444",
    }
    return colors.get(status, "#d0d0d0")


def get_live_calls_from_signalwire() -> List[Dict[str, Any]]:
    """Get live calls directly from SignalWire API (fallback method)."""
    calls = []
    try:
        from core.signalwire_manager import get_signalwire_manager

        manager = get_signalwire_manager()
        call_sids = manager.list_active_calls()

        for sid in call_sids:
            try:
                call = manager.client.calls(sid).fetch()
                duration = call.duration or 0
                if call.start_time:
                    duration = int(
                        (
                            datetime.now() - call.start_time.replace(tzinfo=None)
                        ).total_seconds()
                    )

                calls.append(
                    {
                        "call_sid": sid,
                        "from_number": call.from_,
                        "to_number": call.to,
                        "status": call.status,
                        "direction": call.direction,
                        "duration": duration,
                        "start_time": call.start_time,
                    }
                )
            except Exception:
                calls.append({"call_sid": sid, "status": "in-progress", "duration": 0})
    except Exception as e:
        st.error(f"Cannot connect to SignalWire: {e}")
    return calls


def process_websocket_events() -> List[Dict[str, Any]]:
    """
    Process any pending WebSocket events and update state.

    Returns list of new events for display/notification.
    """
    new_events = []

    try:
        from utils.websocket_client import get_event_client, get_connection_status

        # Check connection status
        status = get_connection_status()

        if not status.get("connected"):
            # Try to get/create client and start it
            client = get_event_client(
                event_types=[
                    "call.ringing",
                    "call.answered",
                    "call.transcript",
                    "call.ended",
                ],
            )

        # Get pending events
        client = get_event_client()
        events = client.get_pending_events_raw()

        for event in events:
            event_type = event.get("type", "")
            data = event.get("data", {})
            call_sid = data.get("call_sid")

            if not call_sid:
                continue

            st.session_state.last_event_time = time.time()
            new_events.append(event)

            # Update call cache based on event type
            if event_type == "call.ringing":
                st.session_state.call_cache[call_sid] = {
                    "call_sid": call_sid,
                    "from_number": data.get("from_number", ""),
                    "to_number": data.get("to_number", ""),
                    "status": "ringing",
                    "duration": 0,
                    "campaign_id": data.get("campaign_id"),
                    "lead_id": data.get("lead_id"),
                    "lead_name": data.get("lead_name"),
                    "start_time": datetime.now(),
                }

            elif event_type == "call.answered":
                if call_sid in st.session_state.call_cache:
                    st.session_state.call_cache[call_sid]["status"] = "in-progress"
                else:
                    st.session_state.call_cache[call_sid] = {
                        "call_sid": call_sid,
                        "from_number": data.get("from_number", ""),
                        "to_number": data.get("to_number", ""),
                        "status": "in-progress",
                        "duration": 0,
                        "start_time": datetime.now(),
                    }

            elif event_type == "call.transcript":
                # Add transcript entry
                if call_sid not in st.session_state.live_transcripts:
                    st.session_state.live_transcripts[call_sid] = []

                st.session_state.live_transcripts[call_sid].append(
                    {
                        "speaker": data.get("speaker", "unknown"),
                        "text": data.get("text", ""),
                        "timestamp": event.get("timestamp", ""),
                        "is_final": data.get("is_final", True),
                    }
                )

                # Keep only last 50 transcript entries per call
                if len(st.session_state.live_transcripts[call_sid]) > 50:
                    st.session_state.live_transcripts[call_sid] = (
                        st.session_state.live_transcripts[call_sid][-50:]
                    )

            elif event_type == "call.ended":
                # Remove from active calls
                if call_sid in st.session_state.call_cache:
                    del st.session_state.call_cache[call_sid]

                # Deselect if this was the selected call
                if st.session_state.selected_call == call_sid:
                    st.session_state.selected_call = None

    except ImportError:
        # WebSocket client not available, use fallback
        pass
    except Exception as e:
        # Log but don't crash
        pass

    return new_events


def get_merged_calls() -> List[Dict[str, Any]]:
    """
    Get merged call list from WebSocket cache and SignalWire API.

    WebSocket cache provides instant updates, SignalWire API provides
    authoritative state and catches any missed events.
    """
    # Start with cached calls from WebSocket events
    cached_calls = list(st.session_state.call_cache.values())

    # Get calls from SignalWire API for authoritative state
    api_calls = get_live_calls_from_signalwire()
    api_call_sids = {c["call_sid"] for c in api_calls}

    # Merge: API calls are authoritative, but cache may have newer status
    merged = {}

    # Add API calls first
    for call in api_calls:
        sid = call["call_sid"]
        merged[sid] = call

        # Update duration for cached calls
        if sid in st.session_state.call_cache:
            cached = st.session_state.call_cache[sid]
            # Preserve some cached fields like lead_name
            if cached.get("lead_name"):
                merged[sid]["lead_name"] = cached["lead_name"]

    # Add any cached calls not in API (very recent calls)
    for sid, call in st.session_state.call_cache.items():
        if sid not in merged:
            # Check if this is a recent call (< 10 seconds old)
            if call.get("start_time"):
                age = (datetime.now() - call["start_time"]).total_seconds()
                if age < 10:
                    merged[sid] = call

    # Clean up stale cache entries (calls that ended)
    stale_sids = set(st.session_state.call_cache.keys()) - api_call_sids
    for sid in stale_sids:
        if sid in st.session_state.call_cache:
            cached = st.session_state.call_cache[sid]
            if cached.get("start_time"):
                age = (datetime.now() - cached["start_time"]).total_seconds()
                if age > 30:  # Remove after 30 seconds if not in API
                    del st.session_state.call_cache[sid]

    return list(merged.values())


def render_connection_status():
    """Render WebSocket connection status indicator."""
    try:
        from utils.websocket_client import get_connection_status

        status = get_connection_status()

        if status.get("connected"):
            color = "#22c55e"
            text = "Live"
            events = status.get("events_received", 0)
            tooltip = f"Connected | {events} events received"
        elif status.get("state") in ("connecting", "reconnecting"):
            color = "#eab308"
            text = "Connecting..."
            tooltip = "Establishing connection to event server"
        else:
            color = "#ef4444"
            text = "Polling"
            tooltip = "WebSocket unavailable, using API polling"

        st.markdown(
            f"""
            <div style="display: inline-flex; align-items: center; gap: 6px; 
                        padding: 4px 10px; background: rgba(255,255,255,0.05); 
                        border-radius: 12px; margin-left: 8px;" title="{tooltip}">
                <span style="width: 8px; height: 8px; border-radius: 50%; 
                            background: {color}; animation: pulse 2s infinite;"></span>
                <span style="font-size: 0.75rem; color: rgba(255,255,255,0.8);">{text}</span>
            </div>
            <style>
                @keyframes pulse {{
                    0%, 100% {{ opacity: 1; }}
                    50% {{ opacity: 0.5; }}
                }}
            </style>
            """,
            unsafe_allow_html=True,
        )
    except ImportError:
        # No WebSocket client available
        st.markdown(
            """
            <div style="display: inline-flex; align-items: center; gap: 6px; 
                        padding: 4px 10px; background: rgba(255,255,255,0.05); 
                        border-radius: 12px; margin-left: 8px;">
                <span style="width: 8px; height: 8px; border-radius: 50%; background: #ef4444;"></span>
                <span style="font-size: 0.75rem; color: rgba(255,255,255,0.8);">Polling Mode</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_transcript(call_sid: str):
    """Render live transcript for a call."""
    transcripts = st.session_state.live_transcripts.get(call_sid, [])

    if not transcripts:
        st.caption("No transcript available yet...")
        return

    st.markdown("**Live Transcript**")

    transcript_html = '<div style="max-height: 300px; overflow-y: auto; padding: 8px; background: rgba(0,0,0,0.2); border-radius: 8px;">'

    for entry in transcripts[-20:]:  # Show last 20 entries
        speaker = entry.get("speaker", "unknown")
        text = entry.get("text", "")
        is_final = entry.get("is_final", True)

        if speaker == "user":
            icon = "🎙️"
            color = "#60a5fa"  # Blue
            name = "Customer"
        else:
            icon = "🤖"
            color = "#22c55e"  # Green
            name = "Agent"

        opacity = "1" if is_final else "0.6"

        transcript_html += f"""
        <div style="margin-bottom: 8px; opacity: {opacity};">
            <span style="color: {color}; font-weight: 500;">{icon} {name}:</span>
            <span style="color: rgba(255,255,255,0.9);"> {text}</span>
        </div>
        """

    transcript_html += "</div>"
    st.markdown(transcript_html, unsafe_allow_html=True)


# ==================== MAIN UI ====================

# Header with connection status
header_col1, header_col2 = st.columns([3, 1])
with header_col1:
    st.title("Live Calls")
with header_col2:
    render_connection_status()

# SignalWire status check
try:
    from core.signalwire_manager import get_signalwire_manager

    manager = get_signalwire_manager()
except Exception as e:
    st.error(f"SignalWire not configured: {e}")
    st.stop()

st.caption("Real-time call monitoring with live transcripts")

# Process any pending WebSocket events
new_events = process_websocket_events()

# Show toast notifications for new events
for event in new_events[:3]:  # Limit to 3 notifications
    event_type = event.get("type", "")
    data = event.get("data", {})

    if event_type == "call.ringing":
        st.toast(f"📞 Ringing: {data.get('to_number', 'Unknown')}", icon="📞")
    elif event_type == "call.answered":
        st.toast(f"✅ Answered: {data.get('to_number', 'Unknown')}", icon="✅")
    elif event_type == "call.ended":
        disp = data.get("disposition", "ended")
        st.toast(f"📴 Call ended ({disp})", icon="📴")

# Get merged call list
calls = get_merged_calls()

# Stats row
stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
with stat_col1:
    st.metric("Active Calls", len(calls))
with stat_col2:
    talking = len([c for c in calls if c.get("status") == "in-progress"])
    st.metric("In Progress", talking)
with stat_col3:
    ringing = len([c for c in calls if c.get("status") == "ringing"])
    st.metric("Ringing", ringing)
with stat_col4:
    # Show time since last event
    if st.session_state.last_event_time:
        elapsed = int(time.time() - st.session_state.last_event_time)
        if elapsed < 60:
            last_event_text = f"{elapsed}s ago"
        else:
            last_event_text = f"{elapsed // 60}m ago"
    else:
        last_event_text = "—"
    st.metric("Last Event", last_event_text)

st.markdown("---")

if not calls:
    st.markdown(
        """
        <div style="
            background: #1e1e1e;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.06);
            border-top: 3px solid #007AFF;
            padding: 3rem;
            text-align: center;
            color: rgba(255,255,255,0.7);
        ">
            <div style="font-size: 2.5rem; margin-bottom: 1rem;">📞</div>
            <div style="font-size: 1.25rem; margin-bottom: 0.5rem; color: #007AFF;">No Active Calls</div>
            <div style="font-size: 0.9rem;">Start a campaign to see live calls here</div>
        </div>
    """,
        unsafe_allow_html=True,
    )
else:
    # Display call cards
    col_list, col_detail = st.columns([1, 2])

    with col_list:
        st.markdown(
            '<p style="color: #007AFF; font-weight: 600; font-size: 1rem;">Active Calls</p>',
            unsafe_allow_html=True,
        )

        for call in calls:
            call_sid = call.get("call_sid", "")
            is_selected = st.session_state.selected_call == call_sid
            status = call.get("status", "unknown")
            status_color = get_status_color(status)

            to_num = call.get("to_number", "Unknown")
            lead_name = call.get("lead_name", "")
            display_name = lead_name if lead_name else to_num

            # Calculate duration
            duration = call.get("duration", 0)
            if not duration and call.get("start_time"):
                try:
                    start = call["start_time"]
                    if isinstance(start, datetime):
                        duration = int(
                            (
                                datetime.now() - start.replace(tzinfo=None)
                            ).total_seconds()
                        )
                except Exception:
                    pass

            # Has transcript indicator
            has_transcript = (
                call_sid in st.session_state.live_transcripts
                and len(st.session_state.live_transcripts[call_sid]) > 0
            )
            transcript_indicator = " 💬" if has_transcript else ""

            st.markdown(
                f"""
                <div style="display: flex; align-items: center; gap: 8px; padding: 4px 0;">
                    <span style="color: {status_color}; font-size: 12px;">●</span>
                    <span style="color: #fff; font-weight: 500;">{display_name}{transcript_indicator}</span>
                    <span style="color: rgba(255,255,255,0.6); font-size: 0.8rem;">| {format_duration(duration)}</span>
                </div>
            """,
                unsafe_allow_html=True,
            )

            btn_type = "primary" if is_selected else "secondary"
            if st.button(
                "Select",
                key=f"call_{call_sid}",
                use_container_width=True,
                type=btn_type,
            ):
                st.session_state.selected_call = call_sid
                st.rerun()

    with col_detail:
        selected_sid = st.session_state.selected_call

        if selected_sid:
            selected_call = next(
                (c for c in calls if c.get("call_sid") == selected_sid), None
            )

            if selected_call:
                st.markdown(
                    '<h3 style="color: #007AFF;">Call Details</h3>',
                    unsafe_allow_html=True,
                )

                detail_col1, detail_col2 = st.columns(2)

                with detail_col1:
                    st.markdown(f"**Call SID:** `{selected_sid[:20]}...`")
                    st.markdown(f"**To:** {selected_call.get('to_number', 'N/A')}")
                    st.markdown(f"**From:** {selected_call.get('from_number', 'N/A')}")
                    if selected_call.get("lead_name"):
                        st.markdown(f"**Lead:** {selected_call.get('lead_name')}")

                with detail_col2:
                    status = selected_call.get("status", "unknown")
                    status_color = get_status_color(status)
                    st.markdown(
                        f"**Status:** <span style='color: {status_color}'>{status}</span>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(
                        f"**Direction:** {selected_call.get('direction', 'N/A')}"
                    )

                    duration = selected_call.get("duration", 0)
                    if not duration and selected_call.get("start_time"):
                        try:
                            start = selected_call["start_time"]
                            if isinstance(start, datetime):
                                duration = int(
                                    (
                                        datetime.now() - start.replace(tzinfo=None)
                                    ).total_seconds()
                                )
                        except Exception:
                            pass
                    st.markdown(f"**Duration:** {format_duration(duration)}")

                st.markdown("---")

                # Live transcript section
                render_transcript(selected_sid)

                st.markdown("---")
                st.markdown("**Controls**")

                btn_col1, btn_col2 = st.columns(2)

                with btn_col1:
                    if st.button("Refresh", use_container_width=True, type="primary"):
                        st.rerun()

                with btn_col2:
                    if st.button(
                        "Hangup Call", use_container_width=True, type="secondary"
                    ):
                        try:
                            import asyncio

                            result = asyncio.run(manager.hangup(selected_sid))
                            if result.get("success"):
                                st.success("Call terminated")
                                st.session_state.selected_call = None
                                if selected_sid in st.session_state.call_cache:
                                    del st.session_state.call_cache[selected_sid]
                                time.sleep(0.5)
                                st.rerun()
                            else:
                                st.error(
                                    f"Failed: {result.get('error', 'Unknown error')}"
                                )
                        except Exception as e:
                            st.error(f"Error: {e}")
            else:
                st.info("Selected call no longer active")
                st.session_state.selected_call = None
        else:
            st.info("Select a call to view details and live transcript")

st.markdown("---")

# Manual refresh and optional auto-refresh
refresh_col1, refresh_col2, refresh_col3 = st.columns([2, 1, 1])

with refresh_col1:
    st.caption("Sonus AI - Live Call Monitoring | Real-time WebSocket Events")

with refresh_col2:
    auto_refresh = st.checkbox(
        "Auto-refresh",
        value=False,
        key="auto_refresh_toggle",
        help="Auto-refresh every 5 seconds",
    )

with refresh_col3:
    if st.button("🔄 Refresh", key="manual_refresh_calls", use_container_width=True):
        st.rerun()

# Auto-refresh using JavaScript (non-blocking)
if auto_refresh:
    import streamlit.components.v1 as components

    components.html(
        """
        <script>
            setTimeout(function() {
                window.parent.document.querySelector('[data-testid="stApp"]').dispatchEvent(
                    new KeyboardEvent('keydown', {key: 'r', ctrlKey: true})
                );
                // Fallback: reload the page
                window.parent.location.reload();
            }, 5000);
        </script>
        """,
        height=0,
    )
