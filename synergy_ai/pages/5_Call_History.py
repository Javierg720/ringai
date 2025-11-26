"""
Call History Page - NeuralSync
Searchable call history with filters, recording playback, and transcript viewing.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import io

from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar

# Apply iOS 18.2 dark mode styling
apply_ios_styling()
render_sidebar("Call History")

# Page configuration
st.title("Call History")

# Initialize database
db = get_db()

# Get all campaigns for filter dropdown
campaigns = db.get_all_campaigns()
campaign_dict = {c['id']: c['name'] for c in campaigns}

# Get all agents for filter dropdown
agents = db.get_all_agents()
agent_dict = {a['id']: a['name'] for a in agents}

# Filters section
st.markdown("### Filters")

col1, col2, col3, col4 = st.columns(4)

with col1:
    # Date range filter
    date_start = st.date_input(
        "Start Date",
        value=datetime.now() - timedelta(days=7),
        help="Filter calls from this date"
    )

with col2:
    date_end = st.date_input(
        "End Date",
        value=datetime.now(),
        help="Filter calls until this date"
    )

with col3:
    # Disposition filter
    disposition_options = ["All", "answered", "no_answer", "voicemail", "busy", "failed"]
    selected_disposition = st.selectbox(
        "Disposition",
        disposition_options,
        help="Filter by call outcome"
    )

with col4:
    # Campaign filter
    campaign_options = ["All"] + [c['name'] for c in campaigns]
    selected_campaign = st.selectbox(
        "Campaign",
        campaign_options,
        help="Filter by campaign"
    )

# Search box
search_query = st.text_input(
    "Search by phone number",
    placeholder="Enter phone number...",
    help="Search for specific phone number"
)

# Get call history data
call_history = db.get_call_history(limit=1000)

# Convert to DataFrame for easier filtering
if call_history:
    df = pd.DataFrame(call_history)

    # Apply filters
    if selected_disposition != "All":
        df = df[df['disposition'] == selected_disposition]

    if selected_campaign != "All":
        campaign_id = next((c['id'] for c in campaigns if c['name'] == selected_campaign), None)
        if campaign_id:
            df = df[df['campaign_id'] == campaign_id]

    # Date filtering
    if 'created_at' in df.columns:
        df['created_at'] = pd.to_datetime(df['created_at'])
        df = df[
            (df['created_at'].dt.date >= date_start) &
            (df['created_at'].dt.date <= date_end)
        ]

    # Search filter
    if search_query:
        df = df[df['phone'].str.contains(search_query, case=False, na=False)]

    # Display statistics
    st.markdown("### Statistics")
    stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)

    with stat_col1:
        st.metric("Total Calls", len(df))

    with stat_col2:
        answered = len(df[df['disposition'] == 'answered']) if 'disposition' in df.columns else 0
        st.metric("Answered", answered)

    with stat_col3:
        avg_duration = df['duration'].mean() if 'duration' in df.columns and len(df) > 0 else 0
        st.metric("Avg Duration", f"{int(avg_duration)}s")

    with stat_col4:
        with_recordings = len(df[df['recording_path'].notna()]) if 'recording_path' in df.columns else 0
        st.metric("With Recordings", with_recordings)

    # Export button
    st.markdown("### Export")
    col_export1, col_export2 = st.columns([1, 5])

    with col_export1:
        if st.button("Export to CSV", use_container_width=True):
            # Create CSV
            csv_buffer = io.StringIO()
            export_df = df.copy()

            # Format columns for export
            if 'created_at' in export_df.columns:
                export_df['created_at'] = export_df['created_at'].dt.strftime('%Y-%m-%d %H:%M:%S')

            # Add campaign and agent names
            if 'campaign_id' in export_df.columns:
                export_df['campaign_name'] = export_df['campaign_id'].map(campaign_dict)
            if 'bot_id' in export_df.columns:
                export_df['agent_name'] = export_df['bot_id'].map(agent_dict)

            export_df.to_csv(csv_buffer, index=False)

            st.download_button(
                label="Download CSV",
                data=csv_buffer.getvalue(),
                file_name=f"call_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )

    # Call history table
    st.markdown("### Call Records")

    if len(df) > 0:
        # Prepare display DataFrame
        display_df = df.copy()

        # Format created_at
        if 'created_at' in display_df.columns:
            display_df['Date'] = display_df['created_at'].dt.strftime('%Y-%m-%d %H:%M:%S')
        else:
            display_df['Date'] = 'N/A'

        # Add campaign name
        if 'campaign_id' in display_df.columns:
            display_df['Campaign'] = display_df['campaign_id'].map(campaign_dict).fillna('N/A')
        else:
            display_df['Campaign'] = 'N/A'

        # Add agent name
        if 'bot_id' in display_df.columns:
            display_df['Agent'] = display_df['bot_id'].map(agent_dict).fillna('N/A')
        else:
            display_df['Agent'] = 'N/A'

        # Format duration
        if 'duration' in display_df.columns:
            display_df['Duration'] = display_df['duration'].apply(lambda x: f"{int(x)}s" if pd.notna(x) else '0s')
        else:
            display_df['Duration'] = '0s'

        # Select columns to display
        display_columns = ['Date', 'phone', 'Duration', 'disposition', 'Agent', 'Campaign']
        display_df_filtered = display_df[display_columns].copy()
        display_df_filtered.columns = ['Date', 'Phone', 'Duration', 'Disposition', 'Agent', 'Campaign']

        # Display the table
        st.dataframe(
            display_df_filtered,
            use_container_width=True,
            hide_index=True,
            height=400
        )

        # Row selection for transcript/recording
        st.markdown("### View Details")

        # Create selection dropdown with phone numbers and dates
        call_options = []
        for idx, row in df.iterrows():
            date_str = row['created_at'].strftime('%Y-%m-%d %H:%M:%S') if 'created_at' in row and pd.notna(row['created_at']) else 'N/A'
            phone = row['phone'] if 'phone' in row else 'N/A'
            call_options.append(f"{date_str} - {phone}")

        if call_options:
            selected_call = st.selectbox(
                "Select a call to view details",
                ["-- Select a call --"] + call_options,
                help="Choose a call to view transcript and recording"
            )

            if selected_call != "-- Select a call --":
                # Get the selected index
                selected_idx = call_options.index(selected_call)
                selected_row = df.iloc[selected_idx]

                # Display call details
                st.markdown("#### Call Information")

                detail_col1, detail_col2, detail_col3 = st.columns(3)

                with detail_col1:
                    st.write(f"**Phone:** {selected_row['phone']}")
                    st.write(f"**Duration:** {selected_row['duration']}s")

                with detail_col2:
                    st.write(f"**Disposition:** {selected_row['disposition']}")
                    campaign_name = campaign_dict.get(selected_row['campaign_id'], 'N/A')
                    st.write(f"**Campaign:** {campaign_name}")

                with detail_col3:
                    agent_name = agent_dict.get(selected_row['bot_id'], 'N/A')
                    st.write(f"**Agent:** {agent_name}")
                    date_str = selected_row['created_at'].strftime('%Y-%m-%d %H:%M:%S') if pd.notna(selected_row['created_at']) else 'N/A'
                    st.write(f"**Date:** {date_str}")

                # Recording playback
                if pd.notna(selected_row.get('recording_path')):
                    st.markdown("#### Recording")
                    recording_path = selected_row['recording_path']

                    # Check if file exists
                    from pathlib import Path
                    if Path(recording_path).exists():
                        with open(recording_path, 'rb') as audio_file:
                            audio_bytes = audio_file.read()
                            st.audio(audio_bytes, format='audio/wav')
                    else:
                        st.warning(f"Recording file not found: {recording_path}")
                else:
                    st.info("No recording available for this call")

                # Transcript
                if pd.notna(selected_row.get('transcript')):
                    st.markdown("#### Transcript")
                    transcript = selected_row['transcript']

                    # Display in a text area for easy copying
                    st.text_area(
                        "Full Transcript",
                        transcript,
                        height=300,
                        disabled=True
                    )
                else:
                    st.info("No transcript available for this call")
    else:
        st.info("No calls found matching the selected filters.")

else:
    st.info("No call history records found. Make some calls to see them here!")

# Footer
st.markdown("---")
st.caption("NeuralSync - Call History Management")
