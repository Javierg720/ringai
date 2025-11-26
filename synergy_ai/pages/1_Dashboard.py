"""
NeuralSync - Dashboard Page
Live metrics, bot pool monitoring, performance charts, and activity feed
iOS 18.2 styling with auto-refresh
"""

import streamlit as st
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import random

# Import utilities
from utils.storage import get_db
from utils.styling import apply_ios_styling, get_status_dot, render_sidebar

# Try to import dialer, fallback to mock data if not available
try:
    from core.dialer import get_dialer, BotState, CampaignState
    DIALER_AVAILABLE = True
except ImportError:
    DIALER_AVAILABLE = False
    BotState = None
    CampaignState = None


# Apply styling and render sidebar
apply_ios_styling()
render_sidebar("Dashboard")


# ==================== MOCK DATA GENERATION ====================

def generate_mock_stats() -> Dict[str, Any]:
    """Generate mock statistics when dialer is not available"""
    return {
        'active_bots': random.randint(3, 8),
        'idle_bots': random.randint(2, 5),
        'total_bots': 10,
        'active_calls': random.randint(2, 6),
        'calls_per_hour': random.randint(45, 85),
        'total_calls_today': random.randint(150, 350),
        'successful_calls_today': random.randint(80, 180),
        'failed_calls_today': random.randint(30, 80),
        'conversion_rate': round(random.uniform(35.0, 55.0), 1),
        'average_call_duration': round(random.uniform(120.0, 240.0), 1),
        'campaigns_running': random.randint(1, 3),
        'leads_in_queue': random.randint(50, 200),
        'timestamp': datetime.now().isoformat()
    }


def generate_mock_bots() -> List[Dict[str, Any]]:
    """Generate mock bot data when dialer is not available"""
    states = ['idle', 'dialing', 'talking', 'ringing', 'wrapup']
    phone_numbers = [
        '+1-555-0101', '+1-555-0102', '+1-555-0103', '+1-555-0104',
        '+1-555-0105', '+1-555-0106', '+1-555-0107', '+1-555-0108'
    ]

    bots = []
    for i in range(20):
        state = random.choice(states) if i < 10 else 'idle'

        # Calculate uptime (time since created)
        created_delta = timedelta(hours=random.randint(0, 24), minutes=random.randint(0, 59))
        created_at = datetime.now() - created_delta
        uptime_seconds = int(created_delta.total_seconds())

        # Calculate call duration for active bots
        call_duration = 0
        phone = None
        if state in ['talking', 'ringing', 'dialing']:
            call_duration = random.randint(10, 300)
            phone = random.choice(phone_numbers)

        bots.append({
            'bot_id': f'bot_{i+1:02d}',
            'state': state,
            'current_phone': phone,
            'call_duration': call_duration,
            'uptime': uptime_seconds,
            'created_at': created_at,
            'total_calls': random.randint(5, 50),
            'successful_calls': random.randint(3, 40)
        })

    return bots


def generate_mock_activity() -> List[Dict[str, Any]]:
    """Generate mock activity feed"""
    activities = []
    actions = [
        ('called', '+1-555-0123', 'answered', '2:15'),
        ('called', '+1-555-0456', 'voicemail', '0:45'),
        ('called', '+1-555-0789', 'no answer', '0:00'),
        ('called', '+1-555-0321', 'answered', '3:42'),
        ('called', '+1-555-0654', 'busy', '0:00'),
        ('started', 'Campaign Alpha', 'running', None),
        ('called', '+1-555-0987', 'answered', '1:58'),
        ('paused', 'Campaign Beta', 'paused', None),
    ]

    for i, (action, target, status, duration) in enumerate(actions):
        time_ago = f"{i+1}m ago" if i < 10 else f"{i}m ago"
        bot_id = f"bot_{random.randint(1, 20):02d}" if action == 'called' else None

        activities.append({
            'time_ago': time_ago,
            'bot_id': bot_id,
            'action': action,
            'target': target,
            'status': status,
            'duration': duration
        })

    return activities


def generate_hourly_calls_data() -> List[Dict[str, Any]]:
    """Generate mock hourly calls data for chart"""
    data = []
    now = datetime.now()

    for i in range(24, 0, -1):
        hour_time = now - timedelta(hours=i)
        calls = random.randint(15, 45)

        data.append({
            'hour': hour_time.strftime('%H:%M'),
            'calls': calls,
            'timestamp': hour_time
        })

    return data


# ==================== DATA FETCHING ====================

def is_demo_mode() -> bool:
    """Check if demo mode is enabled"""
    return st.session_state.get('demo_mode', True)


def get_empty_stats() -> Dict[str, Any]:
    """Return empty statistics when demo mode is off"""
    return {
        'active_bots': 0,
        'idle_bots': 0,
        'total_bots': 20,
        'active_calls': 0,
        'calls_per_hour': 0,
        'total_calls_today': 0,
        'successful_calls_today': 0,
        'failed_calls_today': 0,
        'conversion_rate': 0.0,
        'average_call_duration': 0.0,
        'campaigns_running': 0,
        'leads_in_queue': 0,
        'timestamp': datetime.now().isoformat()
    }


def get_stats() -> Dict[str, Any]:
    """Get statistics from dialer or mock data"""
    # If demo mode is off, return empty/real data only
    if not is_demo_mode():
        if DIALER_AVAILABLE:
            try:
                dialer = get_dialer()
                # Return real stats if available
                return get_empty_stats()  # Would return real dialer stats
            except:
                return get_empty_stats()
        return get_empty_stats()

    # Demo mode is on - show mock data
    if DIALER_AVAILABLE:
        try:
            dialer = get_dialer()
            return generate_mock_stats()
        except Exception as e:
            st.warning(f"Failed to get dialer stats: {e}")
            return generate_mock_stats()
    else:
        return generate_mock_stats()


def get_empty_bots() -> List[Dict[str, Any]]:
    """Return empty/idle bots when demo mode is off"""
    bots = []
    for i in range(20):
        bots.append({
            'bot_id': f'bot_{i+1:02d}',
            'state': 'idle',
            'current_phone': None,
            'call_duration': 0,
            'uptime': 0,
            'created_at': datetime.now(),
            'total_calls': 0,
            'successful_calls': 0
        })
    return bots


def get_bot_pool() -> List[Dict[str, Any]]:
    """Get bot pool information from dialer or mock data"""
    # If demo mode is off, return idle bots
    if not is_demo_mode():
        if DIALER_AVAILABLE:
            try:
                dialer = get_dialer()
                # Return real bot data if available
                return get_empty_bots()
            except:
                return get_empty_bots()
        return get_empty_bots()

    # Demo mode is on - show mock data
    if DIALER_AVAILABLE:
        try:
            dialer = get_dialer()
            bots = []

            for bot_id, bot in dialer.bots.items():
                uptime = int((datetime.now() - bot.created_at).total_seconds())
                call_duration = 0
                if bot.state in [BotState.TALKING, BotState.RINGING, BotState.DIALING]:
                    call_duration = int((datetime.now() - bot.last_activity).total_seconds())

                phone = None
                if bot.current_lead:
                    phone = bot.current_lead.phone_number

                bots.append({
                    'bot_id': bot_id,
                    'state': bot.state.value if hasattr(bot.state, 'value') else str(bot.state),
                    'current_phone': phone,
                    'call_duration': call_duration,
                    'uptime': uptime,
                    'created_at': bot.created_at,
                    'total_calls': bot.total_calls,
                    'successful_calls': bot.successful_calls
                })

            return bots
        except Exception as e:
            st.warning(f"Failed to get bot pool: {e}")
            return generate_mock_bots()
    else:
        return generate_mock_bots()


def get_recent_activity() -> List[Dict[str, Any]]:
    """Get recent activity from database or mock data"""
    # If demo mode is off, only show real database activity
    if not is_demo_mode():
        try:
            db = get_db()
            call_history = db.get_call_history(limit=20)
            if not call_history:
                return []  # Return empty list instead of mock data
            # Process real data...
            activities = []
            for call in call_history:
                created_at = datetime.fromisoformat(call['created_at']) if isinstance(call['created_at'], str) else call['created_at']
                time_diff = datetime.now() - created_at
                if time_diff.days > 0:
                    time_ago = f"{time_diff.days}d ago"
                elif time_diff.seconds >= 3600:
                    time_ago = f"{time_diff.seconds // 3600}h ago"
                else:
                    time_ago = f"{time_diff.seconds // 60}m ago"
                duration = None
                if call.get('duration', 0) > 0:
                    mins = call['duration'] // 60
                    secs = call['duration'] % 60
                    duration = f"{mins}:{secs:02d}"
                activities.append({
                    'time_ago': time_ago,
                    'bot_id': f"bot_{call.get('bot_id', 0):02d}" if call.get('bot_id') else None,
                    'action': 'called',
                    'target': call['phone'],
                    'status': call.get('disposition', 'unknown'),
                    'duration': duration
                })
            return activities
        except:
            return []

    # Demo mode is on
    try:
        db = get_db()
        call_history = db.get_call_history(limit=20)

        if not call_history:
            return generate_mock_activity()

        activities = []
        for call in call_history:
            # Calculate time ago
            created_at = datetime.fromisoformat(call['created_at']) if isinstance(call['created_at'], str) else call['created_at']
            time_diff = datetime.now() - created_at

            if time_diff.days > 0:
                time_ago = f"{time_diff.days}d ago"
            elif time_diff.seconds >= 3600:
                time_ago = f"{time_diff.seconds // 3600}h ago"
            else:
                time_ago = f"{time_diff.seconds // 60}m ago"

            # Format duration
            duration = None
            if call.get('duration', 0) > 0:
                mins = call['duration'] // 60
                secs = call['duration'] % 60
                duration = f"{mins}:{secs:02d}"

            activities.append({
                'time_ago': time_ago,
                'bot_id': f"bot_{call.get('bot_id', 0):02d}" if call.get('bot_id') else None,
                'action': 'called',
                'target': call['phone'],
                'status': call.get('disposition', 'unknown'),
                'duration': duration
            })

        return activities
    except Exception as e:
        st.warning(f"Failed to get activity: {e}")
        return generate_mock_activity()


# ==================== AUTO-REFRESH LOGIC ====================

def init_refresh_state():
    """Initialize refresh state in session"""
    if 'last_refresh' not in st.session_state:
        st.session_state.last_refresh = time.time()
    if 'refresh_interval' not in st.session_state:
        st.session_state.refresh_interval = 2  # 2 seconds


def should_refresh() -> bool:
    """Check if page should refresh"""
    current_time = time.time()
    elapsed = current_time - st.session_state.last_refresh

    if elapsed >= st.session_state.refresh_interval:
        st.session_state.last_refresh = current_time
        return True
    return False


# ==================== FORMATTING UTILITIES ====================

def format_duration(seconds: int) -> str:
    """Format seconds into readable duration"""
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


def format_uptime(seconds: int) -> str:
    """Format uptime in human-readable format"""
    if seconds < 3600:
        mins = seconds // 60
        return f"{mins}m"
    elif seconds < 86400:
        hours = seconds // 3600
        mins = (seconds % 3600) // 60
        return f"{hours}h {mins}m"
    else:
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        return f"{days}d {hours}h"


def get_state_color(state: str) -> str:
    """Get color for bot state"""
    state_colors = {
        'idle': '#666666',
        'dialing': '#eab308',
        'ringing': '#e85d04',
        'talking': '#22c55e',
        'wrapup': '#3b82f6',
        'error': '#ef4444'
    }
    return state_colors.get(state, '#888888')


def get_state_indicator(state: str) -> str:
    """Get text indicator for bot state"""
    state_indicators = {
        'idle': '[--]',
        'dialing': '[DIAL]',
        'ringing': '[RING]',
        'talking': '[ACTIVE]',
        'wrapup': '[WRAP]',
        'error': '[ERR]'
    }
    return state_indicators.get(state, '[--]')


# ==================== MAIN DASHBOARD ====================

def main():
    """Main dashboard rendering"""

    # Initialize refresh state
    init_refresh_state()

    # Page header
    st.markdown('<h1 style="margin-bottom: 2rem;">Dashboard</h1>', unsafe_allow_html=True)

    # Fetch data
    stats = get_stats()
    bots = get_bot_pool()
    activities = get_recent_activity()

    # ========== LIVE METRICS ROW ==========

    metric_cols = st.columns(4)

    with metric_cols[0]:
        st.metric(
            label="Active Calls",
            value=stats['active_calls'],
            delta=f"{stats['active_bots']} bots active"
        )

    with metric_cols[1]:
        st.metric(
            label="Campaigns Running",
            value=stats.get('campaigns_running', 0),
            delta=f"{stats['total_bots']} total bots"
        )

    with metric_cols[2]:
        st.metric(
            label="Calls Today",
            value=stats['total_calls_today'],
            delta=f"{stats['calls_per_hour']}/hr"
        )

    with metric_cols[3]:
        st.metric(
            label="Conversion %",
            value=f"{stats['conversion_rate']:.1f}%",
            delta=f"{stats['successful_calls_today']} converted"
        )

    st.markdown("<div style='margin-bottom: 2rem;'></div>", unsafe_allow_html=True)

    # ========== BOT POOL GRID ==========

    st.markdown('<h2 style="margin-bottom: 1rem;">Bot Pool</h2>', unsafe_allow_html=True)

    # Create 4 columns for bot grid (5 bots per row = 4 rows total for 20 bots)
    bot_rows = 5
    bot_cols_per_row = 4

    for row in range(bot_rows):
        cols = st.columns(bot_cols_per_row)

        for col_idx in range(bot_cols_per_row):
            bot_idx = row * bot_cols_per_row + col_idx

            if bot_idx < len(bots):
                bot = bots[bot_idx]

                with cols[col_idx]:
                    # Bot card with state-based styling
                    state_color = get_state_color(bot['state'])
                    state_indicator = get_state_indicator(bot['state'])

                    card_html = f"""
                    <div style="
                        background: #1e1e1e;
                        border-radius: 12px;
                        border: 1px solid rgba(255,255,255,0.06);
                        padding: 1rem;
                        margin-bottom: 1rem;
                    ">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
                            <span style="color: #ffffff; font-weight: 600; font-size: 0.95rem;">
                                {bot['bot_id']}
                            </span>
                            <span style="font-size: 0.75rem; color: {state_color};">
                                {state_indicator}
                            </span>
                        </div>

                        <div style="margin-bottom: 0.5rem;">
                            <span style="
                                display: inline-block;
                                padding: 0.25rem 0.6rem;
                                border-radius: 8px;
                                font-size: 0.7rem;
                                font-weight: 600;
                                text-transform: uppercase;
                                background: rgba(255, 255, 255, 0.1);
                                color: {state_color};
                                border: 1px solid {state_color};
                            ">
                                {bot['state']}
                            </span>
                        </div>

                        {f'''<div style="color: rgba(255,255,255,0.7); font-size: 0.8rem; margin-bottom: 0.25rem;">
                            Phone: {bot['current_phone']}
                        </div>''' if bot['current_phone'] else ''}

                        {f'''<div style="color: rgba(255,255,255,0.7); font-size: 0.8rem; margin-bottom: 0.25rem;">
                            Duration: {format_duration(bot['call_duration'])}
                        </div>''' if bot['call_duration'] > 0 else ''}

                        <div style="color: rgba(255,255,255,0.4); font-size: 0.75rem; margin-top: 0.5rem; padding-top: 0.5rem; border-top: 1px solid rgba(255,255,255,0.06);">
                            Uptime: {format_uptime(bot['uptime'])}
                        </div>
                    </div>
                    """

                    st.markdown(card_html, unsafe_allow_html=True)

    st.markdown("<div style='margin-bottom: 2rem;'></div>", unsafe_allow_html=True)

    # ========== CHARTS & ACTIVITY SECTION ==========

    chart_col, activity_col = st.columns([2, 1])

    with chart_col:
        st.markdown('<h2 style="margin-bottom: 1rem;">Calls per Hour (Last 24h)</h2>', unsafe_allow_html=True)

        # Generate hourly data - only if demo mode is on
        import pandas as pd
        if is_demo_mode():
            hourly_data = generate_hourly_calls_data()
            chart_df = pd.DataFrame([
                {'Hour': d['hour'], 'Calls': d['calls']}
                for d in hourly_data
            ])
            st.line_chart(chart_df.set_index('Hour'), height=300)
        else:
            # Empty chart when demo mode is off
            now = datetime.now()
            empty_data = [{'Hour': (now - timedelta(hours=i)).strftime('%H:%M'), 'Calls': 0} for i in range(24, 0, -1)]
            chart_df = pd.DataFrame(empty_data)
            st.line_chart(chart_df.set_index('Hour'), height=300)
            st.caption("No call data yet. Start a campaign to see activity.")

    with activity_col:
        st.markdown('<h2 style="margin-bottom: 1rem;">Recent Activity</h2>', unsafe_allow_html=True)

        # Activity feed
        activity_html = """
        <div style="
            background: #1e1e1e;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.06);
            padding: 1rem;
            max-height: 400px;
            overflow-y: auto;
        ">
        """

        if not activities:
            # Show empty state
            activity_html += """
            <div style="
                padding: 2rem;
                text-align: center;
                color: rgba(255,255,255,0.4);
            ">
                <div style="font-size: 1rem; margin-bottom: 0.5rem;">No activity yet</div>
                <div style="font-size: 0.8rem; margin-top: 0.25rem;">Start a campaign to see calls here</div>
            </div>
            """
        else:
            for activity in activities[:10]:  # Show last 10 activities
                status_color = {
                    'answered': '#22c55e',
                    'voicemail': '#eab308',
                    'no answer': '#ef4444',
                    'busy': '#e85d04',
                    'running': '#22c55e',
                    'paused': '#eab308'
                }.get(activity['status'], '#888888')

                bot_text = f"<strong>{activity['bot_id']}</strong> " if activity['bot_id'] else ""
                duration_text = f" ({activity['duration']})" if activity['duration'] else ""

                activity_html += f"""
                <div style="
                    padding: 0.75rem;
                    margin-bottom: 0.5rem;
                    border-radius: 8px;
                    background: rgba(255, 255, 255, 0.03);
                    border-left: 3px solid {status_color};
                ">
                    <div style="color: rgba(255,255,255,0.7); font-size: 0.85rem;">
                        {bot_text}{activity['action']} <strong>{activity['target']}</strong>{duration_text}
                    </div>
                    <div style="color: rgba(255,255,255,0.4); font-size: 0.75rem; margin-top: 0.25rem;">
                        {activity['status']} - {activity['time_ago']}
                    </div>
                </div>
                """

        activity_html += "</div>"
        st.markdown(activity_html, unsafe_allow_html=True)

    # ========== AUTO-REFRESH ==========

    # Check if should refresh and trigger rerun
    if should_refresh():
        time.sleep(0.1)  # Small delay to prevent too rapid refreshes
        st.rerun()

    # Display last update time
    st.markdown(
        f"<div style='text-align: center; color: rgba(255,255,255,0.4); font-size: 0.8rem; margin-top: 2rem;'>"
        f"Last updated: {datetime.now().strftime('%H:%M:%S')} - Auto-refresh: {st.session_state.refresh_interval}s"
        f"</div>",
        unsafe_allow_html=True
    )


# ==================== RUN APP ====================

# In Streamlit multipage apps, we always run main()
main()
