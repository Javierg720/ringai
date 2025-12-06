"""
Settings Page - ringai
System controls and status monitoring.
"""

import streamlit as st
import os
import requests
import subprocess

from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar

# API URL - use environment variable or default
API_BASE_URL = os.getenv("API_BASE_URL", "https://dialer.ringai.us")

# Apply iOS 18.2 dark mode styling
apply_ios_styling()
render_sidebar("Settings")

# Page configuration
st.title("Settings")

# Initialize database
db = get_db()

# ==================== SYSTEM STATUS ====================
st.markdown("### System Status")

# Service Status
status_col1, status_col2, status_col3 = st.columns(3)

with status_col1:
    # Check API server
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        if response.status_code == 200:
            health = response.json()
            api_status = "Running"
            api_color = "#22c55e"
            active_calls = health.get("active_calls", 0)
        else:
            api_status = "Error"
            api_color = "#ef4444"
            active_calls = 0
    except:
        api_status = "Offline"
        api_color = "#ef4444"
        active_calls = 0

    st.markdown(
        f"""
        <div style="
            background: #1e1e1e;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.06);
            padding: 1rem;
        ">
            <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">API Server</div>
            <div style="color: {api_color}; font-size: 1.2rem; font-weight: 600; margin-top: 0.25rem;">{api_status}</div>
            <div style="color: rgba(255,255,255,0.5); font-size: 0.7rem; margin-top: 0.25rem;">Active Calls: {active_calls}</div>
        </div>
    """,
        unsafe_allow_html=True,
    )

with status_col2:
    # Check SignalWire
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        if response.status_code == 200:
            health = response.json()
            if health.get("signalwire_configured"):
                sw_status = "Connected"
                sw_color = "#22c55e"
            else:
                sw_status = "Not Configured"
                sw_color = "#eab308"
        else:
            sw_status = "Unknown"
            sw_color = "#eab308"
    except:
        sw_status = "Unknown"
        sw_color = "#6b7280"

    st.markdown(
        f"""
        <div style="
            background: #1e1e1e;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.06);
            padding: 1rem;
        ">
            <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">SignalWire</div>
            <div style="color: {sw_color}; font-size: 1.2rem; font-weight: 600; margin-top: 0.25rem;">{sw_status}</div>
            <div style="color: rgba(255,255,255,0.5); font-size: 0.7rem; margin-top: 0.25rem;">Cloud Telephony</div>
        </div>
    """,
        unsafe_allow_html=True,
    )

with status_col3:
    st.markdown(
        """
        <div style="
            background: #1e1e1e;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.06);
            padding: 1rem;
        ">
            <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">Database</div>
            <div style="color: #22c55e; font-size: 1.2rem; font-weight: 600; margin-top: 0.25rem;">Connected</div>
            <div style="color: rgba(255,255,255,0.5); font-size: 0.7rem; margin-top: 0.25rem;">SQLite</div>
        </div>
    """,
        unsafe_allow_html=True,
    )

st.markdown("---")

# ==================== SYSTEM INFO ====================
st.markdown("### System Information")

info_col1, info_col2, info_col3 = st.columns(3)

with info_col1:
    # Get system uptime
    try:
        with open("/proc/uptime", "r") as f:
            uptime_seconds = float(f.readline().split()[0])
            uptime_hours = int(uptime_seconds // 3600)
            st.metric("System Uptime", f"{uptime_hours}h")
    except:
        st.metric("System Uptime", "N/A")

with info_col2:
    # Get total calls from database
    total_calls = len(db.get_call_history(limit=10000))
    st.metric("Total Calls", total_calls)

with info_col3:
    # Get total leads
    try:
        leads = db.get_all_leads()
        st.metric("Total Leads", len(leads))
    except:
        st.metric("Total Leads", "N/A")

st.markdown("---")

# ==================== TEST SETTINGS ====================
st.markdown("### Test Settings")

with st.form("test_settings_form"):
    test_number = st.text_input(
        "Test Destination Number",
        value=db.get_setting("test_number", ""),
        placeholder="+15551234567",
        help="Number to call when testing (your cell phone)",
    )

    submitted = st.form_submit_button("Save", use_container_width=True)

    if submitted:
        if test_number:
            db.set_setting("test_number", test_number)
        st.success("Settings saved!")

st.markdown("---")

# ==================== SERVER CONTROLS ====================
st.markdown("### Server Controls")

ctrl_col1, ctrl_col2 = st.columns(2)

with ctrl_col1:
    if st.button(
        "Test SignalWire Connection", use_container_width=True, type="primary"
    ):
        try:
            from core.signalwire_manager import get_signalwire_manager

            manager = get_signalwire_manager()
            info = manager.get_account_info()
            st.success(
                f"Connected to SignalWire!\nAccount: {info.get('friendly_name', 'Unknown')}"
            )
        except Exception as e:
            st.error(f"SignalWire connection failed: {str(e)}")

with ctrl_col2:
    if st.button("List Active Calls", use_container_width=True):
        try:
            from core.signalwire_manager import get_signalwire_manager

            manager = get_signalwire_manager()
            calls = manager.list_active_calls()
            if calls:
                st.success(f"Found {len(calls)} active call(s)")
                for sid in calls:
                    st.code(sid)
            else:
                st.info("No active calls")
        except Exception as e:
            st.error(f"Failed to list calls: {str(e)}")

# Restart API Server button
st.markdown("#### Server Management")
restart_col1, restart_col2 = st.columns(2)

with restart_col1:
    if st.button("Restart API Server", use_container_width=True, type="secondary"):
        try:
            # Kill existing API server and restart it
            result = subprocess.run(
                [
                    "bash",
                    "-c",
                    "pkill -f 'uvicorn api.server' ; cd /opt/dialer && source venv/bin/activate && nohup python -m uvicorn api.server:app --host 0.0.0.0 --port 8082 > /tmp/dialer.log 2>&1 &",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            st.success(
                "API Server restart initiated! Please wait 5-10 seconds for it to come back online."
            )
            st.info("Check the API Server status above to confirm it's running.")
        except subprocess.TimeoutExpired:
            st.warning(
                "Restart command sent (timeout waiting for response - this is normal)"
            )
        except Exception as e:
            st.error(f"Failed to restart API server: {str(e)}")

with restart_col2:
    if st.button("View API Logs", use_container_width=True):
        try:
            result = subprocess.run(
                ["tail", "-50", "/tmp/dialer.log"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.stdout:
                st.code(result.stdout, language="text")
            else:
                st.info("No logs available or log file is empty")
        except Exception as e:
            st.error(f"Failed to read logs: {str(e)}")

st.markdown("---")

# ==================== DATABASE MANAGEMENT ====================
st.markdown("### Database Management")

db_col1, db_col2 = st.columns(2)

with db_col1:
    if st.button("Backup Database", use_container_width=True):
        try:
            import shutil
            from datetime import datetime

            db_path = db.DB_PATH
            backup_dir = db_path.parent / "backups"
            backup_dir.mkdir(exist_ok=True)

            backup_name = f"sonus_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            backup_path = backup_dir / backup_name

            shutil.copy2(db_path, backup_path)

            st.success(f"Database backed up to: {backup_path}")

            # Offer download
            with open(backup_path, "rb") as f:
                st.download_button(
                    label="Download Backup",
                    data=f.read(),
                    file_name=backup_name,
                    mime="application/x-sqlite3",
                    use_container_width=True,
                )
        except Exception as e:
            st.error(f"Backup failed: {str(e)}")

with db_col2:
    if st.button("Clear Call History", use_container_width=True):
        st.warning("This will delete ALL call history records!")

st.markdown("---")

# Version info
st.markdown("#### About")
st.caption("ringai v2.0.0 - SignalWire Edition")
st.caption("AI-Powered Voice Automation Platform")

# Footer
st.markdown("---")
st.caption("ringai - System Settings")
