"""
Sonus AI - Campaigns Management Page
Manage dialing campaigns with bot assignment, lead selection, and real-time statistics.
Features iOS 18.2 styling with translucent cards and blur effects.
Now with real-time auto-refresh for campaign stats.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional
import asyncio
import time
import requests
import os
import logging
import json
import streamlit.components.v1 as components

# Configure logging for detailed error tracking
logger = logging.getLogger(__name__)


# ==================== ERROR HANDLING UTILITIES ====================


def get_error_details(error: Exception, context: str) -> tuple:
    """
    Parse error and return user-friendly message with error code.

    Returns:
        tuple: (user_message, error_code)
    """
    error_str = str(error).lower()
    error_type = type(error).__name__

    # Connection errors
    if "connection" in error_str or "refused" in error_str:
        return (
            "Cannot connect to the dialer service. Please check if the service is running.",
            "ERR_CONN_001",
        )
    if "timeout" in error_str:
        return (
            "The request timed out. The service may be overloaded or unresponsive.",
            "ERR_TIMEOUT_001",
        )

    # Database errors
    if "unique constraint" in error_str or "duplicate" in error_str:
        return (
            "A campaign with this name already exists. Please choose a different name.",
            "ERR_DB_DUP_001",
        )
    if "foreign key" in error_str:
        return (
            "Referenced data not found. The agent or leads may have been deleted.",
            "ERR_DB_FK_001",
        )
    if "database" in error_str or "sqlite" in error_str:
        return (
            "Database error occurred. Please try again or contact support.",
            "ERR_DB_001",
        )

    # API errors
    if "404" in error_str or "not found" in error_str:
        return (
            "The requested campaign was not found. It may have been deleted.",
            "ERR_API_404",
        )
    if "401" in error_str or "403" in error_str or "unauthorized" in error_str:
        return (
            "Authorization failed. Please check your permissions.",
            "ERR_API_AUTH_001",
        )
    if "500" in error_str or "internal server" in error_str:
        return ("Server error occurred. Please try again later.", "ERR_API_500")

    # Generic fallback
    return (
        f"An unexpected error occurred during {context}. Please try again.",
        f"ERR_GEN_{error_type.upper()[:8]}",
    )


def show_error(error: Exception, context: str, show_suggestion: bool = True):
    """Display user-friendly error with logging."""
    user_msg, error_code = get_error_details(error, context)

    # Log detailed error for debugging
    logger.error(f"[{error_code}] {context}: {type(error).__name__}: {error}")

    # Show user-friendly message
    error_display = f"{user_msg}\n\n`Error code: {error_code}`"

    if show_suggestion:
        suggestions = {
            "ERR_CONN_001": "Try refreshing the page or check your network connection.",
            "ERR_TIMEOUT_001": "Wait a moment and try again. If the issue persists, contact support.",
            "ERR_DB_DUP_001": "Use a unique campaign name.",
            "ERR_DB_001": "Refresh the page. If the issue persists, restart the application.",
            "ERR_API_404": "Refresh the page to see the current campaigns.",
        }
        if error_code in suggestions:
            error_display += f"\n\n**Suggestion:** {suggestions[error_code]}"

    st.error(error_display)


def show_api_error(result: dict, action: str):
    """Display API error with context."""
    error_msg = result.get("error", "Unknown error")
    error_str = str(error_msg).lower()

    # Parse common API errors
    if "connection" in error_str or "refused" in error_str:
        user_msg = f"Cannot {action}: Dialer service is not running"
        error_code = "ERR_DIALER_CONN"
        suggestion = "Ensure the dialer API server is started (port 8080)."
    elif "timeout" in error_str:
        user_msg = f"Cannot {action}: Request timed out"
        error_code = "ERR_DIALER_TIMEOUT"
        suggestion = "The dialer may be processing too many requests. Try again."
    elif "no leads" in error_str or "empty" in error_str:
        user_msg = f"Cannot {action}: No leads available"
        error_code = "ERR_NO_LEADS"
        suggestion = "Add leads to this campaign before starting."
    elif "already running" in error_str:
        user_msg = "Campaign is already running"
        error_code = "ERR_ALREADY_RUNNING"
        suggestion = "Pause the campaign first if you want to restart."
    elif "not found" in error_str or "404" in error_str:
        user_msg = "Campaign not found in dialer"
        error_code = "ERR_CAMPAIGN_404"
        suggestion = "The campaign may need to be registered with the dialer."
    else:
        user_msg = f"Cannot {action}: {error_msg}"
        error_code = "ERR_DIALER_GEN"
        suggestion = "Check the dialer logs for more details."

    logger.error(f"[{error_code}] API error during {action}: {error_msg}")
    st.error(
        f"{user_msg}\n\n`Error code: {error_code}`\n\n**Suggestion:** {suggestion}"
    )


# Import utilities
from utils.storage import get_db
from utils.styling import (
    apply_ios_styling,
    get_status_badge,
    get_status_dot,
    render_sidebar,
)

# API URL for dialer control
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8080")

# Cache TTL in seconds
CACHE_TTL = 5


# ==================== CACHED DATA FUNCTIONS ====================


@st.cache_data(ttl=CACHE_TTL)
def get_cached_campaigns() -> List[Dict]:
    """Get all campaigns with caching."""
    db = get_db()
    return db.get_all_campaigns()


@st.cache_data(ttl=CACHE_TTL)
def get_cached_campaign_leads_count(campaign_id: int) -> int:
    """Get count of leads assigned to a campaign (cached)."""
    db = get_db()
    leads = db.get_all_leads(campaign_id=campaign_id)
    return len(leads)


@st.cache_data(ttl=CACHE_TTL)
def get_cached_campaign_leads_called(campaign_id: int) -> int:
    """Get count of unique leads that have been called for a campaign (cached)."""
    db = get_db()
    return db.get_leads_called_count(campaign_id)


@st.cache_data(ttl=CACHE_TTL)
def get_cached_campaign_call_stats(campaign_id: int) -> Dict:
    """Get campaign call statistics (cached)."""
    db = get_db()
    return db.get_campaign_call_stats(campaign_id)


@st.cache_data(ttl=CACHE_TTL)
def get_cached_agents() -> List[Dict]:
    """Get all agents with caching."""
    db = get_db()
    return db.get_all_agents()


@st.cache_data(ttl=CACHE_TTL)
def get_cached_agent(agent_id: int) -> Optional[Dict]:
    """Get agent by ID (cached)."""
    db = get_db()
    return db.get_agent(agent_id)


@st.cache_data(ttl=CACHE_TTL)
def get_cached_unassigned_leads() -> List[Dict]:
    """Get unassigned leads with caching."""
    db = get_db()
    return db.get_all_leads(campaign_id=None)


def clear_campaign_caches():
    """Clear all campaign-related caches."""
    get_cached_campaigns.clear()
    get_cached_campaign_leads_count.clear()
    get_cached_campaign_leads_called.clear()
    get_cached_campaign_call_stats.clear()
    get_cached_agents.clear()
    get_cached_agent.clear()
    get_cached_unassigned_leads.clear()


# Apply iOS styling and render sidebar
apply_ios_styling()
render_sidebar("Campaigns")

# Add page-specific mobile responsive CSS
st.markdown(
    """
    <style>
    /* ==================== CAMPAIGNS PAGE MOBILE STYLES ==================== */
    
    @media screen and (max-width: 767px) {
        /* Campaign cards - stack vertically */
        .campaign-card {
            padding: 1rem !important;
            margin-bottom: 1rem !important;
        }
        
        /* Hide non-essential columns on mobile */
        .hide-mobile-col {
            display: none !important;
        }
        
        /* Metric cards - 2 per row on mobile */
        [data-testid="stMetric"] {
            background: #ffffff;
            border-radius: 12px;
            padding: 0.75rem !important;
            margin-bottom: 0.5rem;
            border: 1px solid rgba(0,0,0,0.08);
        }
        
        /* Stats grid - show 3 metrics per row */
        .stats-grid {
            display: grid !important;
            grid-template-columns: repeat(3, 1fr) !important;
            gap: 0.5rem !important;
        }
        
        /* Bulk actions - stack buttons */
        .bulk-actions-container {
            display: flex !important;
            flex-direction: column !important;
            gap: 0.5rem !important;
        }
        
        /* Empty state card */
        .empty-state-card {
            padding: 2rem 1rem !important;
        }
        
        .empty-state-card .icon {
            font-size: 2rem !important;
        }
        
        /* Campaign control buttons - full width on mobile */
        .campaign-controls .stButton > button {
            width: 100% !important;
            margin-bottom: 0.5rem !important;
        }
        
        /* Form labels */
        .stForm label {
            font-size: 14px !important;
        }
        
        /* Slider thumb - bigger for touch */
        .stSlider [data-baseweb="slider"] > div > div {
            height: 24px !important;
            width: 24px !important;
        }
        
        /* Section dividers */
        hr {
            margin: 1rem 0 !important;
        }
        
        /* Page title */
        h1 {
            font-size: 1.5rem !important;
            margin-bottom: 0.5rem !important;
        }
        
        /* Page description */
        .page-description {
            font-size: 14px !important;
            line-height: 1.4 !important;
        }
        
        /* Expander headers */
        [data-testid="stExpander"] summary {
            font-size: 14px !important;
        }
    }
    
    /* Tablet adjustments */
    @media screen and (min-width: 768px) and (max-width: 1024px) {
        /* Stats - 3 per row */
        .stats-grid {
            display: grid !important;
            grid-template-columns: repeat(3, 1fr) !important;
            gap: 1rem !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Initialize session state for auto-refresh
if "auto_refresh_enabled" not in st.session_state:
    st.session_state.auto_refresh_enabled = True
if "last_updated" not in st.session_state:
    st.session_state.last_updated = datetime.now()
if "dialer_status_cache" not in st.session_state:
    st.session_state.dialer_status_cache = {}


def get_auto_refresh_js(api_url: str, interval_ms: int = 5000) -> str:
    """
    Generate JavaScript for auto-refresh polling of dialer status.
    Updates the dialer status display without full page reload.
    """
    return f"""
    <script>
    (function() {{
        // Prevent multiple intervals
        if (window.dialerPollInterval) {{
            clearInterval(window.dialerPollInterval);
        }}
        
        const API_URL = "{api_url}/dialer/status";
        const INTERVAL_MS = {interval_ms};
        let lastStatus = null;
        let consecutiveErrors = 0;
        const MAX_ERRORS = 3;
        
        // Update the live status display
        function updateStatusDisplay(data) {{
            const statusEl = document.getElementById('dialer-live-status');
            if (statusEl && data) {{
                const activeBots = data.active_bots || 0;
                const maxBots = data.max_bots || 20;
                const leadsInProgress = data.leads_in_progress || 0;
                const campaignCount = Object.keys(data.campaigns || {{}}).length;
                
                statusEl.innerHTML = `
                    <div style="display: flex; gap: 20px; flex-wrap: wrap; padding: 8px 0;">
                        <div style="background: rgba(0,122,255,0.1); padding: 10px 16px; border-radius: 10px; min-width: 100px;">
                            <div style="color: #6e6e73; font-size: 0.75rem; margin-bottom: 4px;">Active Bots</div>
                            <div style="color: #007AFF; font-size: 1.5rem; font-weight: 600;">${{activeBots}}</div>
                        </div>
                        <div style="background: rgba(48,209,88,0.1); padding: 10px 16px; border-radius: 10px; min-width: 100px;">
                            <div style="color: #6e6e73; font-size: 0.75rem; margin-bottom: 4px;">Max Bots</div>
                            <div style="color: #30D158; font-size: 1.5rem; font-weight: 600;">${{maxBots}}</div>
                        </div>
                        <div style="background: rgba(255,159,10,0.1); padding: 10px 16px; border-radius: 10px; min-width: 100px;">
                            <div style="color: #6e6e73; font-size: 0.75rem; margin-bottom: 4px;">In Progress</div>
                            <div style="color: #FF9F0A; font-size: 1.5rem; font-weight: 600;">${{leadsInProgress}}</div>
                        </div>
                        <div style="background: rgba(175,82,222,0.1); padding: 10px 16px; border-radius: 10px; min-width: 100px;">
                            <div style="color: #6e6e73; font-size: 0.75rem; margin-bottom: 4px;">Campaigns</div>
                            <div style="color: #AF52DE; font-size: 1.5rem; font-weight: 600;">${{campaignCount}}</div>
                        </div>
                    </div>
                `;
            }}
            
            // Update timestamp
            const timestampEl = document.getElementById('last-updated-timestamp');
            if (timestampEl) {{
                const now = new Date();
                timestampEl.textContent = now.toLocaleTimeString();
            }}
            
            consecutiveErrors = 0;
        }}
        
        // Check if auto-refresh is enabled
        function isAutoRefreshEnabled() {{
            const toggle = document.getElementById('auto-refresh-status');
            return toggle && toggle.dataset.enabled === 'true';
        }}
        
        // Fetch dialer status
        async function fetchDialerStatus() {{
            if (!isAutoRefreshEnabled()) return;
            
            try {{
                const response = await fetch(API_URL, {{
                    method: 'GET',
                    headers: {{ 'Accept': 'application/json' }}
                }});
                
                if (response.ok) {{
                    const data = await response.json();
                    lastStatus = data;
                    updateStatusDisplay(data);
                    
                    // Cache in sessionStorage
                    sessionStorage.setItem('dialer_status_cache', JSON.stringify(data));
                    sessionStorage.setItem('dialer_status_timestamp', new Date().toISOString());
                }}
            }} catch (error) {{
                consecutiveErrors++;
                console.log('Dialer poll error:', error.message);
                
                if (consecutiveErrors >= MAX_ERRORS) {{
                    const statusEl = document.getElementById('dialer-live-status');
                    if (statusEl) {{
                        statusEl.innerHTML = `
                            <div style="color: #8E8E93; font-style: italic; padding: 12px 0;">
                                Dialer service unavailable - using cached stats
                            </div>
                        `;
                    }}
                }}
            }}
        }}
        
        // Start polling
        window.dialerPollInterval = setInterval(fetchDialerStatus, INTERVAL_MS);
        
        // Initial fetch after short delay
        setTimeout(fetchDialerStatus, 500);
    }})();
    </script>
    """


def render_auto_refresh_controls():
    """Render the auto-refresh toggle and last updated timestamp."""
    col1, col2, col3 = st.columns([1, 2, 1])

    with col1:
        # Auto-refresh toggle
        auto_refresh = st.toggle(
            "Auto-refresh",
            value=st.session_state.auto_refresh_enabled,
            key="auto_refresh_toggle",
            help="Automatically refresh dialer stats every 5 seconds",
        )

        if auto_refresh != st.session_state.auto_refresh_enabled:
            st.session_state.auto_refresh_enabled = auto_refresh
            st.session_state.last_updated = datetime.now()

    with col2:
        # Status indicator with data attribute for JS
        status_color = "#30D158" if st.session_state.auto_refresh_enabled else "#8E8E93"
        status_text = "ON" if st.session_state.auto_refresh_enabled else "OFF"
        animation = (
            "pulse 2s infinite" if st.session_state.auto_refresh_enabled else "none"
        )

        st.markdown(
            f"""
            <div id="auto-refresh-status" data-enabled="{str(st.session_state.auto_refresh_enabled).lower()}" 
                 style="display: flex; align-items: center; gap: 8px; padding: 8px 0;">
                <span style="display: inline-block; width: 10px; height: 10px; 
                             background: {status_color}; border-radius: 50%; 
                             box-shadow: 0 0 8px {status_color};
                             animation: {animation};"></span>
                <span style="color: #1d1d1f; font-size: 0.9rem; font-weight: 500;">
                    Auto-refresh: {status_text}
                </span>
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

    with col3:
        # Last updated timestamp
        st.session_state.last_updated = datetime.now()
        timestamp_str = st.session_state.last_updated.strftime("%H:%M:%S")

        st.markdown(
            f"""
            <div style="text-align: right; padding: 8px 0;">
                <span style="color: #6e6e73; font-size: 0.85rem;">Last updated: </span>
                <span id="last-updated-timestamp" style="color: #007AFF; font-size: 0.85rem; font-weight: 500;">
                    {timestamp_str}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )


def call_dialer_api(endpoint: str, method: str = "POST") -> dict:
    """Call the dialer API endpoint with authentication."""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        # Include API token for authentication
        api_token = os.environ.get("API_TOKEN", "sonus_dialer_2024_secure_token")
        headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
        }
        if method == "POST":
            response = requests.post(url, headers=headers, timeout=10)
        else:
            response = requests.get(url, headers=headers, timeout=10)
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def get_campaign_status_badge(status: str) -> str:
    """Get status badge for campaign status."""
    status_lower = status.lower()
    if status_lower == "running" or status_lower == "active":
        return get_status_badge("green", status.upper())
    elif status_lower == "paused":
        return get_status_badge("blue", status.upper())
    elif status_lower == "stopped" or status_lower == "completed":
        return get_status_badge("red", status.upper())
    else:
        return get_status_badge("blue", status.upper())


def format_answered_percentage(answered: int, total_calls: int) -> str:
    """Calculate and format answered percentage."""
    if total_calls == 0:
        return "0%"
    percentage = (answered / total_calls) * 100
    return f"{percentage:.1f}%"


def get_campaign_leads_count(campaign_id: int) -> int:
    """Get count of leads assigned to a campaign (uses cache)."""
    return get_cached_campaign_leads_count(campaign_id)


def get_campaign_leads_called(campaign_id: int) -> int:
    """Get count of unique leads that have been called for a campaign (uses cache)."""
    return get_cached_campaign_leads_called(campaign_id)


def get_campaign_bots(campaign_id: int) -> List[Dict]:
    """Get bots assigned to a campaign (placeholder - needs junction table)."""
    # TODO: Add campaign_bots junction table to database schema
    # For now, return empty list
    return []


def check_campaign_name_exists(
    name: str, exclude_campaign_id: Optional[int] = None
) -> bool:
    """
    Check if a campaign name already exists (case-insensitive).

    Args:
        name: The campaign name to check
        exclude_campaign_id: Campaign ID to exclude from check (for edit scenarios)

    Returns:
        True if a campaign with this name exists, False otherwise
    """
    campaigns = get_cached_campaigns()
    name_lower = name.strip().lower()

    for campaign in campaigns:
        if campaign["name"].strip().lower() == name_lower:
            # If we're editing and this is the same campaign, allow it
            if (
                exclude_campaign_id is not None
                and campaign["id"] == exclude_campaign_id
            ):
                continue
            return True
    return False


def perform_bulk_action(action: str, campaign_ids: List[int]) -> Dict:
    """Perform bulk action on selected campaigns."""
    db = get_db()
    results = {"success": 0, "failed": 0, "errors": []}

    for campaign_id in campaign_ids:
        try:
            if action == "start":
                result = call_dialer_api(f"/dialer/campaigns/{campaign_id}/start")
                if "error" not in result:
                    db.update_campaign(campaign_id, status="running")
                    results["success"] += 1
                else:
                    results["failed"] += 1
                    results["errors"].append(
                        f"Campaign {campaign_id}: {result['error']}"
                    )
            elif action == "pause":
                result = call_dialer_api(f"/dialer/campaigns/{campaign_id}/pause")
                if "error" not in result:
                    db.update_campaign(campaign_id, status="paused")
                    results["success"] += 1
                else:
                    results["failed"] += 1
                    results["errors"].append(
                        f"Campaign {campaign_id}: {result['error']}"
                    )
            elif action == "stop":
                result = call_dialer_api(f"/dialer/campaigns/{campaign_id}/stop")
                db.update_campaign(campaign_id, status="stopped")
                results["success"] += 1
            elif action == "delete":
                db.delete_campaign(campaign_id)
                results["success"] += 1
        except Exception as e:
            results["failed"] += 1
            results["errors"].append(f"Campaign {campaign_id}: {str(e)}")

    return results


def render_bulk_actions():
    """Render bulk action buttons and handle bulk operations."""
    db = get_db()
    campaigns = get_cached_campaigns()

    if not campaigns:
        return

    # Initialize selection state if not exists
    if "selected_campaigns" not in st.session_state:
        st.session_state.selected_campaigns = set()

    # Get currently selected campaigns
    selected = st.session_state.selected_campaigns
    selected_count = len(selected)

    # Bulk actions container
    st.markdown(
        """
        <div style="
            background: linear-gradient(135deg, rgba(0,122,255,0.05) 0%, rgba(88,86,214,0.05) 100%);
            border-radius: 12px;
            border: 1px solid rgba(0,122,255,0.2);
            padding: 1rem;
            margin-bottom: 1rem;
        ">
            <span style="font-weight: 600; color: #007AFF;">Bulk Actions</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3, col4, col5, col6 = st.columns([1.5, 1, 1, 1, 1, 1.5])

    with col1:
        # Select All checkbox
        all_campaign_ids = {c["id"] for c in campaigns}
        all_selected = selected == all_campaign_ids and len(all_campaign_ids) > 0

        if st.checkbox(
            f"Select All ({len(campaigns)})",
            value=all_selected,
            key="select_all_campaigns",
        ):
            st.session_state.selected_campaigns = all_campaign_ids.copy()
        else:
            if all_selected:
                st.session_state.selected_campaigns = set()

    with col2:
        if st.button(
            f"▶ Start ({selected_count})",
            disabled=selected_count == 0,
            use_container_width=True,
            key="bulk_start",
        ):
            with st.spinner("Starting campaigns..."):
                results = perform_bulk_action("start", list(selected))
            if results["success"] > 0:
                st.success(f"Started {results['success']} campaign(s)")
            if results["failed"] > 0:
                st.error(f"Failed to start {results['failed']} campaign(s)")
            st.session_state.selected_campaigns = set()
            st.rerun()

    with col3:
        if st.button(
            f"⏸ Pause ({selected_count})",
            disabled=selected_count == 0,
            use_container_width=True,
            key="bulk_pause",
        ):
            with st.spinner("Pausing campaigns..."):
                results = perform_bulk_action("pause", list(selected))
            if results["success"] > 0:
                st.success(f"Paused {results['success']} campaign(s)")
            if results["failed"] > 0:
                st.error(f"Failed to pause {results['failed']} campaign(s)")
            st.session_state.selected_campaigns = set()
            st.rerun()

    with col4:
        if st.button(
            f"⏹ Stop ({selected_count})",
            disabled=selected_count == 0,
            use_container_width=True,
            key="bulk_stop",
        ):
            with st.spinner("Stopping campaigns..."):
                results = perform_bulk_action("stop", list(selected))
            if results["success"] > 0:
                st.success(f"Stopped {results['success']} campaign(s)")
            if results["failed"] > 0:
                st.error(f"Failed to stop {results['failed']} campaign(s)")
            st.session_state.selected_campaigns = set()
            st.rerun()

    with col5:
        # Delete with confirmation
        if st.session_state.get("confirm_bulk_delete"):
            if st.button(
                "Confirm Delete",
                type="primary",
                use_container_width=True,
                key="confirm_bulk_delete_btn",
            ):
                with st.spinner("Deleting campaigns..."):
                    results = perform_bulk_action("delete", list(selected))
                if results["success"] > 0:
                    st.success(f"Deleted {results['success']} campaign(s)")
                if results["failed"] > 0:
                    st.error(f"Failed to delete {results['failed']} campaign(s)")
                st.session_state.selected_campaigns = set()
                st.session_state.confirm_bulk_delete = False
                st.rerun()
        else:
            if st.button(
                f"🗑 Delete ({selected_count})",
                disabled=selected_count == 0,
                use_container_width=True,
                key="bulk_delete",
            ):
                st.session_state.confirm_bulk_delete = True
                st.rerun()

    with col6:
        if st.session_state.get("confirm_bulk_delete"):
            if st.button("Cancel", use_container_width=True, key="cancel_bulk_delete"):
                st.session_state.confirm_bulk_delete = False
                st.rerun()
        else:
            if selected_count > 0:
                st.markdown(f"**{selected_count}** selected")

    # Show confirmation warning
    if st.session_state.get("confirm_bulk_delete") and selected_count > 0:
        st.warning(
            f"Are you sure you want to delete {selected_count} campaign(s)? This cannot be undone."
        )


def render_campaigns_table():
    """Render the campaigns list table."""
    db = get_db()
    campaigns = get_cached_campaigns()

    # Initialize selection state if not exists
    if "selected_campaigns" not in st.session_state:
        st.session_state.selected_campaigns = set()

    if not campaigns:
        st.markdown(
            """
            <div style="
                background: #ffffff;
                border-radius: 12px;
                border: 1px solid rgba(0,0,0,0.08);
                border-top: 3px solid #007AFF;
                padding: 3rem;
                text-align: center;
                color: #6e6e73;
            ">
                <div style="font-size: 2.5rem; margin-bottom: 1rem;">📋</div>
                <div style="font-size: 1.25rem; margin-bottom: 0.5rem; color: #007AFF;">No Campaigns Yet</div>
                <div style="font-size: 0.9rem;">Create your first campaign to start dialing</div>
            </div>
        """,
            unsafe_allow_html=True,
        )
        st.markdown("")
        if st.button(
            "➕ Create Campaign", key="empty_state_create_campaign", type="primary"
        ):
            st.session_state["show_create_form"] = True
            st.rerun()
        return

    # Build table data
    table_data = []
    for campaign in campaigns:
        campaign_id = campaign["id"]
        leads_count = get_campaign_leads_count(campaign_id)
        answered_pct = format_answered_percentage(
            campaign["answered"], campaign["total_calls"]
        )

        table_data.append(
            {
                "ID": campaign_id,
                "Name": campaign["name"],
                "Status": get_campaign_status_badge(campaign["status"]),
                "Bots": campaign.get("bot_count", 0),
                "Leads": leads_count,
                "Calls": campaign["total_calls"],
                "Answered": answered_pct,
                "Ratio": f"{campaign['ratio']:.1f}x",
            }
        )

    # Create DataFrame
    df = pd.DataFrame(table_data)

    # Display table with custom styling
    st.markdown(
        """
        <style>
        .campaigns-table {
            background: var(--ios-bg-card);
            backdrop-filter: blur(40px) saturate(180%);
            border-radius: var(--ios-radius);
            border: 1px solid var(--ios-border);
            overflow: hidden;
            margin-bottom: 2rem;
        }
        </style>
    """,
        unsafe_allow_html=True,
    )

    # Display table header
    st.markdown(
        '<h3 style="color: #007AFF;">Active Campaigns</h3>', unsafe_allow_html=True
    )

    # Display each campaign as a card with controls
    for idx, campaign in enumerate(campaigns):
        campaign_id = campaign["id"]
        leads_count = get_campaign_leads_count(campaign_id)
        leads_called = get_campaign_leads_called(campaign_id)

        # Get accurate stats from call_history (cached)
        call_stats = get_cached_campaign_call_stats(campaign_id)
        actual_total_calls = call_stats["total_calls"]
        actual_answered = call_stats["answered"]

        answered_pct = format_answered_percentage(actual_answered, actual_total_calls)

        with st.container():
            # Add checkbox column for bulk selection
            checkbox_col, col1, col2, col3, col4, col5, col6, col7 = st.columns(
                [0.5, 2, 1, 1, 1, 1, 1, 2]
            )

            with checkbox_col:
                # Individual campaign checkbox
                is_selected = campaign_id in st.session_state.selected_campaigns
                if st.checkbox(
                    "",
                    value=is_selected,
                    key=f"select_campaign_{campaign_id}",
                    label_visibility="collapsed",
                ):
                    st.session_state.selected_campaigns.add(campaign_id)
                else:
                    st.session_state.selected_campaigns.discard(campaign_id)

            with col1:
                st.markdown(f"**{campaign['name']}**")
                # Show agent name (cached)
                agent_id = campaign.get("agent_id")
                if agent_id:
                    agent = get_cached_agent(agent_id)
                    agent_name = agent["name"] if agent else "Unknown"
                    st.caption(f"Agent: {agent_name}")
                st.markdown(
                    get_campaign_status_badge(campaign["status"]),
                    unsafe_allow_html=True,
                )

            with col2:
                st.metric("Bots", campaign.get("bot_count", 0))

            with col3:
                st.metric("Leads", leads_count)

            with col4:
                st.metric("Called", leads_called)

            with col5:
                st.metric("Calls", actual_total_calls)

            with col6:
                st.metric("Answered", answered_pct)

            with col7:
                # Control buttons - 2 rows of 2
                btn_row1_col1, btn_row1_col2 = st.columns(2)

                with btn_row1_col1:
                    if (
                        campaign["status"] == "running"
                        or campaign["status"] == "active"
                    ):
                        if st.button(
                            "Pause",
                            key=f"pause_{campaign_id}",
                            help="Pause campaign",
                            use_container_width=True,
                        ):
                            result = call_dialer_api(
                                f"/dialer/campaigns/{campaign_id}/pause"
                            )
                            if "error" in result:
                                show_api_error(result, "pause campaign")
                            else:
                                db.update_campaign(campaign_id, status="paused")
                                clear_campaign_caches()
                                st.toast("Campaign paused successfully")
                            st.rerun()
                    else:
                        if st.button(
                            "Start",
                            key=f"start_{campaign_id}",
                            help="Start campaign",
                            use_container_width=True,
                        ):
                            with st.spinner("Starting campaign..."):
                                result = call_dialer_api(
                                    f"/dialer/campaigns/{campaign_id}/start"
                                )
                            if "error" in result:
                                show_api_error(result, "start campaign")
                            else:
                                clear_campaign_caches()
                                st.toast(
                                    f"Campaign started with {result.get('leads_loaded', 0)} leads"
                                )
                            st.rerun()

                with btn_row1_col2:
                    if st.button(
                        "Stop",
                        key=f"stop_{campaign_id}",
                        help="Stop campaign",
                        use_container_width=True,
                    ):
                        result = call_dialer_api(
                            f"/dialer/campaigns/{campaign_id}/stop"
                        )
                        db.update_campaign(campaign_id, status="stopped")
                        clear_campaign_caches()
                        st.rerun()

                btn_row2_col1, btn_row2_col2 = st.columns(2)

                with btn_row2_col1:
                    if st.button(
                        "Edit",
                        key=f"settings_{campaign_id}",
                        help="Campaign settings",
                        use_container_width=True,
                    ):
                        st.session_state[f"edit_campaign_{campaign_id}"] = True

                with btn_row2_col2:
                    # Check if we're in confirmation mode for this campaign
                    if st.session_state.get(f"confirm_delete_campaign_{campaign_id}"):
                        # Show confirmation buttons
                        st.markdown(f"**Delete '{campaign['name']}'?**")
                        confirm_col1, confirm_col2 = st.columns(2)
                        with confirm_col1:
                            if st.button(
                                "Yes",
                                key=f"confirm_yes_{campaign_id}",
                                type="primary",
                                use_container_width=True,
                            ):
                                db.delete_campaign(campaign_id)
                                clear_campaign_caches()
                                st.session_state[
                                    f"confirm_delete_campaign_{campaign_id}"
                                ] = False
                                st.rerun()
                        with confirm_col2:
                            if st.button(
                                "Cancel",
                                key=f"confirm_cancel_{campaign_id}",
                                use_container_width=True,
                            ):
                                st.session_state[
                                    f"confirm_delete_campaign_{campaign_id}"
                                ] = False
                                st.rerun()
                    else:
                        if st.button(
                            "Delete",
                            key=f"delete_{campaign_id}",
                            help="Delete campaign",
                            use_container_width=True,
                        ):
                            st.session_state[
                                f"confirm_delete_campaign_{campaign_id}"
                            ] = True
                            st.rerun()

            # Ratio slider for active campaigns
            if campaign["status"] in ["running", "active", "paused"]:
                st.markdown("**Dialing Ratio**")
                new_ratio = st.slider(
                    "Ratio",
                    min_value=1.0,
                    max_value=5.0,
                    value=float(campaign["ratio"]),
                    step=0.1,
                    key=f"ratio_{campaign_id}",
                    label_visibility="collapsed",
                )

                if new_ratio != campaign["ratio"]:
                    db.update_campaign(campaign_id, ratio=new_ratio)
                    clear_campaign_caches()
                    # Update dialer ratio if this campaign is active
                    try:
                        result = call_dialer_api(
                            f"/dialer/settings?ratio={new_ratio}", "POST"
                        )
                        if "error" in result:
                            show_api_error(result, "update dialing ratio")
                    except Exception as e:
                        show_error(e, "updating dialing ratio")

            st.markdown("---")

        # Campaign edit expander
        if st.session_state.get(f"edit_campaign_{campaign_id}"):
            with st.expander(f"Edit Campaign: {campaign['name']}", expanded=True):
                render_edit_campaign_form(campaign)


def render_edit_campaign_form(campaign: Dict):
    """Render form to edit existing campaign."""
    campaign_id = campaign["id"]
    db = get_db()

    with st.form(f"edit_campaign_form_{campaign_id}"):
        st.markdown("### Edit Campaign")

        # Campaign name
        name = st.text_input("Campaign Name", value=campaign["name"])

        # Agent selection (cached)
        all_agents = get_cached_agents()
        selected_agent_id = campaign.get("agent_id")

        if all_agents:
            agent_options = {agent["name"]: agent["id"] for agent in all_agents}
            agent_names = list(agent_options.keys())

            # Find current agent index
            current_agent_name = None
            for agent in all_agents:
                if agent["id"] == selected_agent_id:
                    current_agent_name = agent["name"]
                    break

            default_index = 0
            if current_agent_name and current_agent_name in agent_names:
                default_index = agent_names.index(current_agent_name)

            selected_agent_name = st.selectbox(
                "AI Agent",
                options=agent_names,
                index=default_index,
                help="Select the AI agent for this campaign",
            )
            selected_agent_id = agent_options[selected_agent_name]
        else:
            st.warning("No agents available.")

        # Bot count
        bot_count = st.number_input(
            "Number of Bots",
            min_value=1,
            max_value=20,
            value=campaign.get("bot_count", 1),
        )

        # Dialing ratio
        ratio = st.slider(
            "Dialing Ratio (lines per agent)",
            min_value=1.0,
            max_value=5.0,
            value=float(campaign["ratio"]),
            step=0.1,
        )

        # Caller ID
        caller_id = st.text_input(
            "Caller ID",
            value=campaign.get("caller_id", ""),
            placeholder="e.g., Company Name <+1234567890>",
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.form_submit_button("Save Changes", type="primary"):
                # Check for duplicate name (excluding current campaign)
                name_stripped = name.strip() if name else ""
                if check_campaign_name_exists(
                    name_stripped, exclude_campaign_id=campaign_id
                ):
                    st.error(
                        f"Duplicate campaign name: '{name_stripped}' is already in use.\n\n`Error code: ERR_DB_DUP_001`\n\n**Suggestion:** Choose a unique name for this campaign."
                    )
                else:
                    try:
                        db.update_campaign(
                            campaign_id,
                            name=name_stripped,
                            bot_count=bot_count,
                            ratio=ratio,
                            agent_id=selected_agent_id,
                        )
                        clear_campaign_caches()
                        st.toast("Campaign updated successfully")
                        st.session_state[f"edit_campaign_{campaign_id}"] = False
                        time.sleep(0.5)
                        st.rerun()
                    except Exception as e:
                        show_error(e, "campaign update")

        with col2:
            if st.form_submit_button("Cancel"):
                st.session_state[f"edit_campaign_{campaign_id}"] = False
                st.rerun()


def render_create_campaign_form():
    """Render the create campaign form."""
    db = get_db()

    with st.form("create_campaign_form"):
        st.markdown("### Create New Campaign")

        # Campaign name
        name = st.text_input(
            "Campaign Name *", placeholder="e.g., Summer 2025 Outreach"
        )

        # Select leads (cached)
        all_leads = get_cached_unassigned_leads()
        lead_options = {}

        if all_leads:
            lead_options = {
                f"{lead['name'] or 'Unknown'} - {lead['phone']}": lead["id"]
                for lead in all_leads
            }

            selected_leads = st.multiselect(
                "Select Leads",
                options=list(lead_options.keys()),
                help="Select leads to assign to this campaign",
            )
        else:
            st.info(
                "No unassigned leads available. Add leads first from the Leads page."
            )
            selected_leads = []

        # Select AI Agent for this campaign
        all_agents = db.get_all_agents()
        selected_agent_id = None

        if all_agents:
            agent_options = {agent["name"]: agent["id"] for agent in all_agents}
            agent_names = ["Select an agent..."] + list(agent_options.keys())
            selected_agent_name = st.selectbox(
                "AI Agent *",
                options=agent_names,
                help="Select the AI agent that will handle calls for this campaign",
            )
            if selected_agent_name != "Select an agent...":
                selected_agent_id = agent_options[selected_agent_name]
            bot_count = 1  # Default to 1 bot
        else:
            st.warning(
                "No agents available. Create an agent first from the Agents page."
            )
            bot_count = 1

        # Dialing ratio slider
        ratio = st.slider(
            "Dialing Ratio (lines per agent)",
            min_value=1.0,
            max_value=5.0,
            value=2.0,
            step=0.1,
            help="Higher ratio = more aggressive dialing. 1.0 = one call per agent.",
        )

        # Caller ID
        caller_id = st.text_input(
            "Caller ID",
            placeholder="e.g., Sonus AI <+1234567890>",
            help="Caller ID displayed to recipients",
        )

        # Submit button
        col1, col2 = st.columns(2)

        with col1:
            submitted = st.form_submit_button("Create Campaign", type="primary")

        with col2:
            cancel = st.form_submit_button("Cancel")

        if cancel:
            st.session_state["show_create_form"] = False
            st.rerun()

        if submitted:
            name_stripped = name.strip() if name else ""
            if not name_stripped:
                st.error(
                    "Campaign name is required.\n\n`Error code: ERR_VAL_001`\n\n**Suggestion:** Enter a descriptive name for your campaign."
                )
            elif not selected_agent_id:
                st.error(
                    "AI Agent selection required.\n\n`Error code: ERR_VAL_002`\n\n**Suggestion:** Select an AI agent from the dropdown. Create one in the Agents page if none exist."
                )
            elif check_campaign_name_exists(name_stripped):
                st.error(
                    f"Duplicate campaign name: '{name_stripped}' is already in use.\n\n`Error code: ERR_DB_DUP_001`\n\n**Suggestion:** Choose a unique name for this campaign."
                )
            else:
                try:
                    # Create campaign with agent_id
                    campaign_id = db.create_campaign(
                        name=name_stripped,
                        bot_count=bot_count,
                        ratio=ratio,
                        agent_id=selected_agent_id,
                    )

                    if campaign_id:
                        # Assign selected leads to campaign
                        if selected_leads and lead_options:
                            lead_ids = [
                                lead_options[lead_name] for lead_name in selected_leads
                            ]
                            for lead_id in lead_ids:
                                db.update_lead(lead_id, campaign_id=campaign_id)

                        st.toast(f"Campaign '{name_stripped}' created successfully")
                        st.session_state["show_create_form"] = False
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        logger.error(
                            f"[ERR_DB_DUP_001] Campaign creation returned None for name: {name_stripped}"
                        )
                        st.error(
                            f"Duplicate campaign name: '{name_stripped}' is already in use.\n\n`Error code: ERR_DB_DUP_001`\n\n**Suggestion:** Choose a unique name for this campaign."
                        )
                except Exception as e:
                    show_error(e, "campaign creation")


def render_real_time_stats():
    """Render real-time campaign statistics."""
    db = get_db()

    st.markdown(
        '<h3 style="color: #007AFF;">Real-Time Statistics</h3>', unsafe_allow_html=True
    )

    # Get all campaigns
    campaigns = db.get_all_campaigns()

    # Calculate aggregate stats from call_history for accuracy
    total_campaigns = len(campaigns)
    active_campaigns = len(
        [c for c in campaigns if c["status"] in ["running", "active"]]
    )

    # Get accurate totals from call_history
    total_calls = 0
    total_answered = 0
    total_leads_called = 0
    total_leads = 0

    for c in campaigns:
        call_stats = db.get_campaign_call_stats(c["id"])
        total_calls += call_stats["total_calls"]
        total_answered += call_stats["answered"]
        total_leads_called += call_stats["leads_called"]
        total_leads += get_campaign_leads_count(c["id"])

    # Calculate overall answered percentage
    overall_answered_pct = format_answered_percentage(total_answered, total_calls)

    # Display metrics
    col1, col2, col3, col4, col5, col6 = st.columns(6)

    with col1:
        st.metric("Total Campaigns", total_campaigns)

    with col2:
        st.metric("Active Campaigns", active_campaigns)

    with col3:
        st.metric("Total Leads", total_leads)

    with col4:
        st.metric("Leads Called", total_leads_called)

    with col5:
        st.metric("Total Calls", total_calls)

    with col6:
        st.metric("Answered Rate", overall_answered_pct)

    # Try to get dialer stats from API
    try:
        dialer_stats = call_dialer_api("/dialer/status", "GET")

        if "error" not in dialer_stats:
            st.markdown("#### Dialer Status")

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Active Bots", dialer_stats.get("active_bots", 0))

            with col2:
                st.metric("Max Bots", dialer_stats.get("max_bots", 20))

            with col3:
                st.metric("Leads In Progress", dialer_stats.get("leads_in_progress", 0))

            with col4:
                st.metric("Campaigns", len(dialer_stats.get("campaigns", {})))

    except Exception as e:
        # Dialer API might not be available
        pass


def main():
    """Main function for Campaigns page."""

    # Page header
    st.markdown('<h1 style="color: #007AFF;">Campaigns</h1>', unsafe_allow_html=True)
    st.markdown(
        "Manage dialing campaigns, assign bots, and monitor performance in real-time."
    )

    # Real-time stats
    render_real_time_stats()

    st.markdown("---")

    # Create Campaign button
    col1, col2 = st.columns([3, 1])

    with col2:
        if st.button("Create Campaign", type="primary", use_container_width=True):
            st.session_state["show_create_form"] = True

    # Show create form if button clicked
    if st.session_state.get("show_create_form"):
        with st.expander("Create New Campaign", expanded=True):
            render_create_campaign_form()
        st.markdown("---")

    # Bulk actions bar
    render_bulk_actions()

    # Campaigns table
    render_campaigns_table()

    # Manual refresh button with live indicator
    st.markdown("---")
    refresh_col1, refresh_col2 = st.columns([3, 1])

    with refresh_col1:
        st.markdown(
            """
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="display: inline-block; width: 8px; height: 8px; background: #30D158; border-radius: 50%; box-shadow: 0 0 8px #30D158; animation: pulse 2s infinite;"></span>
                <span style="color: #1d1d1f; font-size: 0.875rem;">Live Updates Active</span>
            </div>
            <style>
            @keyframes pulse {
                0%, 100% { opacity: 1; }
                50% { opacity: 0.5; }
            }
            </style>
        """,
            unsafe_allow_html=True,
        )

    with refresh_col2:
        if st.button("🔄 Refresh", key="manual_refresh", use_container_width=True):
            st.rerun()


if __name__ == "__main__":
    main()
