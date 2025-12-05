"""
ringai - Live Calls Monitoring
Real-time call monitoring via SignalWire Cloud
"""

import streamlit as st
import time
from datetime import datetime
from typing import Dict, List, Any

from utils.styling import apply_ios_styling, render_sidebar
from utils.storage import get_db

apply_ios_styling()
render_sidebar("Live Calls")

if "selected_call" not in st.session_state:
    st.session_state.selected_call = None


def format_duration(seconds: int) -> str:
    if seconds < 3600:
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"
    else:
        hours, remainder = divmod(seconds, 3600)
        mins, secs = divmod(remainder, 60)
        return f"{hours:02d}:{mins:02d}:{secs:02d}"


def get_live_calls() -> List[Dict[str, Any]]:
    """Get live calls from SignalWire."""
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
                    duration = int((datetime.now() - call.start_time.replace(tzinfo=None)).total_seconds())

                calls.append({
                    'call_sid': sid,
                    'from_number': call.from_,
                    'to_number': call.to,
                    'status': call.status,
                    'direction': call.direction,
                    'duration': duration,
                    'start_time': call.start_time
                })
            except Exception as e:
                calls.append({
                    'call_sid': sid,
                    'status': 'in-progress',
                    'duration': 0
                })
    except Exception as e:
        st.error(f"Cannot connect to SignalWire: {e}")
    return calls


def get_status_color(status: str) -> str:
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


# ==================== MAIN UI ====================

st.title("Live Calls")

# SignalWire status banner
try:
    from core.signalwire_manager import get_signalwire_manager
    manager = get_signalwire_manager()
    st.success("Connected to SignalWire Cloud")
except Exception as e:
    st.error(f"SignalWire not configured: {e}")
    st.stop()

st.caption("Monitor active SignalWire calls in real-time")

calls = get_live_calls()

# Stats row
stat_col1, stat_col2, stat_col3 = st.columns(3)
with stat_col1:
    st.metric("Active Calls", len(calls))
with stat_col2:
    talking = len([c for c in calls if c.get('status') == 'in-progress'])
    st.metric("In Progress", talking)
with stat_col3:
    ringing = len([c for c in calls if c.get('status') == 'ringing'])
    st.metric("Ringing", ringing)

st.markdown("---")

if not calls:
    st.markdown("""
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
    """, unsafe_allow_html=True)
else:
    # Display call cards
    col_list, col_detail = st.columns([1, 2])

    with col_list:
        st.markdown('<p style="color: #007AFF; font-weight: 600; font-size: 1rem;">Active Calls</p>', unsafe_allow_html=True)

        for call in calls:
            is_selected = st.session_state.selected_call == call['call_sid']
            status_color = get_status_color(call.get('status', 'unknown'))

            to_num = call.get('to_number', 'Unknown')
            duration = call.get('duration', 0)

            st.markdown(f"""
                <div style="display: flex; align-items: center; gap: 8px; padding: 4px 0;">
                    <span style="color: {status_color}; font-size: 12px;">●</span>
                    <span style="color: #fff; font-weight: 500;">{to_num}</span>
                    <span style="color: rgba(255,255,255,0.8); font-size: 0.85rem;">| {format_duration(duration)}</span>
                </div>
            """, unsafe_allow_html=True)

            btn_type = "primary" if is_selected else "secondary"
            if st.button("Select", key=f"call_{call['call_sid']}", use_container_width=True, type=btn_type):
                st.session_state.selected_call = call['call_sid']
                st.rerun()

    with col_detail:
        selected_sid = st.session_state.selected_call

        if selected_sid:
            selected_call = next((c for c in calls if c['call_sid'] == selected_sid), None)

            if selected_call:
                st.markdown('<h3 style="color: #007AFF;">Call Details</h3>', unsafe_allow_html=True)

                detail_col1, detail_col2 = st.columns(2)

                with detail_col1:
                    st.markdown(f"**Call SID:** `{selected_call['call_sid'][:20]}...`")
                    st.markdown(f"**To:** {selected_call.get('to_number', 'N/A')}")
                    st.markdown(f"**From:** {selected_call.get('from_number', 'N/A')}")

                with detail_col2:
                    st.markdown(f"**Status:** {selected_call.get('status', 'unknown')}")
                    st.markdown(f"**Direction:** {selected_call.get('direction', 'N/A')}")
                    st.markdown(f"**Duration:** {format_duration(selected_call.get('duration', 0))}")

                st.markdown("---")
                st.markdown("**Controls**")

                btn_col1, btn_col2 = st.columns(2)

                with btn_col1:
                    if st.button("Refresh", use_container_width=True, type="primary"):
                        st.rerun()

                with btn_col2:
                    if st.button("Hangup Call", use_container_width=True):
                        try:
                            import asyncio
                            result = asyncio.run(manager.hangup(selected_call['call_sid']))
                            if result.get('success'):
                                st.success("Call terminated")
                                st.session_state.selected_call = None
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error(f"Failed: {result.get('error', 'Unknown error')}")
                        except Exception as e:
                            st.error(f"Error: {e}")
            else:
                st.info("Selected call no longer active")
                st.session_state.selected_call = None
        else:
            st.info("Select a call to view details")

st.markdown("---")
st.caption("ringai - Live Call Monitoring | SignalWire Cloud")

# Auto-refresh every 3 seconds
time.sleep(3)
st.rerun()
