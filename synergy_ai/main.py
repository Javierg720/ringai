"""
NeuralSync - Streamlit Entry Point
Main application file with navigation and persistent WebPhone bar.

Run with: streamlit run main.py
"""

import streamlit as st
from pathlib import Path

# Import utility modules
from utils.storage import init_db, get_db
from utils.styling import apply_ios_styling, render_sidebar
from core.webphone import get_webphone_html


# ==================== PAGE CONFIGURATION ====================

st.set_page_config(
    page_title="NeuralSync",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================== INITIALIZATION ====================

apply_ios_styling()
init_db()
render_sidebar("Home")


# ==================== MAIN CONTENT AREA ====================

st.title("NeuralSync")
st.markdown("AI-Powered Voice Automation Platform")
st.markdown("---")

# Overview cards
col1, col2, col3, col4 = st.columns(4)

db = get_db()

with col1:
    campaigns = db.get_all_campaigns()
    active_campaigns = [c for c in campaigns if c.get('status') == 'active']
    st.metric(
        label="Active Campaigns",
        value=len(active_campaigns),
        delta=f"{len(campaigns)} total"
    )

with col2:
    leads = db.get_all_leads()
    new_leads = [l for l in leads if l.get('status') == 'new']
    st.metric(
        label="Total Leads",
        value=len(leads),
        delta=f"{len(new_leads)} new"
    )

with col3:
    agents = db.get_all_agents()
    st.metric(
        label="AI Agents",
        value=len(agents),
        delta="Ready"
    )

with col4:
    call_history = db.get_call_history(limit=1000)
    answered_calls = [c for c in call_history if c.get('disposition') == 'answered']
    answer_rate = int((len(answered_calls) / len(call_history)) * 100) if call_history else 0
    st.metric(
        label="Total Calls",
        value=len(call_history),
        delta=f"{answer_rate}% answered"
    )

st.markdown("<br>", unsafe_allow_html=True)

# Quick Actions
st.markdown("### Quick Actions")

col_a, col_b, col_c = st.columns(3)

with col_a:
    if st.button("Start New Campaign", use_container_width=True, type="primary"):
        if (Path(__file__).parent / "pages/2_Campaigns.py").exists():
            st.switch_page("pages/2_Campaigns.py")

with col_b:
    if st.button("Import Leads", use_container_width=True):
        if (Path(__file__).parent / "pages/3_Leads.py").exists():
            st.switch_page("pages/3_Leads.py")

with col_c:
    if st.button("View Dashboard", use_container_width=True):
        if (Path(__file__).parent / "pages/1_Dashboard.py").exists():
            st.switch_page("pages/1_Dashboard.py")

st.markdown("<br>", unsafe_allow_html=True)

# Recent Activity
st.markdown("### Recent Activity")

recent_calls = db.get_call_history(limit=10)

if recent_calls:
    import pandas as pd
    call_data = []
    for call in recent_calls:
        call_data.append({
            "Phone": call.get('phone', 'Unknown'),
            "Duration": f"{call.get('duration', 0)}s",
            "Disposition": call.get('disposition', 'unknown').title(),
            "Time": call.get('created_at', 'Unknown')
        })
    df = pd.DataFrame(call_data)
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    st.info("No recent call activity. Start a campaign to begin making calls.")

st.markdown("<br>", unsafe_allow_html=True)

# System Status
st.markdown("### System Status")

col_sys1, col_sys2, col_sys3 = st.columns(3)

with col_sys1:
    st.markdown("""
        <div style='padding: 1rem; background: #1e1e1e; border-radius: 12px; border: 1px solid rgba(255,255,255,0.06);'>
            <div style='font-size: 0.75rem; color: rgba(255,255,255,0.4);'>Database</div>
            <div style='font-size: 1rem; color: #22c55e; font-weight: 600; margin-top: 0.25rem;'>Connected</div>
        </div>
    """, unsafe_allow_html=True)

with col_sys2:
    status_color = "#22c55e" if active_campaigns else "#666666"
    status_text = "Running" if active_campaigns else "Idle"
    st.markdown(f"""
        <div style='padding: 1rem; background: #1e1e1e; border-radius: 12px; border: 1px solid rgba(255,255,255,0.06);'>
            <div style='font-size: 0.75rem; color: rgba(255,255,255,0.4);'>Campaigns</div>
            <div style='font-size: 1rem; color: {status_color}; font-weight: 600; margin-top: 0.25rem;'>{status_text}</div>
        </div>
    """, unsafe_allow_html=True)

with col_sys3:
    st.markdown("""
        <div style='padding: 1rem; background: #1e1e1e; border-radius: 12px; border: 1px solid rgba(255,255,255,0.06);'>
            <div style='font-size: 0.75rem; color: rgba(255,255,255,0.4);'>WebPhone</div>
            <div style='font-size: 1rem; color: #22c55e; font-weight: 600; margin-top: 0.25rem;'>Ready</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("<br>" * 4, unsafe_allow_html=True)


# ==================== PERSISTENT WEBPHONE BAR ====================

ws_url = db.get_setting("webphone_ws_url", "wss://localhost:8089/ws")
extension = db.get_setting("webphone_extension", "1000")
password = db.get_setting("webphone_password", "changeme")
display_name = db.get_setting("webphone_display_name", f"Agent {extension}")

webphone_html = get_webphone_html(
    ws_url=ws_url,
    extension=extension,
    password=password,
    display_name=display_name,
    enable_listen=True,
    enable_whisper=True,
    enable_takeover=True
)

st.components.v1.html(webphone_html, height=84, scrolling=False)
