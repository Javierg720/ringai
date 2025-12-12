"""
Sonus AI - Streamlit Entry Point
Main dashboard with live metrics, system status, and WebPhone bar.

Run with: streamlit run main.py
"""

# Load environment variables first
from dotenv import load_dotenv

load_dotenv()

import streamlit as st
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any
import pandas as pd

# Page config must be first Streamlit command
st.set_page_config(
    page_title="Dashboard",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# Import utilities
from utils.storage import init_db, get_db
from utils.styling import apply_ios_styling, render_sidebar


# Initialize database and apply styling
init_db()
apply_ios_styling()
render_sidebar("Home")


# ==================== SIGNALWIRE DATA FETCHING ====================


def get_api_health() -> Dict[str, Any]:
    """
    Fetch health data from the Sonus AI API server.
    Returns active call count and SignalWire connection status.
    """
    try:
        response = requests.get("http://localhost:8080/health", timeout=2)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.RequestException:
        pass
    return {"status": "offline", "active_calls": 0, "signalwire_configured": False}


def get_signalwire_status() -> Dict[str, Any]:
    """
    Check SignalWire connection status via the API server.
    """
    health = get_api_health()
    return {
        "connected": health.get("status") == "healthy",
        "active_streams": health.get("active_calls", 0),
        "configured": health.get("signalwire_configured", False),
    }


def get_active_calls_from_signalwire() -> List[Dict[str, Any]]:
    """
    Get list of active calls from SignalWire via API.
    Falls back to local tracking if API unavailable.
    """
    try:
        # Try to get from SignalWire manager directly
        import asyncio
        from core.signalwire_manager import get_signalwire_manager

        manager = get_signalwire_manager()
        loop = asyncio.new_event_loop()
        call_sids = loop.run_until_complete(manager.list_active_calls())
        loop.close()

        calls = []
        for sid in call_sids:
            try:
                status = manager.client.calls(sid).fetch()
                calls.append(
                    {
                        "call_sid": sid,
                        "from_number": status.from_,
                        "to_number": status.to,
                        "status": status.status,
                        "direction": status.direction,
                        "duration": status.duration or 0,
                        "start_time": status.start_time,
                    }
                )
            except Exception:
                calls.append({"call_sid": sid, "status": "in-progress", "duration": 0})
        return calls
    except Exception:
        return []


def _parse_datetime_naive(dt_value) -> datetime | None:
    """
    Parse datetime value to naive datetime (no timezone).
    Handles both string timestamps and datetime objects.
    Strips timezone info for consistent comparisons with local naive datetimes.
    """
    if dt_value is None:
        return None
    if isinstance(dt_value, datetime):
        # Strip timezone info if present
        return dt_value.replace(tzinfo=None) if dt_value.tzinfo else dt_value
    if isinstance(dt_value, str):
        try:
            # Handle ISO format with or without timezone
            # Remove 'Z' suffix and any timezone offset for naive comparison
            clean_str = dt_value.replace("Z", "").split("+")[0].split("-00:00")[0]
            # Handle format: "2025-11-26 06:09:59" (SQLite default)
            if "T" in clean_str:
                return datetime.fromisoformat(clean_str)
            else:
                return datetime.strptime(clean_str, "%Y-%m-%d %H:%M:%S")
        except (ValueError, AttributeError):
            return None
    return None


def get_stats_from_db() -> Dict[str, Any]:
    """
    Get real statistics from the database.
    Combines data from both call_history and call_dispositions tables.
    """
    db = get_db()

    # Get today's date range (naive datetime for consistent comparisons)
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # Get call history from both tables
    all_calls = db.get_call_history(limit=1000)

    # Also get call dispositions (where compliance system stores calls)
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT call_id, phone, disposition, reason, duration_seconds as duration, created_at "
            "FROM call_dispositions ORDER BY created_at DESC LIMIT 1000"
        )
        dispositions = [dict(row) for row in cursor.fetchall()]

    # Combine both sources (call_history takes priority if both exist)
    seen_phones = set()
    combined_calls = []

    for call in all_calls:
        phone = call.get("phone")
        if phone:
            seen_phones.add(phone)
        combined_calls.append(call)

    # Add dispositions that aren't already in call_history
    for disp in dispositions:
        # Map call_dispositions fields to call_history format
        combined_calls.append(
            {
                "phone": disp.get("phone"),
                "disposition": disp.get("disposition"),
                "duration": disp.get("duration", 0),
                "created_at": disp.get("created_at"),
            }
        )

    # Filter today's calls
    today_calls = []
    for call in combined_calls:
        try:
            created_at = _parse_datetime_naive(call.get("created_at"))
            if created_at and created_at >= today_start:
                today_calls.append(call)
        except Exception:
            continue

    # Calculate metrics
    total_today = len(today_calls)
    answered = sum(
        1
        for c in today_calls
        if c.get("disposition") in ["answered", "completed", "in-progress"]
    )
    converted = sum(1 for c in today_calls if c.get("disposition") == "converted")
    failed = sum(
        1
        for c in today_calls
        if c.get("disposition")
        in [
            "failed",
            "no-answer",
            "busy",
            "COMPLIANCE_PRE_CALL_BLOCK",
            "COMPLIANCE_OPT_OUT",
        ]
    )

    # Calculate calls per hour (last 60 minutes)
    one_hour_ago = datetime.now() - timedelta(hours=1)
    calls_last_hour = 0
    for call in combined_calls:
        try:
            created_at = _parse_datetime_naive(call.get("created_at"))
            if created_at and created_at >= one_hour_ago:
                calls_last_hour += 1
        except Exception:
            continue

    # Calculate average duration
    durations = [c.get("duration", 0) for c in today_calls if c.get("duration")]
    avg_duration = sum(durations) / len(durations) if durations else 0

    # Answer rate
    answer_rate = (answered / total_today * 100) if total_today > 0 else 0

    # Conversion rate
    conversion_rate = (converted / total_today * 100) if total_today > 0 else 0

    # Get active campaigns
    campaigns = db.get_all_campaigns(status="active")

    return {
        "total_calls_today": total_today,
        "answered_today": answered,
        "converted_today": converted,
        "failed_today": failed,
        "calls_per_hour": calls_last_hour,
        "answer_rate": round(answer_rate, 1),
        "conversion_rate": round(conversion_rate, 1),
        "avg_duration": round(avg_duration, 1),
        "campaigns_running": len(campaigns),
        "timestamp": datetime.now().isoformat(),
    }


def get_recent_activity() -> List[Dict[str, Any]]:
    """
    Get recent call activity from database.
    Combines data from both call_history and call_dispositions tables.
    """
    db = get_db()
    call_history = db.get_call_history(limit=20)

    # Also get call dispositions
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT call_id as id, phone, disposition, duration_seconds as duration, created_at "
            "FROM call_dispositions ORDER BY created_at DESC LIMIT 20"
        )
        dispositions = [dict(row) for row in cursor.fetchall()]

    # Combine and sort by created_at
    combined = list(call_history) + dispositions

    # Sort by created_at descending
    def get_sort_key(call):
        created_at = _parse_datetime_naive(call.get("created_at"))
        return created_at if created_at else datetime.min

    combined.sort(key=get_sort_key, reverse=True)
    combined = combined[:20]  # Limit to 20 most recent

    activities = []
    for call in combined:
        try:
            created_at = _parse_datetime_naive(call.get("created_at"))

            if created_at:
                time_diff = datetime.now() - created_at
                if time_diff.days > 0:
                    time_ago = f"{time_diff.days}d ago"
                elif time_diff.seconds >= 3600:
                    time_ago = f"{time_diff.seconds // 3600}h ago"
                else:
                    time_ago = f"{max(1, time_diff.seconds // 60)}m ago"
            else:
                time_ago = "just now"

            # Format duration
            duration = call.get("duration", 0) or 0
            if duration > 0:
                mins = duration // 60
                secs = duration % 60
                duration_str = f"{mins}:{secs:02d}"
            else:
                duration_str = None

            activities.append(
                {
                    "time_ago": time_ago,
                    "call_sid": call.get("id"),
                    "action": "called",
                    "target": call.get("phone", "Unknown"),
                    "status": call.get("disposition", "unknown"),
                    "duration": duration_str,
                }
            )
        except Exception:
            continue

    return activities


def get_hourly_calls_data() -> List[Dict[str, Any]]:
    """
    Get hourly call data for the last 24 hours from database.
    Combines data from both call_history and call_dispositions tables.
    """
    db = get_db()
    all_calls = db.get_call_history(limit=5000)

    # Also get call dispositions
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT phone, created_at FROM call_dispositions ORDER BY created_at DESC LIMIT 5000"
        )
        dispositions = [dict(row) for row in cursor.fetchall()]

    # Combine both sources
    combined_calls = list(all_calls) + dispositions

    # Initialize hourly buckets
    now = datetime.now()
    hourly_data = {}
    for i in range(24, 0, -1):
        hour_time = now - timedelta(hours=i)
        hour_key = hour_time.strftime("%H:00")
        hourly_data[hour_key] = 0

    # Count calls per hour
    for call in combined_calls:
        try:
            created_at = _parse_datetime_naive(call.get("created_at"))

            if created_at and created_at >= now - timedelta(hours=24):
                hour_key = created_at.strftime("%H:00")
                if hour_key in hourly_data:
                    hourly_data[hour_key] += 1
        except Exception:
            continue

    return [{"Hour": k, "Calls": v} for k, v in hourly_data.items()]


# ==================== FORMATTING UTILITIES ====================


def format_duration(seconds: int) -> str:
    """Format seconds into readable duration."""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins}m {secs}s"
    else:
        hours = seconds // 3600
        mins = (seconds % 3600) // 60
        return f"{hours}h {mins}m"


def get_status_color(status: str) -> str:
    """Get color for call status."""
    status_colors = {
        "queued": "#a0a0a0",
        "ringing": "#eab308",
        "in-progress": "#22c55e",
        "completed": "#3b82f6",
        "busy": "#e85d04",
        "failed": "#ef4444",
        "no-answer": "#ef4444",
        "answered": "#22c55e",
        "converted": "#10b981",
    }
    return status_colors.get(status, "#b0b0b0")


# ==================== MAIN DASHBOARD ====================


def main():
    """Main dashboard rendering."""

    # Get SignalWire status for metrics
    sw_status = get_signalwire_status()

    # Page header
    st.markdown(
        '<h1 style="margin-bottom: 2rem;">Sonus AI Dashboard</h1>',
        unsafe_allow_html=True,
    )

    # Fetch real data
    api_health = get_api_health()
    db_stats = get_stats_from_db()
    active_calls = get_active_calls_from_signalwire()
    activities = get_recent_activity()

    # ========== SYSTEM STATUS CARDS ==========
    st.markdown("### System Status")
    status_cols = st.columns(3)

    with status_cols[0]:
        api_status = "Connected" if api_health.get("status") == "healthy" else "Offline"
        api_color = "#007AFF" if api_health.get("status") == "healthy" else "#ef4444"
        st.markdown(
            f"""
            <div style="
                background: #ffffff;
                border-radius: 12px;
                border: 1px solid rgba(0,0,0,0.08);
                border-left: 3px solid #007AFF;
                padding: 1rem;
                margin-bottom: 1rem;
            ">
                <div style="color: #1d1d1f; font-size: 0.8rem; margin-bottom: 0.5rem;">API Server</div>
                <div style="color: {api_color}; font-size: 1.25rem; font-weight: 600;">{api_status}</div>
                <div style="color: #6e6e73; font-size: 0.75rem; margin-top: 0.25rem;">localhost:8080</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

    with status_cols[1]:
        sw_connected = "Connected" if sw_status["configured"] else "Not Configured"
        sw_color = "#22c55e" if sw_status["configured"] else "#eab308"
        st.markdown(
            f"""
            <div style="
                background: #ffffff;
                border-radius: 12px;
                border: 1px solid rgba(0,0,0,0.08);
                padding: 1rem;
                margin-bottom: 1rem;
            ">
                <div style="color: #1d1d1f; font-size: 0.8rem; margin-bottom: 0.5rem;">SignalWire</div>
                <div style="color: {sw_color}; font-size: 1.25rem; font-weight: 600;">{sw_connected}</div>
                <div style="color: #6e6e73; font-size: 0.75rem; margin-top: 0.25rem;">Cloud Telephony</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

    with status_cols[2]:
        stream_count = sw_status["active_streams"]
        stream_color = "#007AFF" if stream_count > 0 else "#a0a0a0"
        st.markdown(
            f"""
            <div style="
                background: #ffffff;
                border-radius: 12px;
                border: 1px solid rgba(0,0,0,0.08);
                border-left: 3px solid #007AFF;
                padding: 1rem;
                margin-bottom: 1rem;
            ">
                <div style="color: #1d1d1f; font-size: 0.8rem; margin-bottom: 0.5rem;">Media Streams</div>
                <div style="color: {stream_color}; font-size: 1.25rem; font-weight: 600;">{stream_count} Active</div>
                <div style="color: #6e6e73; font-size: 0.75rem; margin-top: 0.25rem;">WebSocket Connections</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='margin-bottom: 1.5rem;'></div>", unsafe_allow_html=True)

    # ========== LIVE METRICS ROW ==========
    st.markdown("### Live Metrics")
    metric_cols = st.columns(4)

    with metric_cols[0]:
        st.metric(
            label="Active Calls",
            value=len(active_calls),
            delta=f"{sw_status['active_streams']} streams",
        )

    with metric_cols[1]:
        st.metric(
            label="Calls Today",
            value=db_stats["total_calls_today"],
            delta=f"{db_stats['calls_per_hour']}/hr",
        )

    with metric_cols[2]:
        st.metric(
            label="Answer Rate",
            value=f"{db_stats['answer_rate']}%",
            delta=f"{db_stats['answered_today']} answered",
        )

    with metric_cols[3]:
        st.metric(
            label="Conversion Rate",
            value=f"{db_stats['conversion_rate']}%",
            delta=f"{db_stats['converted_today']} converted",
        )

    st.markdown("<div style='margin-bottom: 2rem;'></div>", unsafe_allow_html=True)

    # ========== ACTIVE CALLS (LIVE BOT POOL) ==========
    st.markdown(
        '<h2 style="margin-bottom: 1rem;">Active Calls</h2>', unsafe_allow_html=True
    )

    if active_calls:
        # Create grid for active call cards
        cols_per_row = 4
        for i in range(0, len(active_calls), cols_per_row):
            cols = st.columns(cols_per_row)
            for j, col in enumerate(cols):
                if i + j < len(active_calls):
                    call = active_calls[i + j]
                    status = call.get("status", "unknown")
                    status_color = get_status_color(status)
                    duration = call.get("duration", 0)

                    with col:
                        st.markdown(
                            f"""
                            <div style="
                                background: #ffffff;
                                border-radius: 12px;
                                border: 1px solid rgba(0,0,0,0.08);
                                padding: 1rem;
                                margin-bottom: 1rem;
                                border-left: 3px solid {status_color};
                            ">
                                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                                    <span style="color: #1d1d1f; font-weight: 600; font-size: 0.85rem;">
                                        {call.get("call_sid", "")[:12]}...
                                    </span>
                                    <span style="
                                        padding: 0.2rem 0.5rem;
                                        border-radius: 6px;
                                        font-size: 0.7rem;
                                        font-weight: 600;
                                        text-transform: uppercase;
                                        background: rgba(255,255,255,0.1);
                                        color: {status_color};
                                    ">
                                        {status}
                                    </span>
                                </div>
                                <div style="color: #1d1d1f; font-size: 0.8rem; margin-bottom: 0.25rem;">
                                    To: {call.get("to_number", "Unknown")}
                                </div>
                                <div style="color: #6e6e73; font-size: 0.75rem;">
                                    Duration: {format_duration(duration)}
                                </div>
                            </div>
                        """,
                            unsafe_allow_html=True,
                        )
    else:
        st.markdown(
            """
            <div style="
                background: #ffffff;
                border-radius: 12px;
                border: 1px solid rgba(0,0,0,0.08);
                padding: 2rem;
                text-align: center;
                color: #6e6e73;
            ">
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">📞</div>
                <div style="font-size: 1rem;">No active calls</div>
                <div style="font-size: 0.8rem; margin-top: 0.25rem;">Start a campaign to see live calls here</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='margin-bottom: 2rem;'></div>", unsafe_allow_html=True)

    # ========== CHARTS SECTION ==========
    st.markdown(
        '<h2 style="margin-bottom: 1rem;">Calls per Hour (Last 24h)</h2>',
        unsafe_allow_html=True,
    )

    hourly_data = get_hourly_calls_data()
    if any(d["Calls"] > 0 for d in hourly_data):
        chart_df = pd.DataFrame(hourly_data)
        st.line_chart(chart_df.set_index("Hour"), height=300)
    else:
        # Empty state chart
        chart_df = pd.DataFrame(hourly_data)
        st.line_chart(chart_df.set_index("Hour"), height=300)
        st.caption(
            "No call data in the last 24 hours. Start a campaign to see activity."
        )

    # Footer spacing
    st.markdown("<br>" * 2, unsafe_allow_html=True)


# ==================== RUN APP ====================
main()
