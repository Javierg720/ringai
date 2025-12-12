"""
Settings Page - Sonus AI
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
            background: #ffffff;
            border-radius: 12px;
            border: 1px solid rgba(0,0,0,0.08);
            padding: 1rem;
        ">
            <div style="color: #1d1d1f; font-size: 0.8rem;">API Server</div>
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
            background: #ffffff;
            border-radius: 12px;
            border: 1px solid rgba(0,0,0,0.08);
            padding: 1rem;
        ">
            <div style="color: #1d1d1f; font-size: 0.8rem;">SignalWire</div>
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
            background: #ffffff;
            border-radius: 12px;
            border: 1px solid rgba(0,0,0,0.08);
            padding: 1rem;
        ">
            <div style="color: #1d1d1f; font-size: 0.8rem;">Database</div>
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

# ==================== DIALER SETTINGS ====================
st.markdown("### Dialer Settings")

# Get current dialer settings
try:
    dialer_response = requests.get(f"{API_BASE_URL}/dialer/settings", timeout=5)
    if dialer_response.status_code == 200:
        dialer_settings = dialer_response.json()
        current_max_bots = dialer_settings.get("max_bots", 20)
        current_ratio = dialer_settings.get("ratio", 2.0)
    else:
        current_max_bots = 20
        current_ratio = 2.0
except:
    current_max_bots = 20
    current_ratio = 2.0

dialer_col1, dialer_col2 = st.columns(2)

with dialer_col1:
    new_max_bots = st.number_input(
        "Max Concurrent Calls",
        min_value=1,
        max_value=200,
        value=current_max_bots,
        help="Maximum number of simultaneous calls the dialer can make",
    )

    if st.button("Update Max Calls", use_container_width=True):
        try:
            response = requests.post(
                f"{API_BASE_URL}/dialer/settings?max_bots={new_max_bots}", timeout=5
            )
            if response.status_code == 200:
                st.success(f"Max concurrent calls set to {new_max_bots}")
            else:
                st.error(f"Failed to update: {response.text}")
        except Exception as e:
            st.error(f"Failed to update: {str(e)}")

with dialer_col2:
    new_ratio = st.number_input(
        "Dial Ratio",
        min_value=1.0,
        max_value=5.0,
        value=float(current_ratio),
        step=0.1,
        help="How many leads to dial per available agent (e.g., 2.0 = dial 2 leads for every 1 agent)",
    )

    if st.button("Update Ratio", use_container_width=True):
        try:
            response = requests.post(
                f"{API_BASE_URL}/dialer/settings?ratio={new_ratio}", timeout=5
            )
            if response.status_code == 200:
                st.success(f"Dial ratio set to {new_ratio}")
            else:
                st.error(f"Failed to update: {response.text}")
        except Exception as e:
            st.error(f"Failed to update: {str(e)}")

st.markdown("---")

# ==================== SERVER CONTROLS ====================
st.markdown("### Server Controls")

ctrl_col1, ctrl_col2 = st.columns(2)

with ctrl_col1:
    if st.button(
        "Test SignalWire Connection", use_container_width=True, type="primary"
    ):
        try:
            import asyncio
            from core.signalwire_manager import get_signalwire_manager

            manager = get_signalwire_manager()
            # Run async function synchronously
            loop = asyncio.new_event_loop()
            info = loop.run_until_complete(manager.get_account_info())
            loop.close()
            st.success(
                f"Connected to SignalWire!\nAccount: {info.get('friendly_name', 'Unknown')}"
            )
        except Exception as e:
            st.error(f"SignalWire connection failed: {str(e)}")

with ctrl_col2:
    if st.button("List Active Calls", use_container_width=True):
        try:
            import asyncio
            from core.signalwire_manager import get_signalwire_manager

            manager = get_signalwire_manager()
            # Run async function synchronously
            loop = asyncio.new_event_loop()
            calls = loop.run_until_complete(manager.list_active_calls())
            loop.close()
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
st.caption("Sonus AI v2.0.0 - SignalWire Edition")
st.caption("AI-Powered Voice Automation Platform")

# Footer
st.markdown("---")
st.caption("Sonus AI - System Settings")
