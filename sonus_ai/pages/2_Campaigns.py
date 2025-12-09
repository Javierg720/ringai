"""
Sonus AI - Campaigns Management Page
Manage dialing campaigns with bot assignment, lead selection, and real-time statistics.
Features iOS 18.2 styling with translucent cards and blur effects.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional
import asyncio
import time

# Import utilities
from utils.storage import get_db
from utils.styling import (
    apply_ios_styling,
    get_status_badge,
    get_status_dot,
    render_sidebar,
)
from core.dialer import get_dialer

# Apply iOS styling and render sidebar
apply_ios_styling()
render_sidebar("Campaigns")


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
    """Get count of leads assigned to a campaign."""
    db = get_db()
    leads = db.get_all_leads(campaign_id=campaign_id)
    return len(leads)


def get_campaign_leads_called(campaign_id: int) -> int:
    """Get count of unique leads that have been called for a campaign."""
    db = get_db()
    return db.get_leads_called_count(campaign_id)


def get_campaign_bots(campaign_id: int) -> List[Dict]:
    """Get bots assigned to a campaign (placeholder - needs junction table)."""
    # TODO: Add campaign_bots junction table to database schema
    # For now, return empty list
    return []


def render_campaigns_table():
    """Render the campaigns list table."""
    db = get_db()
    campaigns = db.get_all_campaigns()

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

        # Get accurate stats from call_history
        call_stats = db.get_campaign_call_stats(campaign_id)
        actual_total_calls = call_stats["total_calls"]
        actual_answered = call_stats["answered"]

        answered_pct = format_answered_percentage(actual_answered, actual_total_calls)

        with st.container():
            col1, col2, col3, col4, col5, col6, col7 = st.columns([2, 1, 1, 1, 1, 1, 2])

            with col1:
                st.markdown(f"**{campaign['name']}**")
                # Show agent name
                agent_id = campaign.get("agent_id")
                if agent_id:
                    agent = db.get_agent(agent_id)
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
                            db.update_campaign(campaign_id, status="paused")
                            st.rerun()
                    else:
                        if st.button(
                            "Start",
                            key=f"start_{campaign_id}",
                            help="Start campaign",
                            use_container_width=True,
                        ):
                            db.update_campaign(campaign_id, status="running")
                            st.rerun()

                with btn_row1_col2:
                    if st.button(
                        "Stop",
                        key=f"stop_{campaign_id}",
                        help="Stop campaign",
                        use_container_width=True,
                    ):
                        db.update_campaign(campaign_id, status="stopped")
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
                    # Update dialer ratio if this campaign is active
                    try:
                        dialer = get_dialer()
                        asyncio.run(dialer.set_ratio(new_ratio))
                    except Exception as e:
                        st.error(f"Failed to update dialer ratio: {e}")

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

        # Agent selection
        all_agents = db.get_all_agents()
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
                try:
                    db.update_campaign(
                        campaign_id,
                        name=name,
                        bot_count=bot_count,
                        ratio=ratio,
                        agent_id=selected_agent_id,
                    )
                    st.success("Campaign updated successfully!")
                    st.session_state[f"edit_campaign_{campaign_id}"] = False
                    time.sleep(1)
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to update campaign: {e}")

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

        # Select leads
        all_leads = db.get_all_leads(campaign_id=None)  # Get unassigned leads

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
            if not name:
                st.error("Campaign name is required!")
            elif not selected_agent_id:
                st.error("Please select an AI agent for this campaign!")
            else:
                try:
                    # Create campaign with agent_id
                    campaign_id = db.create_campaign(
                        name=name,
                        bot_count=bot_count,
                        ratio=ratio,
                        agent_id=selected_agent_id,
                    )

                    if campaign_id:
                        # Assign selected leads to campaign
                        if selected_leads:
                            lead_ids = [
                                lead_options[lead_name] for lead_name in selected_leads
                            ]
                            for lead_id in lead_ids:
                                db.update_lead(lead_id, campaign_id=campaign_id)

                        st.success(f"Campaign '{name}' created successfully!")
                        st.session_state["show_create_form"] = False
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(
                            "Campaign name already exists. Please choose a different name."
                        )
                except Exception as e:
                    st.error(f"Failed to create campaign: {e}")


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

    # Try to get dialer stats if available
    try:
        dialer = get_dialer()
        dialer_stats = asyncio.run(dialer.get_stats())

        st.markdown("#### Dialer Status")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Active Bots", dialer_stats.get("active_bots", 0))

        with col2:
            st.metric("Idle Bots", dialer_stats.get("idle_bots", 0))

        with col3:
            st.metric("Active Calls", dialer_stats.get("active_calls", 0))

        with col4:
            st.metric("Calls/Hour", dialer_stats.get("calls_per_hour", 0))

    except Exception as e:
        # Dialer might not be initialized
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
