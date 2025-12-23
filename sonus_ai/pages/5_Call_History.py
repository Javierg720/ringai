"""
Call History Page - Sonus AI
Production-quality call logs with:
- Advanced filtering (2 rows)
- Analytics dashboard with charts
- Bulk actions (analyze/export selected)
- Paginated data table with selection
- Auto-refresh toggle
- Cached lookups
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import time
import io

from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar

# Try to import analytics
try:
    from utils.analytics import analyze_call_sync, CallAnalytics

    ANALYTICS_AVAILABLE = True
except ImportError:
    ANALYTICS_AVAILABLE = False

# Page config
st.set_page_config(
    page_title="Call History - Sonus AI",
    page_icon="📞",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Apply styling
apply_ios_styling()
render_sidebar("Call History")

# Custom CSS for sticky headers and improved visuals
st.markdown(
    """
<style>
/* Sticky table headers */
.stDataFrame thead {
    position: sticky;
    top: 0;
    background-color: white;
    z-index: 1;
}

/* Improved chart containers */
.stBarChart, .stLineChart {
    border-radius: 8px;
    padding: 10px;
    background-color: rgba(0,0,0,0.02);
}

/* Filter preset expander */
.streamlit-expanderHeader {
    font-weight: 600;
}

/* Export options styling */
.stRadio > div {
    flex-direction: row;
    gap: 10px;
}
</style>
""",
    unsafe_allow_html=True,
)

# ==================== CACHED DATA FUNCTIONS ====================


@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_campaign_dict() -> Dict[int, str]:
    """Get cached campaign ID to name mapping."""
    db = get_db()
    campaigns = db.get_all_campaigns()
    return {c["id"]: c["name"] for c in campaigns}


@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_agent_dict() -> Dict[int, str]:
    """Get cached agent ID to name mapping."""
    db = get_db()
    agents = db.get_all_agents()
    return {a["id"]: a["name"] for a in agents}


def get_call_history_filtered(
    status: Optional[str] = None,
    disposition: Optional[str] = None,
    campaign_id: Optional[int] = None,
    agent_id: Optional[int] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    phone_search: Optional[str] = None,
    sort_by: str = "Date (Newest)",
    limit: int = 5000,
    offset: int = 0,
) -> tuple[List[Dict[str, Any]], int]:
    """
    Get filtered call history with DB-level pagination.

    Returns:
        Tuple of (records, total_count)
    """
    db = get_db()

    with db.get_connection() as conn:
        cursor = conn.cursor()

        # Build WHERE clause
        conditions = ["1=1"]
        params = []

        if status and status != "All":
            conditions.append("disposition = ?")
            params.append(status)

        if disposition and disposition != "All":
            # Map friendly disposition names to DB values
            disp_map = {
                "interested": "interested",
                "neutral": "neutral",
                "not_interested": "not_interested",
                "callback": "callback",
                "dnc": "dnc",
            }
            if disposition in disp_map:
                conditions.append("disposition = ?")
                params.append(disp_map[disposition])

        if campaign_id and campaign_id != 0:
            conditions.append("campaign_id = ?")
            params.append(campaign_id)

        if agent_id and agent_id != 0:
            conditions.append("bot_id = ?")
            params.append(agent_id)

        if date_from:
            conditions.append("created_at >= ?")
            params.append(date_from.strftime("%Y-%m-%d 00:00:00"))

        if date_to:
            conditions.append("created_at <= ?")
            params.append(date_to.strftime("%Y-%m-%d 23:59:59"))

        where_clause = " AND ".join(conditions)

        # Get total count first
        count_query = f"SELECT COUNT(*) FROM call_history WHERE {where_clause}"
        cursor.execute(count_query, params)
        total_count = cursor.fetchone()[0]

        # Build ORDER BY
        order_map = {
            "Date (Newest)": "created_at DESC",
            "Date (Oldest)": "created_at ASC",
            "Duration (Longest)": "duration DESC",
            "Duration (Shortest)": "duration ASC",
        }
        order_by = order_map.get(sort_by, "created_at DESC")

        # Get paginated records
        query = f"""
            SELECT * FROM call_history 
            WHERE {where_clause}
            ORDER BY {order_by}
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        cursor.execute(query, params)

        records = []
        for row in cursor.fetchall():
            record = dict(row)
            # Decrypt phone if needed (handled by storage module)
            from utils.encryption import decrypt_phone

            if record.get("phone"):
                record["phone"] = decrypt_phone(record["phone"])
            records.append(record)

        # Filter by phone search (post-query since encrypted)
        if phone_search:
            records = [r for r in records if phone_search in str(r.get("phone", ""))]
            total_count = len(records)

        return records, total_count


def get_disposition_stats(records: List[Dict]) -> Dict[str, int]:
    """Get call counts by disposition."""
    stats = {}
    for record in records:
        disp = record.get("disposition", "unknown") or "unknown"
        stats[disp] = stats.get(disp, 0) + 1
    return stats


def get_daily_call_stats(records: List[Dict]) -> pd.DataFrame:
    """Get calls per day for charting."""
    daily = {}
    for record in records:
        created = record.get("created_at")
        if created:
            if isinstance(created, str):
                try:
                    date_key = created[:10]
                except:
                    continue
            else:
                date_key = created.strftime("%Y-%m-%d")
            daily[date_key] = daily.get(date_key, 0) + 1

    if not daily:
        return pd.DataFrame({"Date": [], "Calls": []})

    df = pd.DataFrame([{"Date": k, "Calls": v} for k, v in sorted(daily.items())])
    return df


# ==================== PAGE STATE ====================

# Initialize session state
if "ch_page" not in st.session_state:
    st.session_state.ch_page = 0
if "ch_selected" not in st.session_state:
    st.session_state.ch_selected = set()
if "ch_select_all" not in st.session_state:
    st.session_state.ch_select_all = False
if "ch_auto_refresh" not in st.session_state:
    st.session_state.ch_auto_refresh = False
if "ch_last_refresh" not in st.session_state:
    st.session_state.ch_last_refresh = time.time()
if "ch_filter_presets" not in st.session_state:
    st.session_state.ch_filter_presets = {}
if "ch_confirm_bulk" not in st.session_state:
    st.session_state.ch_confirm_bulk = False

# Pagination settings
ITEMS_PER_PAGE = 25

# Status icons for accessibility (color + icon)
STATUS_ICONS = {
    "completed": ("✅", "#22c55e"),
    "answered": ("📞", "#22c55e"),
    "busy": ("⏳", "#f59e0b"),
    "no-answer": ("❌", "#ef4444"),
    "failed": ("🚫", "#ef4444"),
    "voicemail": ("📩", "#8b5cf6"),
    "interested": ("🔥", "#22c55e"),
    "neutral": ("😐", "#6b7280"),
    "not_interested": ("👎", "#ef4444"),
    "callback": ("📅", "#3b82f6"),
    "dnc": ("🚫", "#ef4444"),
}

# ==================== PAGE HEADER ====================

st.title("Call History")
st.caption("View, analyze, and export call records with AI-powered insights")

# ==================== FILTERS SECTION ====================

st.markdown("### Filters")

# Get cached dictionaries for dropdowns
campaign_dict = get_campaign_dict()
agent_dict = get_agent_dict()

# Filter Row 1: Status, Disposition, Campaign, Agent
row1_col1, row1_col2, row1_col3, row1_col4 = st.columns(4)

with row1_col1:
    status_options = [
        "All",
        "completed",
        "answered",
        "busy",
        "no-answer",
        "failed",
        "voicemail",
    ]
    status_filter = st.selectbox(
        "Status",
        status_options,
        key="filter_status",
    )

with row1_col2:
    disposition_options = [
        "All",
        "interested",
        "neutral",
        "not_interested",
        "callback",
        "dnc",
    ]
    disposition_filter = st.selectbox(
        "Disposition",
        disposition_options,
        key="filter_disposition",
    )

with row1_col3:
    campaign_options = {"All Campaigns": 0}
    campaign_options.update({v: k for k, v in campaign_dict.items()})
    selected_campaign = st.selectbox(
        "Campaign",
        list(campaign_options.keys()),
        key="filter_campaign",
    )
    campaign_filter = campaign_options.get(selected_campaign, 0)

with row1_col4:
    agent_options = {"All Agents": 0}
    agent_options.update({v: k for k, v in agent_dict.items()})
    selected_agent = st.selectbox(
        "Agent",
        list(agent_options.keys()),
        key="filter_agent",
    )
    agent_filter = agent_options.get(selected_agent, 0)

# Filter Row 2: Date From, Date To, Search Phone, Sort By
row2_col1, row2_col2, row2_col3, row2_col4 = st.columns(4)

with row2_col1:
    date_from = st.date_input(
        "Date From",
        value=datetime.now() - timedelta(days=30),
        key="filter_date_from",
    )

with row2_col2:
    date_to = st.date_input(
        "Date To",
        value=datetime.now(),
        key="filter_date_to",
    )

with row2_col3:
    phone_search = st.text_input(
        "Search Phone",
        placeholder="Enter phone number...",
        key="filter_phone",
    )

with row2_col4:
    sort_options = [
        "Date (Newest)",
        "Date (Oldest)",
        "Duration (Longest)",
        "Duration (Shortest)",
    ]
    sort_by = st.selectbox(
        "Sort By",
        sort_options,
        key="filter_sort",
    )

st.markdown("---")

# ==================== FILTER PRESETS ====================

with st.expander("💾 Filter Presets", expanded=False):
    preset_col1, preset_col2, preset_col3 = st.columns([2, 2, 2])

    with preset_col1:
        preset_name = st.text_input(
            "Preset Name",
            placeholder="e.g., 'Last Week Completed'",
            key="preset_name_input",
        )
        if st.button("Save Current Filters", use_container_width=True):
            if preset_name:
                st.session_state.ch_filter_presets[preset_name] = {
                    "status": status_filter,
                    "disposition": disposition_filter,
                    "campaign": selected_campaign,
                    "agent": selected_agent,
                    "date_from": date_from,
                    "date_to": date_to,
                    "phone": phone_search,
                    "sort": sort_by,
                }
                st.success(f"Saved preset '{preset_name}'")
                st.rerun()
            else:
                st.warning("Enter a preset name first")

    with preset_col2:
        if st.session_state.ch_filter_presets:
            preset_to_load = st.selectbox(
                "Load Preset",
                ["Select..."] + list(st.session_state.ch_filter_presets.keys()),
                key="preset_select",
            )
            if (
                st.button("Apply Preset", use_container_width=True)
                and preset_to_load != "Select..."
            ):
                preset = st.session_state.ch_filter_presets[preset_to_load]
                st.session_state.filter_status = preset["status"]
                st.session_state.filter_disposition = preset["disposition"]
                st.session_state.filter_campaign = preset["campaign"]
                st.session_state.filter_agent = preset["agent"]
                st.session_state.filter_date_from = preset["date_from"]
                st.session_state.filter_date_to = preset["date_to"]
                st.session_state.filter_phone = preset["phone"]
                st.session_state.filter_sort = preset["sort"]
                st.rerun()
        else:
            st.info("No saved presets yet")

    with preset_col3:
        if st.session_state.ch_filter_presets:
            preset_to_delete = st.selectbox(
                "Delete Preset",
                ["Select..."] + list(st.session_state.ch_filter_presets.keys()),
                key="preset_delete_select",
            )
            if (
                st.button("Delete Preset", type="secondary", use_container_width=True)
                and preset_to_delete != "Select..."
            ):
                del st.session_state.ch_filter_presets[preset_to_delete]
                st.success(f"Deleted preset '{preset_to_delete}'")
                st.rerun()

# ==================== DATE VALIDATION ====================

# Validate date range
if date_from and date_to and date_from > date_to:
    st.error(
        "⚠️ Invalid date range: 'Date From' cannot be after 'Date To'. Please adjust your dates."
    )
    st.stop()

# ==================== FETCH DATA ====================

# Convert dates to datetime
date_from_dt = datetime.combine(date_from, datetime.min.time()) if date_from else None
date_to_dt = datetime.combine(date_to, datetime.max.time()) if date_to else None

# Get filtered data
offset = st.session_state.ch_page * ITEMS_PER_PAGE
call_records, total_count = get_call_history_filtered(
    status=status_filter if status_filter != "All" else None,
    disposition=disposition_filter if disposition_filter != "All" else None,
    campaign_id=campaign_filter if campaign_filter else None,
    agent_id=agent_filter if agent_filter else None,
    date_from=date_from_dt,
    date_to=date_to_dt,
    phone_search=phone_search if phone_search else None,
    sort_by=sort_by,
    limit=5000,  # Get more for analytics
    offset=0,
)

total_pages = max(1, (total_count + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)

# Ensure page is valid
if st.session_state.ch_page >= total_pages:
    st.session_state.ch_page = 0

# ==================== ANALYTICS DASHBOARD ====================

if call_records:
    st.markdown("### Analytics Dashboard")

    # Metrics Row
    metric_col1, metric_col2, metric_col3, metric_col4, metric_col5 = st.columns(5)

    with metric_col1:
        st.metric("Total Calls", f"{total_count:,}")

    with metric_col2:
        completed_count = sum(
            1 for r in call_records if r.get("disposition") in ["completed", "answered"]
        )
        completion_rate = (
            (completed_count / len(call_records) * 100) if call_records else 0
        )
        st.metric("Completed", f"{completed_count:,}", f"{completion_rate:.1f}%")

    with metric_col3:
        total_duration = sum(r.get("duration", 0) or 0 for r in call_records)
        avg_duration = total_duration / len(call_records) if call_records else 0
        st.metric("Avg Duration", f"{int(avg_duration)}s")

    with metric_col4:
        positive_count = sum(
            1 for r in call_records if r.get("sentiment_label") == "positive"
        )
        st.metric("Positive Sentiment", f"{positive_count:,}")

    with metric_col5:
        likely_count = sum(
            1 for r in call_records if r.get("conversion_label") == "likely"
        )
        st.metric("Likely Conversions", f"{likely_count:,}")

    # Charts Row
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("#### Calls by Disposition")
        disp_stats = get_disposition_stats(call_records)
        if disp_stats:
            disp_df = pd.DataFrame(
                [
                    {"Disposition": k.replace("_", " ").title(), "Count": v}
                    for k, v in sorted(disp_stats.items(), key=lambda x: -x[1])
                ]
            )
            st.bar_chart(disp_df.set_index("Disposition"))
        else:
            st.info("No disposition data available")

    with chart_col2:
        st.markdown("#### Calls Per Day")
        daily_df = get_daily_call_stats(call_records)
        if not daily_df.empty:
            st.line_chart(daily_df.set_index("Date"))
        else:
            st.info("No daily data available")

    st.markdown("---")

    # ==================== BULK ACTIONS BAR ====================

    st.markdown("### Bulk Actions")
    bulk_col1, bulk_col2, bulk_col3, bulk_col4 = st.columns([1, 1, 1, 3])

    with bulk_col1:
        select_all = st.checkbox(
            "Select All",
            value=st.session_state.ch_select_all,
            key="bulk_select_all",
        )
        if select_all != st.session_state.ch_select_all:
            st.session_state.ch_select_all = select_all
            if select_all:
                st.session_state.ch_selected = set(
                    r.get("id") for r in call_records if r.get("id")
                )
            else:
                st.session_state.ch_selected = set()
            st.rerun()

    with bulk_col2:
        selected_count = len(st.session_state.ch_selected)
        analyze_btn = st.button(
            f"🤖 Analyze Selected ({selected_count})",
            disabled=selected_count == 0 or not ANALYTICS_AVAILABLE,
        )

    with bulk_col3:
        export_btn = st.button(
            f"📥 Export Selected ({selected_count})",
            disabled=selected_count == 0,
        )

    # Warning for large bulk operations
    if selected_count > 100:
        st.warning(
            f"⚠️ You have {selected_count} calls selected. Bulk operations may take several minutes."
        )

    # Handle bulk analyze
    if analyze_btn and ANALYTICS_AVAILABLE:
        selected_records = [
            r for r in call_records if r.get("id") in st.session_state.ch_selected
        ]

        # Confirmation for large batches
        if len(selected_records) > 100 and not st.session_state.ch_confirm_bulk:
            st.warning(
                f"You are about to analyze {len(selected_records)} calls. This may take several minutes."
            )
            if st.button("✅ Confirm Analysis", type="primary"):
                st.session_state.ch_confirm_bulk = True
                st.rerun()
            st.stop()

        st.session_state.ch_confirm_bulk = False  # Reset for next time
        progress_bar = st.progress(0)
        status_text = st.empty()

        db = get_db()
        analyzed_count = 0

        for i, record in enumerate(selected_records):
            transcript = record.get("transcript")
            duration = record.get("duration", 0)
            call_id = record.get("id")

            if transcript and call_id:
                status_text.text(f"Analyzing call {i + 1}/{len(selected_records)}...")
                try:
                    analytics = analyze_call_sync(transcript, duration)

                    # Save to database
                    with db.get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute(
                            """
                            UPDATE call_history 
                            SET sentiment_score = ?, sentiment_label = ?, 
                                conversion_score = ?, conversion_label = ?,
                                call_summary = ?
                            WHERE id = ?
                            """,
                            (
                                analytics.sentiment_score,
                                analytics.sentiment_label,
                                analytics.conversion_score,
                                analytics.conversion_label,
                                analytics.summary,
                                call_id,
                            ),
                        )
                    analyzed_count += 1
                except Exception as e:
                    st.warning(f"Failed to analyze call {call_id}: {e}")

            progress_bar.progress((i + 1) / len(selected_records))

        status_text.empty()
        progress_bar.empty()
        st.success(f"Successfully analyzed {analyzed_count} calls!")
        st.session_state.ch_selected = set()
        time.sleep(1)
        st.rerun()

    # Handle bulk export with format options
    if export_btn:
        selected_records = [
            r for r in call_records if r.get("id") in st.session_state.ch_selected
        ]

        # Export options
        with st.expander("📁 Export Options", expanded=True):
            exp_col1, exp_col2 = st.columns(2)

            with exp_col1:
                export_format = st.radio(
                    "Format",
                    ["CSV", "JSON", "Excel"],
                    horizontal=True,
                    key="export_format",
                )

            with exp_col2:
                all_fields = [
                    "ID",
                    "Phone",
                    "Date",
                    "Duration",
                    "Status",
                    "Campaign",
                    "Agent",
                    "Sentiment",
                    "Conversion",
                    "Summary",
                    "Transcript",
                ]
                export_fields = st.multiselect(
                    "Fields to Export",
                    all_fields,
                    default=[
                        "ID",
                        "Phone",
                        "Date",
                        "Duration",
                        "Status",
                        "Campaign",
                        "Agent",
                    ],
                    key="export_fields",
                )

            # Build export dataframe based on selected fields
            export_data = []
            field_map = {
                "ID": lambda r: r.get("id"),
                "Phone": lambda r: r.get("phone"),
                "Date": lambda r: r.get("created_at"),
                "Duration": lambda r: r.get("duration"),
                "Status": lambda r: r.get("disposition"),
                "Campaign": lambda r: campaign_dict.get(r.get("campaign_id"), "N/A"),
                "Agent": lambda r: agent_dict.get(r.get("bot_id"), "N/A"),
                "Sentiment": lambda r: r.get("sentiment_label", ""),
                "Conversion": lambda r: r.get("conversion_label", ""),
                "Summary": lambda r: r.get("call_summary", ""),
                "Transcript": lambda r: r.get("transcript", ""),
            }

            for r in selected_records:
                row = {field: field_map[field](r) for field in export_fields}
                export_data.append(row)

            export_df = pd.DataFrame(export_data)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

            if export_format == "CSV":
                csv_buffer = io.StringIO()
                export_df.to_csv(csv_buffer, index=False)
                st.download_button(
                    label="⬇️ Download CSV",
                    data=csv_buffer.getvalue(),
                    file_name=f"call_history_{timestamp}.csv",
                    mime="text/csv",
                )
            elif export_format == "JSON":
                import json

                json_data = json.dumps(export_data, indent=2, default=str)
                st.download_button(
                    label="⬇️ Download JSON",
                    data=json_data,
                    file_name=f"call_history_{timestamp}.json",
                    mime="application/json",
                )
            elif export_format == "Excel":
                excel_buffer = io.BytesIO()
                export_df.to_excel(excel_buffer, index=False, engine="openpyxl")
                st.download_button(
                    label="⬇️ Download Excel",
                    data=excel_buffer.getvalue(),
                    file_name=f"call_history_{timestamp}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )

    st.markdown("---")

    # ==================== DATA TABLE ====================

    st.markdown("### Call Records")

    # Pagination controls - top
    pag_col1, pag_col2, pag_col3, pag_col4, pag_col5 = st.columns([1, 1, 2, 1, 1])

    with pag_col1:
        if st.button(
            "⬅️ Previous", disabled=st.session_state.ch_page == 0, key="prev_top"
        ):
            st.session_state.ch_page -= 1
            st.rerun()

    with pag_col2:
        # Page selector dropdown for quick navigation
        page_options = [f"Page {i + 1}" for i in range(total_pages)]
        selected_page = st.selectbox(
            "Go to page",
            page_options,
            index=st.session_state.ch_page,
            key="page_selector",
            label_visibility="collapsed",
        )
        new_page = int(selected_page.split(" ")[1]) - 1
        if new_page != st.session_state.ch_page:
            st.session_state.ch_page = new_page
            st.rerun()

    with pag_col3:
        st.markdown(
            f"<p style='text-align:center; padding-top: 8px;'>"
            f"Page {st.session_state.ch_page + 1} of {total_pages} "
            f"({total_count:,} records)</p>",
            unsafe_allow_html=True,
        )

    with pag_col4:
        if st.button(
            "Next ➡️",
            disabled=st.session_state.ch_page >= total_pages - 1,
            key="next_top",
        ):
            st.session_state.ch_page += 1
            st.rerun()

    with pag_col5:
        auto_refresh = st.checkbox(
            "Auto-refresh",
            value=st.session_state.ch_auto_refresh,
            key="auto_refresh_toggle",
        )
        st.session_state.ch_auto_refresh = auto_refresh

    # Get current page records
    start_idx = st.session_state.ch_page * ITEMS_PER_PAGE
    end_idx = min(start_idx + ITEMS_PER_PAGE, len(call_records))
    page_records = call_records[start_idx:end_idx]

    # Build dataframe for display
    if page_records:
        display_data = []
        for record in page_records:
            call_id = record.get("id")
            sentiment = record.get("sentiment_label", "")

            # Sentiment emoji
            sentiment_emoji = {
                "positive": "😊",
                "negative": "😞",
                "neutral": "😐",
            }.get(sentiment, "⚪")

            display_data.append(
                {
                    "Select": call_id in st.session_state.ch_selected,
                    "ID": call_id,
                    "Phone": record.get("phone", "Unknown"),
                    "Date": record.get("created_at", "")[:19]
                    if record.get("created_at")
                    else "",
                    "Duration": f"{record.get('duration', 0) or 0}s",
                    "Status": (record.get("disposition") or "unknown").upper(),
                    "Campaign": campaign_dict.get(record.get("campaign_id"), "N/A"),
                    "Agent": agent_dict.get(record.get("bot_id"), "N/A"),
                    "Sentiment": sentiment_emoji,
                }
            )

        display_df = pd.DataFrame(display_data)

        # Display with st.dataframe and column configuration
        edited_df = st.data_editor(
            display_df,
            column_config={
                "Select": st.column_config.CheckboxColumn(
                    "Select",
                    help="Select for bulk actions",
                    default=False,
                ),
                "ID": st.column_config.NumberColumn(
                    "ID",
                    help="Call record ID",
                    width="small",
                ),
                "Phone": st.column_config.TextColumn(
                    "Phone",
                    help="Phone number",
                    width="medium",
                ),
                "Date": st.column_config.TextColumn(
                    "Date",
                    help="Call date and time",
                    width="medium",
                ),
                "Duration": st.column_config.TextColumn(
                    "Duration",
                    help="Call duration",
                    width="small",
                ),
                "Status": st.column_config.TextColumn(
                    "Status",
                    help="Call disposition",
                    width="small",
                ),
                "Campaign": st.column_config.TextColumn(
                    "Campaign",
                    help="Campaign name",
                    width="medium",
                ),
                "Agent": st.column_config.TextColumn(
                    "Agent",
                    help="Agent name",
                    width="medium",
                ),
                "Sentiment": st.column_config.TextColumn(
                    "Sentiment",
                    help="Call sentiment",
                    width="small",
                ),
            },
            hide_index=True,
            use_container_width=True,
            key="call_table",
        )

        # Update selection from data editor
        if edited_df is not None:
            new_selected = set()
            for i, row in edited_df.iterrows():
                if row.get("Select"):
                    new_selected.add(row.get("ID"))

            if new_selected != st.session_state.ch_selected:
                st.session_state.ch_selected = new_selected

    # ==================== SELECTED ROW DETAILS PANEL ====================

    # Create clickable row selection
    st.markdown("#### Call Details")
    st.caption("Click a row in the table above to view transcript and recording")

    # Get the selected row from session state (via checkbox selection)
    selected_ids = list(st.session_state.ch_selected)

    if selected_ids:
        # Show details for the first selected record
        selected_id = selected_ids[0]
        selected_record = next(
            (r for r in page_records if r.get("id") == selected_id), None
        )

        if not selected_record:
            # Check if it's from another page
            selected_record = next(
                (r for r in call_records if r.get("id") == selected_id), None
            )

        if selected_record:
            call_id = selected_record.get("id", "N/A")
            phone = selected_record.get("phone", "Unknown")
            duration = selected_record.get("duration", 0)
            disposition = selected_record.get("disposition", "unknown")
            created_at = selected_record.get("created_at", "")

            # Format date
            date_str = str(created_at)[:19] if created_at else "N/A"

            # Status colors
            status_colors = {
                "completed": "#22c55e",
                "answered": "#22c55e",
                "busy": "#f59e0b",
                "no-answer": "#ef4444",
                "failed": "#ef4444",
                "voicemail": "#8b5cf6",
            }
            status_color = status_colors.get(disposition, "#6b7280")

            # Sentiment and conversion
            sentiment = selected_record.get("sentiment_label", "")
            conversion = selected_record.get("conversion_label", "")

            # Agent and campaign names
            agent_name = agent_dict.get(selected_record.get("bot_id"), "N/A")
            campaign_name = campaign_dict.get(selected_record.get("campaign_id"), "N/A")

            # Details container with border
            st.markdown(
                """
                <style>
                .details-panel {
                    border: 1px solid #e5e7eb;
                    border-radius: 8px;
                    padding: 16px;
                    margin: 8px 0;
                    background-color: #f9fafb;
                }
                </style>
                """,
                unsafe_allow_html=True,
            )

            # Header with call info
            st.markdown(f"### 📞 Call #{call_id} - {phone}")

            # Info columns
            info_col1, info_col2, info_col3, info_col4 = st.columns(4)

            with info_col1:
                st.markdown(f"**Duration:** {duration}s")
                st.markdown(
                    f"**Status:** <span style='color:{status_color}'>{disposition.upper()}</span>",
                    unsafe_allow_html=True,
                )

            with info_col2:
                st.markdown(f"**Date:** {date_str}")
                st.markdown(f"**Campaign:** {campaign_name}")

            with info_col3:
                st.markdown(f"**Agent:** {agent_name}")
                if sentiment:
                    sent_color = (
                        "#22c55e"
                        if sentiment == "positive"
                        else "#ef4444"
                        if sentiment == "negative"
                        else "#eab308"
                    )
                    st.markdown(
                        f"**Sentiment:** <span style='color:{sent_color}'>{sentiment.upper()}</span>",
                        unsafe_allow_html=True,
                    )

            with info_col4:
                if conversion:
                    conv_color = (
                        "#22c55e"
                        if conversion == "likely"
                        else "#eab308"
                        if conversion == "possible"
                        else "#6b7280"
                    )
                    st.markdown(
                        f"**Conversion:** <span style='color:{conv_color}'>{conversion.upper()}</span>",
                        unsafe_allow_html=True,
                    )

            st.markdown("---")

            # Transcript and Recording in two columns
            trans_col, rec_col = st.columns([3, 2])

            with trans_col:
                st.markdown("##### Transcript")
                transcript = selected_record.get("transcript")

                if transcript:
                    st.text_area(
                        "Call Transcript",
                        transcript,
                        height=250,
                        disabled=True,
                        key=f"detail_transcript_{call_id}",
                        label_visibility="collapsed",
                    )

                    # AI Analytics
                    if not sentiment and ANALYTICS_AVAILABLE:
                        if st.button(
                            "🤖 Analyze with AI", key=f"detail_analyze_{call_id}"
                        ):
                            with st.spinner("Analyzing transcript..."):
                                try:
                                    analytics = analyze_call_sync(transcript, duration)

                                    # Show results
                                    result_col1, result_col2 = st.columns(2)
                                    with result_col1:
                                        sent_color = (
                                            "#22c55e"
                                            if analytics.sentiment_label == "positive"
                                            else "#ef4444"
                                            if analytics.sentiment_label == "negative"
                                            else "#eab308"
                                        )
                                        st.markdown(
                                            f"**Sentiment:** <span style='color:{sent_color}'>{analytics.sentiment_label.upper()}</span> ({analytics.sentiment_score:.2f})",
                                            unsafe_allow_html=True,
                                        )
                                    with result_col2:
                                        conv_color = (
                                            "#22c55e"
                                            if analytics.conversion_label == "likely"
                                            else "#eab308"
                                            if analytics.conversion_label == "possible"
                                            else "#6b7280"
                                        )
                                        st.markdown(
                                            f"**Conversion:** <span style='color:{conv_color}'>{analytics.conversion_label.upper()}</span> ({analytics.conversion_score:.0%})",
                                            unsafe_allow_html=True,
                                        )

                                    if analytics.buying_signals:
                                        st.markdown(
                                            f"**Buying Signals:** {', '.join(analytics.buying_signals)}"
                                        )
                                    if analytics.objections:
                                        st.markdown(
                                            f"**Objections:** {', '.join(analytics.objections)}"
                                        )

                                    st.info(f"**Summary:** {analytics.summary}")

                                    # Save to database
                                    db = get_db()
                                    with db.get_connection() as conn:
                                        cursor = conn.cursor()
                                        cursor.execute(
                                            """
                                            UPDATE call_history 
                                            SET sentiment_score = ?, sentiment_label = ?, 
                                                conversion_score = ?, conversion_label = ?,
                                                call_summary = ?
                                            WHERE id = ?
                                            """,
                                            (
                                                analytics.sentiment_score,
                                                analytics.sentiment_label,
                                                analytics.conversion_score,
                                                analytics.conversion_label,
                                                analytics.summary,
                                                call_id,
                                            ),
                                        )
                                    st.success("Analytics saved!")
                                    time.sleep(1)
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Analysis failed: {e}")
                    else:
                        summary = selected_record.get("call_summary")
                        if summary:
                            st.info(f"**AI Summary:** {summary}")
                else:
                    st.info("No transcript available for this call")

            with rec_col:
                st.markdown("##### Recording")
                recording_url = selected_record.get("recording_url")
                recording_path = selected_record.get("recording_path")

                if recording_url:
                    try:
                        recording_sid = recording_url.rstrip("/").split("/Recordings/")[
                            -1
                        ]
                        proxy_url = (
                            f"http://3.151.198.109:8080/recordings/{recording_sid}"
                        )
                        st.audio(proxy_url, format="audio/mpeg")
                        st.markdown(f"[Download Recording]({proxy_url})")
                    except Exception as e:
                        st.warning(f"Could not load recording: {e}")
                elif recording_path:
                    from pathlib import Path

                    if Path(recording_path).exists():
                        with open(recording_path, "rb") as f:
                            st.audio(f.read(), format="audio/wav")
                        st.caption(f"Local file: {recording_path}")
                    else:
                        st.info("Recording file not found")
                else:
                    st.info("No recording available for this call")
        else:
            st.info("Selected call not found. It may have been deleted.")
    else:
        # No selection - show helper message
        st.markdown(
            """
            <div style="
                border: 2px dashed #d1d5db;
                border-radius: 8px;
                padding: 40px;
                text-align: center;
                color: #6b7280;
                margin: 16px 0;
            ">
                <p style="font-size: 1.2em; margin-bottom: 8px;">No call selected</p>
                <p>Select a call from the table above using the checkbox to view its transcript and recording</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Bottom pagination
    st.markdown("---")
    pag_bottom_col1, pag_bottom_col2, pag_bottom_col3 = st.columns([1, 3, 1])

    with pag_bottom_col1:
        if st.button(
            "⬅️ Previous", disabled=st.session_state.ch_page == 0, key="prev_bottom"
        ):
            st.session_state.ch_page -= 1
            st.rerun()

    with pag_bottom_col2:
        st.markdown(
            f"<p style='text-align:center'>Page {st.session_state.ch_page + 1} of {total_pages}</p>",
            unsafe_allow_html=True,
        )

    with pag_bottom_col3:
        if st.button(
            "Next ➡️",
            disabled=st.session_state.ch_page >= total_pages - 1,
            key="next_bottom",
        ):
            st.session_state.ch_page += 1
            st.rerun()

    # Export All section
    st.markdown("---")
    st.markdown("### Export All Data")

    export_col1, export_col2 = st.columns([1, 5])
    with export_col1:
        if st.button("📥 Export All to CSV"):
            export_data = []
            for r in call_records:
                export_data.append(
                    {
                        "ID": r.get("id"),
                        "Phone": r.get("phone"),
                        "Date": r.get("created_at"),
                        "Duration (s)": r.get("duration"),
                        "Status": r.get("disposition"),
                        "Campaign": campaign_dict.get(r.get("campaign_id"), "N/A"),
                        "Agent": agent_dict.get(r.get("bot_id"), "N/A"),
                        "Sentiment": r.get("sentiment_label", ""),
                        "Conversion": r.get("conversion_label", ""),
                        "Summary": r.get("call_summary", ""),
                    }
                )

            export_df = pd.DataFrame(export_data)
            csv_buffer = io.StringIO()
            export_df.to_csv(csv_buffer, index=False)

            st.download_button(
                label="Download Full Export",
                data=csv_buffer.getvalue(),
                file_name=f"call_history_full_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                key="download_full",
            )

else:
    st.info(
        "No call history records found matching your filters. Start making calls to see them here!"
    )

# ==================== AUTO-REFRESH ====================

if st.session_state.ch_auto_refresh:
    # Check if 30 seconds have passed
    current_time = time.time()
    if current_time - st.session_state.ch_last_refresh >= 30:
        st.session_state.ch_last_refresh = current_time
        st.rerun()
    else:
        # Show countdown
        remaining = int(30 - (current_time - st.session_state.ch_last_refresh))
        st.caption(f"Auto-refreshing in {remaining} seconds...")
        time.sleep(1)
        st.rerun()

# ==================== FOOTER ====================

st.markdown("---")
st.caption("Sonus AI - Call History with AI Analytics | Production v2.0")
