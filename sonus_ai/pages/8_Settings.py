"""
Settings Page - ringai
SignalWire Cloud configuration, API keys, and system controls.
"""

import streamlit as st
import os
import requests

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

# Tabs for settings sections
tab1, tab2, tab3 = st.tabs(["SignalWire", "API Keys", "System"])

# ==================== TAB 1: SIGNALWIRE ====================
with tab1:
    st.markdown("### SignalWire Cloud Configuration")

    # Status banner
    try:
        response = requests.get(f"{API_BASE_URL}/voice/health", timeout=2)
        if response.status_code == 200:
            health = response.json()
            if health.get("signalwire_configured"):
                st.success("SignalWire is configured and ready")
            else:
                st.warning("SignalWire credentials not configured in .env file")
        else:
            st.error("API server not responding")
    except requests.exceptions.RequestException:
        st.error(f"Cannot connect to API server at {API_BASE_URL}")

    st.info("""
    **SignalWire Cloud Telephony**

    SignalWire replaces Asterisk for all voice operations:
    - Outbound calls via REST API
    - Inbound webhooks for call events
    - WebSocket media streams for real-time audio

    **Configuration is in your `.env` file:**
    ```
    SIGNALWIRE_PROJECT_ID=your-project-id
    SIGNALWIRE_TOKEN=your-api-token
    SIGNALWIRE_SPACE=your-space-name
    MASTER_NUMBER=+1234567890
    WEBHOOK_BASE_URL=https://your-tunnel.trycloudflare.com
    ```
    """)

    st.markdown("---")
    st.markdown("#### Current Configuration")

    # Show current SignalWire settings from environment
    col1, col2 = st.columns(2)

    with col1:
        sw_space = os.getenv("SIGNALWIRE_SPACE", "Not set")
        st.markdown(
            f"""
            <div style="
                background: #1e1e1e;
                border-radius: 12px;
                border: 1px solid rgba(255,255,255,0.06);
                border-left: 3px solid #007AFF;
                padding: 1rem;
                margin-bottom: 1rem;
            ">
                <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">SignalWire Space</div>
                <div style="color: #007AFF; font-size: 1rem; font-weight: 600; margin-top: 0.25rem;">{sw_space}</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

        master_num = os.getenv("MASTER_NUMBER", "Not set")
        # Mask the number for display
        if master_num and master_num != "Not set":
            masked = (
                master_num[:5] + "****" + master_num[-2:]
                if len(master_num) > 7
                else master_num
            )
        else:
            masked = "Not set"
        st.markdown(
            f"""
            <div style="
                background: #1e1e1e;
                border-radius: 12px;
                border: 1px solid rgba(255,255,255,0.06);
                padding: 1rem;
                margin-bottom: 1rem;
            ">
                <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">Master Number (Caller ID)</div>
                <div style="color: #ffffff; font-size: 1rem; font-weight: 600; margin-top: 0.25rem;">{masked}</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

    with col2:
        webhook_url = os.getenv("WEBHOOK_BASE_URL", "Not set")
        st.markdown(
            f"""
            <div style="
                background: #1e1e1e;
                border-radius: 12px;
                border: 1px solid rgba(255,255,255,0.06);
                border-left: 3px solid #007AFF;
                padding: 1rem;
                margin-bottom: 1rem;
            ">
                <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">Webhook Base URL</div>
                <div style="color: #007AFF; font-size: 0.85rem; font-weight: 600; margin-top: 0.25rem; word-break: break-all;">{webhook_url}</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

        project_id = os.getenv("SIGNALWIRE_PROJECT_ID", "")
        project_display = project_id[:8] + "..." if project_id else "Not set"
        st.markdown(
            f"""
            <div style="
                background: #1e1e1e;
                border-radius: 12px;
                border: 1px solid rgba(255,255,255,0.06);
                padding: 1rem;
                margin-bottom: 1rem;
            ">
                <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">Project ID</div>
                <div style="color: #ffffff; font-size: 1rem; font-weight: 600; margin-top: 0.25rem;">{project_display}</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown("#### Test SignalWire Connection")

    test_col1, test_col2 = st.columns(2)

    with test_col1:
        if st.button("Test SignalWire API", use_container_width=True, type="primary"):
            try:
                from core.signalwire_manager import get_signalwire_manager

                manager = get_signalwire_manager()
                info = manager.get_account_info()
                st.success(
                    f"Connected to SignalWire!\nAccount: {info.get('friendly_name', 'Unknown')}"
                )
            except Exception as e:
                st.error(f"SignalWire connection failed: {str(e)}")

    with test_col2:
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

    st.markdown("---")
    st.markdown("#### Database Settings (Override)")

    st.caption(
        "These settings are stored in the database and can override environment variables for testing."
    )

    with st.form("signalwire_db_form"):
        test_number = st.text_input(
            "Test Destination Number",
            value=db.get_setting("test_number", ""),
            placeholder="+15551234567",
            help="Number to CALL when testing (put your cell phone here)",
        )

        submitted = st.form_submit_button("Save Settings", use_container_width=True)

        if submitted:
            if test_number:
                db.set_setting("test_number", test_number)
            st.success("Settings saved!")


# ==================== TAB 2: API KEYS ====================
with tab2:
    st.markdown("### API Keys Configuration")

    st.info("""
    **Configure your API keys for AI services:**
    - Groq API: For LLM-powered conversation intelligence
    - Deepgram API: For real-time speech-to-text transcription
    """)

    with st.form("api_keys_form"):
        st.markdown("#### Groq API")
        groq_api_key = st.text_input(
            "Groq API Key",
            value=db.get_setting("groq_api_key", ""),
            type="password",
            help="Your Groq API key for LLM services",
        )

        st.markdown("#### Deepgram API")
        deepgram_api_key = st.text_input(
            "Deepgram API Key",
            value=db.get_setting("deepgram_api_key", ""),
            type="password",
            help="Your Deepgram API key for speech-to-text",
        )

        # Submit button
        submitted = st.form_submit_button(
            "Save API Keys", type="primary", use_container_width=True
        )

        if submitted:
            # Save settings
            db.set_setting("groq_api_key", groq_api_key)
            db.set_setting("deepgram_api_key", deepgram_api_key)

            st.success("API keys saved successfully!")

            # Set environment variables (for current session)
            if groq_api_key:
                os.environ["GROQ_API_KEY"] = groq_api_key
            if deepgram_api_key:
                os.environ["DEEPGRAM_API_KEY"] = deepgram_api_key


# ==================== TAB 3: SYSTEM ====================
with tab3:
    st.markdown("### System Information")

    # System information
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
        # Get API server status
        try:
            response = requests.get(f"{API_BASE_URL}/voice/health", timeout=2)
            if response.status_code == 200:
                health = response.json()
                active = health.get("active_calls", 0)
                st.metric("Active Streams", active)
            else:
                st.metric("API Server", "Error")
        except:
            st.metric("API Server", "Offline")

    st.markdown("---")

    # Service Status
    st.markdown("#### Service Status")

    status_col1, status_col2, status_col3 = st.columns(3)

    with status_col1:
        # Check API server
        try:
            response = requests.get(f"{API_BASE_URL}/voice/health", timeout=2)
            api_status = "Running" if response.status_code == 200 else "Error"
            api_color = "#22c55e" if response.status_code == 200 else "#ef4444"
        except:
            api_status = "Offline"
            api_color = "#ef4444"

        st.markdown(
            f"""
            <div style="
                background: #1e1e1e;
                border-radius: 12px;
                border: 1px solid rgba(255,255,255,0.06);
                padding: 1rem;
            ">
                <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">API Server</div>
                <div style="color: {api_color}; font-size: 1rem; font-weight: 600; margin-top: 0.25rem;">{api_status}</div>
                <div style="color: rgba(255,255,255,0.7); font-size: 0.7rem; margin-top: 0.25rem;">{API_BASE_URL}</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

    with status_col2:
        # Check SignalWire
        try:
            from core.signalwire_manager import get_signalwire_manager

            manager = get_signalwire_manager()
            sw_status = "Connected"
            sw_color = "#22c55e"
        except:
            sw_status = "Not Configured"
            sw_color = "#eab308"

        st.markdown(
            f"""
            <div style="
                background: #1e1e1e;
                border-radius: 12px;
                border: 1px solid rgba(255,255,255,0.06);
                padding: 1rem;
            ">
                <div style="color: rgba(255,255,255,0.8); font-size: 0.8rem;">SignalWire</div>
                <div style="color: {sw_color}; font-size: 1rem; font-weight: 600; margin-top: 0.25rem;">{sw_status}</div>
                <div style="color: rgba(255,255,255,0.7); font-size: 0.7rem; margin-top: 0.25rem;">Cloud Telephony</div>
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
                <div style="color: #22c55e; font-size: 1rem; font-weight: 600; margin-top: 0.25rem;">Connected</div>
                <div style="color: rgba(255,255,255,0.7); font-size: 0.7rem; margin-top: 0.25rem;">SQLite</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # Server Controls
    st.markdown("#### Server Controls")

    ctrl_col1, ctrl_col2 = st.columns(2)

    with ctrl_col1:
        if st.button("Reboot API Server", use_container_width=True, type="primary"):
            try:
                response = requests.post(
                    f"{API_BASE_URL}/media/reboot-server", timeout=5
                )
                if response.status_code == 200:
                    st.success(
                        "Server rebooting... Please wait a few seconds and refresh the page."
                    )
                    st.balloons()
                else:
                    st.error(f"Reboot failed: {response.status_code}")
            except requests.exceptions.RequestException as e:
                # Server might have already died - that's expected
                st.success(
                    "Server rebooting... Please wait a few seconds and refresh the page."
                )

    with ctrl_col2:
        if st.button("Restart Streamlit", use_container_width=True):
            st.warning(
                "This will restart the Streamlit app. You'll need to refresh the page."
            )
            import subprocess
            import sys

            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "streamlit",
                    "run",
                    "main.py",
                    "--server.port",
                    "8501",
                    "--server.headless",
                    "true",
                ]
            )
            st.info("Streamlit restart initiated. Refresh the page in a few seconds.")

    st.markdown("---")

    # Database management
    st.markdown("#### Database Management")

    db_col1, db_col2 = st.columns(2)

    with db_col1:
        if st.button("Backup Database", use_container_width=True):
            try:
                import shutil
                from datetime import datetime

                db_path = db.DB_PATH
                backup_dir = db_path.parent / "backups"
                backup_dir.mkdir(exist_ok=True)

                backup_name = (
                    f"sonus_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                )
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

            if st.button("CONFIRM DELETE", use_container_width=True, type="secondary"):
                try:
                    with db.get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM call_history")
                        deleted_count = cursor.rowcount

                    st.success(f"Deleted {deleted_count} call history records")
                except Exception as e:
                    st.error(f"Failed to clear history: {str(e)}")

    st.markdown("---")

    # Version info
    st.markdown("#### About")
    st.caption("ringai v2.0.0 - SignalWire Edition")
    st.caption("AI-Powered Voice Automation Platform")
    st.caption("Asterisk removed - 100% Cloud Telephony")

# Footer
st.markdown("---")
st.caption("ringai - System Settings | SignalWire Cloud")
