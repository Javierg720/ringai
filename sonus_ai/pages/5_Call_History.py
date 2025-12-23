"""
Call History Page - Sonus AI
Paginated call logs with analytics AI: sentiment scoring, conversion prediction.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar

# Try to import analytics
try:
    from utils.analytics import analyze_call_sync

    ANALYTICS_AVAILABLE = True
except ImportError:
    ANALYTICS_AVAILABLE = False

# Apply styling
apply_ios_styling()
render_sidebar("Call History")

st.title("Call History")

# Initialize database
db = get_db()

# Pagination settings
ITEMS_PER_PAGE = 25

if "call_history_page" not in st.session_state:
    st.session_state.call_history_page = 0

# Get campaigns and agents for display
campaigns = db.get_all_campaigns()
campaign_dict = {c["id"]: c["name"] for c in campaigns}

agents = db.get_all_agents()
agent_dict = {a["id"]: a["name"] for a in agents}

# Filters
st.markdown("### Filters")
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    status_filter = st.selectbox(
        "Status",
        ["All", "completed", "busy", "no-answer", "failed", "voicemail"],
        key="status_filter",
    )

with col2:
    disposition_filter = st.selectbox(
        "Disposition",
        ["All", "interested", "neutral", "not_interested", "callback", "dnc"],
        key="disposition_filter",
    )

with col3:
    date_range = st.selectbox(
        "Date Range",
        ["Today", "Last 7 Days", "Last 30 Days", "All Time"],
        index=1,
        key="date_range",
    )

with col4:
    sort_by = st.selectbox(
        "Sort By",
        ["Date (Newest)", "Date (Oldest)", "Duration (Longest)", "Duration (Shortest)"],
        key="sort_by",
    )

with col5:
    search_phone = st.text_input(
        "Search Phone", placeholder="Enter number...", key="search_phone"
    )

# Get call history
call_history = db.get_call_history(limit=5000)

if call_history:
    df = pd.DataFrame(call_history)

    # Apply filters
    if status_filter != "All" and "disposition" in df.columns:
        df = df[df["disposition"] == status_filter]

    if search_phone and "phone" in df.columns:
        df = df[df["phone"].str.contains(search_phone, case=False, na=False)]

    # Date filter
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"])
        now = datetime.now()
        if date_range == "Today":
            df = df[df["created_at"].dt.date == now.date()]
        elif date_range == "Last 7 Days":
            df = df[df["created_at"] >= now - timedelta(days=7)]
        elif date_range == "Last 30 Days":
            df = df[df["created_at"] >= now - timedelta(days=30)]

    # Apply sorting
    if sort_by == "Date (Newest)" and "created_at" in df.columns:
        df = df.sort_values("created_at", ascending=False)
    elif sort_by == "Date (Oldest)" and "created_at" in df.columns:
        df = df.sort_values("created_at", ascending=True)
    elif sort_by == "Duration (Longest)" and "duration" in df.columns:
        df = df.sort_values("duration", ascending=False)
    elif sort_by == "Duration (Shortest)" and "duration" in df.columns:
        df = df.sort_values("duration", ascending=True)

    total_records = len(df)
    total_pages = max(1, (total_records + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)

    # Ensure current page is valid
    if st.session_state.call_history_page >= total_pages:
        st.session_state.call_history_page = 0

    # Stats row
    st.markdown("### Overview")
    stat_col1, stat_col2, stat_col3, stat_col4, stat_col5 = st.columns(5)

    with stat_col1:
        st.metric("Total Calls", total_records)

    with stat_col2:
        completed = (
            len(df[df["disposition"] == "completed"])
            if "disposition" in df.columns
            else 0
        )
        st.metric("Completed", completed)

    with stat_col3:
        avg_duration = (
            df["duration"].mean() if "duration" in df.columns and len(df) > 0 else 0
        )
        st.metric("Avg Duration", f"{int(avg_duration)}s")

    with stat_col4:
        # Count calls with positive sentiment
        positive = (
            len(df[df.get("sentiment_label") == "positive"])
            if "sentiment_label" in df.columns
            else 0
        )
        st.metric("Positive", positive)

    with stat_col5:
        # Count likely conversions
        likely = (
            len(df[df.get("conversion_label") == "likely"])
            if "conversion_label" in df.columns
            else 0
        )
        st.metric("Likely Convert", likely)

    st.markdown("---")

    # Pagination controls
    pag_col1, pag_col2, pag_col3 = st.columns([1, 3, 1])

    with pag_col1:
        if st.button("← Previous", disabled=st.session_state.call_history_page == 0):
            st.session_state.call_history_page -= 1
            st.rerun()

    with pag_col2:
        st.markdown(
            f"<p style='text-align:center'>Page {st.session_state.call_history_page + 1} of {total_pages} ({total_records} records)</p>",
            unsafe_allow_html=True,
        )

    with pag_col3:
        if st.button(
            "Next →", disabled=st.session_state.call_history_page >= total_pages - 1
        ):
            st.session_state.call_history_page += 1
            st.rerun()

    # Get current page data
    start_idx = st.session_state.call_history_page * ITEMS_PER_PAGE
    end_idx = start_idx + ITEMS_PER_PAGE
    page_df = df.iloc[start_idx:end_idx]

    # Display call records
    st.markdown("### Call Records")

    for idx, row in page_df.iterrows():
        call_id = row.get("id", "N/A")
        phone = row.get("phone", "Unknown")
        duration = row.get("duration", 0)
        disposition = row.get("disposition", "unknown")
        created_at = row.get("created_at")

        # Format date
        if pd.notna(created_at):
            date_str = created_at.strftime("%Y-%m-%d %H:%M")
        else:
            date_str = "N/A"

        # Status color
        status_colors = {
            "completed": "#22c55e",
            "answered": "#22c55e",
            "busy": "#f59e0b",
            "no-answer": "#ef4444",
            "failed": "#ef4444",
            "voicemail": "#8b5cf6",
        }
        status_color = status_colors.get(disposition, "#6b7280")

        # Sentiment indicator
        sentiment = row.get("sentiment_label", "")
        sentiment_emoji = (
            "🟢"
            if sentiment == "positive"
            else "🔴"
            if sentiment == "negative"
            else "🟡"
            if sentiment == "neutral"
            else "⚪"
        )

        # Conversion indicator
        conversion = row.get("conversion_label", "")
        conv_emoji = (
            "🔥" if conversion == "likely" else "⚡" if conversion == "possible" else ""
        )

        # Agent name
        agent_name = agent_dict.get(row.get("bot_id"), "N/A")

        # Campaign name
        campaign_name = campaign_dict.get(row.get("campaign_id"), "N/A")

        with st.expander(
            f"📞 {phone} | {date_str} | {duration}s | {disposition.upper()} {sentiment_emoji}{conv_emoji}"
        ):
            detail_col1, detail_col2, detail_col3 = st.columns(3)

            with detail_col1:
                st.markdown(f"**Call ID:** `{call_id}`")
                st.markdown(f"**Phone:** {phone}")
                st.markdown(f"**Duration:** {duration} seconds")

            with detail_col2:
                st.markdown(
                    f"**Status:** <span style='color:{status_color}'>{disposition}</span>",
                    unsafe_allow_html=True,
                )
                st.markdown(f"**Agent:** {agent_name}")
                st.markdown(f"**Campaign:** {campaign_name}")

            with detail_col3:
                st.markdown(f"**Date:** {date_str}")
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

            # Transcript section
            transcript = row.get("transcript")
            if transcript and pd.notna(transcript):
                st.markdown("---")
                st.markdown("**Transcript:**")
                st.text_area(
                    "",
                    transcript,
                    height=150,
                    disabled=True,
                    key=f"transcript_{call_id}",
                )

                # AI Analytics button
                if not sentiment and ANALYTICS_AVAILABLE:  # No analytics yet
                    if st.button("🤖 Analyze with AI", key=f"analyze_{call_id}"):
                        with st.spinner("Analyzing..."):
                            try:
                                analytics = analyze_call_sync(transcript, duration)

                                # Display results
                                res_col1, res_col2 = st.columns(2)
                                with res_col1:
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
                                with res_col2:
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
                            except Exception as e:
                                st.error(f"Analysis failed: {e}")
                else:
                    # Show existing analytics
                    summary = row.get("call_summary")
                    if summary and pd.notna(summary):
                        st.info(f"**AI Summary:** {summary}")

            # Recording playback
            recording_url = row.get("recording_url")
            recording_path = row.get("recording_path")

            if recording_url and pd.notna(recording_url):
                # SignalWire hosted recording - use proxy endpoint
                st.markdown("---")
                st.markdown("**Recording:**")

                # Extract recording SID from SignalWire URL
                # URL format: https://space.signalwire.com/.../Recordings/{recording_sid}
                try:
                    recording_sid = recording_url.rstrip("/").split("/Recordings/")[-1]
                    # Use our proxy endpoint instead of direct SignalWire URL
                    proxy_url = f"http://3.151.198.109:8080/recordings/{recording_sid}"
                    st.audio(proxy_url, format="audio/mpeg")
                    st.caption(f"[Download Recording]({proxy_url})")
                except Exception as e:
                    st.warning(f"Could not load recording: {e}")
            elif recording_path and pd.notna(recording_path):
                # Local recording file
                from pathlib import Path

                if Path(recording_path).exists():
                    st.markdown("---")
                    st.markdown("**Recording:**")
                    with open(recording_path, "rb") as f:
                        st.audio(f.read(), format="audio/wav")

    # Export section
    st.markdown("---")
    st.markdown("### Export")

    if st.button("📥 Export to CSV"):
        export_df = df.copy()
        if "created_at" in export_df.columns:
            export_df["created_at"] = export_df["created_at"].dt.strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        if "campaign_id" in export_df.columns:
            export_df["campaign_name"] = export_df["campaign_id"].map(campaign_dict)
        if "bot_id" in export_df.columns:
            export_df["agent_name"] = export_df["bot_id"].map(agent_dict)

        csv = export_df.to_csv(index=False)
        st.download_button(
            "Download CSV",
            csv,
            f"call_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "text/csv",
        )

else:
    st.info("No call history records found. Start making calls to see them here!")

# Footer
st.markdown("---")
st.caption("Sonus AI - Call History with AI Analytics")
