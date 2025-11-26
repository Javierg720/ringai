"""
Settings Page - NeuralSync
API key configuration and system controls only.
AMI/Asterisk settings are hardcoded in the core modules.
"""

import streamlit as st
import os

from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar

# Apply iOS 18.2 dark mode styling
apply_ios_styling()
render_sidebar("Settings")

# Page configuration
st.title("Settings")

# Initialize database
db = get_db()

# Tabs for settings sections
tab1, tab2, tab3 = st.tabs(["API Keys", "System", "Demo Mode"])

# ==================== TAB 1: API KEYS ====================
with tab1:
    st.markdown("### API Keys Configuration")

    st.info("""
    **Configure your API keys for external services:**
    - Groq API: For LLM-powered conversation intelligence
    - Deepgram API: For real-time speech-to-text transcription
    """)

    with st.form("api_keys_form"):
        st.markdown("#### Groq API")
        groq_api_key = st.text_input(
            "Groq API Key",
            value=db.get_setting("groq_api_key", ""),
            type="password",
            help="Your Groq API key for LLM services"
        )

        st.markdown("#### Deepgram API")
        deepgram_api_key = st.text_input(
            "Deepgram API Key",
            value=db.get_setting("deepgram_api_key", ""),
            type="password",
            help="Your Deepgram API key for speech-to-text"
        )

        # Submit button
        submitted = st.form_submit_button("Save API Keys", type="primary", use_container_width=True)

        if submitted:
            # Save settings
            db.set_setting("groq_api_key", groq_api_key)
            db.set_setting("deepgram_api_key", deepgram_api_key)

            st.success("API keys saved successfully!")

            # Set environment variables (for current session)
            if groq_api_key:
                os.environ['GROQ_API_KEY'] = groq_api_key
            if deepgram_api_key:
                os.environ['DEEPGRAM_API_KEY'] = deepgram_api_key

# ==================== TAB 2: SYSTEM ====================
with tab2:
    st.markdown("### System Information")

    # System information
    info_col1, info_col2, info_col3 = st.columns(3)

    with info_col1:
        # Get system uptime
        try:
            with open('/proc/uptime', 'r') as f:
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
        # Get total campaigns
        total_campaigns = len(db.get_all_campaigns())
        st.metric("Total Campaigns", total_campaigns)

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

                backup_name = f"neuralsync_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                backup_path = backup_dir / backup_name

                shutil.copy2(db_path, backup_path)

                st.success(f"Database backed up to: {backup_path}")

                # Offer download
                with open(backup_path, 'rb') as f:
                    st.download_button(
                        label="Download Backup",
                        data=f.read(),
                        file_name=backup_name,
                        mime="application/x-sqlite3",
                        use_container_width=True
                    )
            except Exception as e:
                st.error(f"Backup failed: {str(e)}")

    with db_col2:
        if st.button("Clear Call History", use_container_width=True):
            st.warning("This will delete ALL call history records!")

            if st.button("CONFIRM DELETE", use_container_width=True):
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
    st.caption("NeuralSync v1.0.0")
    st.caption("AI-Powered Voice Automation Platform")

# ==================== TAB 3: DEMO MODE ====================
with tab3:
    st.markdown("### Demo Mode")

    st.info("""
    **Demo Mode** displays simulated data throughout the application for demonstration purposes.
    Turn this off to only see real data from your connected systems.
    """)

    demo_mode = st.toggle(
        "Show Demo Data",
        value=st.session_state.get('demo_mode', True),
        help="Toggle to show/hide simulated demo data"
    )
    st.session_state.demo_mode = demo_mode

    if demo_mode:
        st.success("Demo mode is ON - Showing simulated data")
    else:
        st.warning("Demo mode is OFF - Showing live data only")

# Footer
st.markdown("---")
st.caption("NeuralSync - System Settings")
