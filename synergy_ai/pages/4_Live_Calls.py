"""
NeuralSync - Live Calls Monitoring
Real-time call monitoring with clickable agent cards for Listen, Takeover, and Hangup
"""

import streamlit as st
import time
from datetime import datetime
from typing import Dict, List, Any
import random

from utils.styling import apply_ios_styling, render_sidebar
from utils.storage import get_db
from core.sip_manager import get_sip_manager
from core.dialer import get_dialer


apply_ios_styling()
render_sidebar("Live Calls")

if "selected_agent" not in st.session_state:
    st.session_state.selected_agent = None


def format_duration(seconds: int) -> str:
    if seconds < 3600:
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"
    else:
        hours, remainder = divmod(seconds, 3600)
        mins, secs = divmod(remainder, 60)
        return f"{hours:02d}:{mins:02d}:{secs:02d}"


def is_demo_mode() -> bool:
    return st.session_state.get('demo_mode', True)


def get_live_agents() -> List[Dict[str, Any]]:
    if is_demo_mode():
        return [
            {'id': 'bot-001', 'name': 'Agent 1', 'extension': '6001', 'status': 'talking',
             'phone_number': '+1 (555) 123-4567', 'lead_name': 'John Smith',
             'duration': random.randint(45, 180), 'campaign': 'Summer Promo',
             'sentiment': 'positive', 'channel_id': 'PJSIP/6001-00000001'},
            {'id': 'bot-002', 'name': 'Agent 2', 'extension': '6002', 'status': 'talking',
             'phone_number': '+1 (555) 234-5678', 'lead_name': 'Jane Doe',
             'duration': random.randint(20, 90), 'campaign': 'Summer Promo',
             'sentiment': 'neutral', 'channel_id': 'PJSIP/6002-00000002'},
            {'id': 'bot-003', 'name': 'Agent 3', 'extension': '6003', 'status': 'ringing',
             'phone_number': '+1 (555) 345-6789', 'lead_name': 'Bob Wilson',
             'duration': random.randint(5, 15), 'campaign': 'Q4 Outreach',
             'sentiment': None, 'channel_id': 'PJSIP/6003-00000003'},
            {'id': 'bot-004', 'name': 'Agent 4', 'extension': '6004', 'status': 'idle',
             'phone_number': None, 'lead_name': None, 'duration': 0,
             'campaign': None, 'sentiment': None, 'channel_id': None},
            {'id': 'bot-005', 'name': 'Agent 5', 'extension': '6005', 'status': 'talking',
             'phone_number': '+1 (555) 456-7890', 'lead_name': 'Alice Brown',
             'duration': random.randint(60, 240), 'campaign': 'Q4 Outreach',
             'sentiment': 'negative', 'channel_id': 'PJSIP/6005-00000005'},
            {'id': 'bot-006', 'name': 'Agent 6', 'extension': '6006', 'status': 'idle',
             'phone_number': None, 'lead_name': None, 'duration': 0,
             'campaign': None, 'sentiment': None, 'channel_id': None},
        ]

    agents = []
    try:
        dialer = get_dialer()
        sip_manager = get_sip_manager()
        for bot_id, bot in dialer.bots.items():
            channel = sip_manager.get_channel_by_bot(bot_id)
            duration = 0
            if bot.current_lead and bot.current_lead.last_attempt:
                duration = int((datetime.now() - bot.current_lead.last_attempt).total_seconds())
            agents.append({
                'id': bot_id,
                'name': f'Agent {bot_id[-3:]}',
                'extension': bot.extension if hasattr(bot, 'extension') else 'N/A',
                'status': bot.state.value if hasattr(bot.state, 'value') else 'idle',
                'phone_number': bot.current_lead.phone_number if bot.current_lead else None,
                'lead_name': bot.current_lead.name if bot.current_lead else None,
                'duration': duration,
                'campaign': bot.campaign_id,
                'sentiment': None,
                'channel_id': channel.channel_id if channel else None,
            })
    except Exception as e:
        st.error(f"Error fetching agents: {e}")
    return agents


def get_demo_transcript(agent_id: str) -> str:
    transcripts = {
        'bot-001': """[00:05] Agent: Hello! This is Sarah from NeuralSync. Am I speaking with John Smith?
[00:08] Customer: Yes, this is John.
[00:10] Agent: Great! I'm calling about our summer promotion. Do you have a moment?
[00:15] Customer: Sure, what's this about?
[00:18] Agent: We're offering 50% off our premium plan for new customers...
[00:25] Customer: That sounds interesting, tell me more.""",
        'bot-002': """[00:03] Agent: Hi, this is Mike from NeuralSync. Is this Jane?
[00:06] Customer: Speaking.
[00:08] Agent: I wanted to follow up on the information you requested...
[00:12] Customer: Oh yes, I remember filling out that form.""",
        'bot-003': """[Ringing...]
[Waiting for answer...]""",
        'bot-005': """[00:02] Agent: Hello, am I speaking with Alice Brown?
[00:05] Customer: Yes, but I'm really busy right now.
[00:08] Agent: I understand, this will only take a moment...
[00:12] Customer: I've told you people before, I'm not interested.
[00:15] Agent: I apologize for the inconvenience. May I ask what concerns you have?""",
    }
    return transcripts.get(agent_id, "[No active transcript]")


# ==================== MAIN UI ====================

st.title("Live Calls")
st.caption("Click an agent to monitor their call")

agents = get_live_agents()

active_calls = [a for a in agents if a['status'] in ['talking', 'ringing']]
talking = [a for a in agents if a['status'] == 'talking']
idle = [a for a in agents if a['status'] == 'idle']

stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
with stat_col1:
    st.metric("Total Agents", len(agents))
with stat_col2:
    st.metric("Active Calls", len(active_calls))
with stat_col3:
    st.metric("Talking", len(talking))
with stat_col4:
    st.metric("Idle", len(idle))

st.markdown("---")

col_cards, col_monitor = st.columns([1, 2])

with col_cards:
    st.markdown("**Agents**")

    # CSS for left-aligned buttons
    st.markdown("""
        <style>
        [data-testid="stHorizontalBlock"] .stButton button {
            text-align: left !important;
            justify-content: flex-start !important;
        }
        </style>
    """, unsafe_allow_html=True)

    for agent in agents:
        is_selected = st.session_state.selected_agent == agent['id']

        # Color wheel equivalents of iMessage blue (#007AFF)
        # Green: #30D158, Yellow/Orange: #FF9F0A, Gray: #8E8E93
        status_color = {"talking": "#30D158", "ringing": "#FF9F0A", "idle": "#8E8E93"}.get(agent['status'], "#8E8E93")

        if agent['status'] in ['talking', 'ringing']:
            info_text = f"{agent['phone_number'] or 'Dialing...'} | {format_duration(agent['duration'])}"
        else:
            info_text = "Idle"

        # Render card with colored dot using HTML
        st.markdown(f"""
            <div style="display: flex; align-items: center; gap: 8px; padding: 2px 0;">
                <span style="color: {status_color}; font-size: 12px;">●</span>
                <span style="color: #fff; font-weight: 500;">{agent['name']}</span>
                <span style="color: rgba(255,255,255,0.5); font-size: 0.85rem;">| {info_text}</span>
            </div>
        """, unsafe_allow_html=True)

        btn_type = "primary" if is_selected else "secondary"
        if st.button(f"Select", key=f"agent_{agent['id']}", use_container_width=True, type=btn_type):
            st.session_state.selected_agent = agent['id']
            st.rerun()

with col_monitor:
    selected_id = st.session_state.selected_agent

    if selected_id:
        selected_agent = next((a for a in agents if a['id'] == selected_id), None)

        if selected_agent and selected_agent['status'] in ['talking', 'ringing']:
            detail_col1, detail_col2 = st.columns(2)

            with detail_col1:
                st.markdown(f"**Phone:** {selected_agent['phone_number'] or 'N/A'}")
                st.markdown(f"**Lead:** {selected_agent['lead_name'] or 'Unknown'}")

            with detail_col2:
                st.markdown(f"**Campaign:** {selected_agent['campaign'] or 'N/A'}")
                sentiment_text = {"positive": "Positive", "neutral": "Neutral", "negative": "Negative"}.get(selected_agent['sentiment'], "N/A")
                st.markdown(f"**Sentiment:** {sentiment_text}")

            st.markdown("---")

            st.markdown("**Live Transcript**")
            transcript = get_demo_transcript(selected_agent['id']) if is_demo_mode() else "[Live transcript would appear here]"
            st.text_area("", value=transcript, height=200, disabled=True, label_visibility="collapsed")

            st.markdown("---")

            st.markdown("**Controls**")
            btn_col1, btn_col2, btn_col3 = st.columns(3)

            with btn_col1:
                if st.button("Listen", use_container_width=True, type="primary"):
                    st.success(f"Listening to {selected_agent['name']}...")

            with btn_col2:
                if st.button("Takeover", use_container_width=True):
                    st.warning(f"Taking over from {selected_agent['name']}...")

            with btn_col3:
                if st.button("Hangup", use_container_width=True):
                    st.error(f"Hanging up {selected_agent['name']}'s call...")

st.markdown("---")
st.caption("NeuralSync - Live Call Monitoring")

# Auto-refresh every 2 seconds
time.sleep(2)
st.rerun()
