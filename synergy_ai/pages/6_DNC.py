"""
DNC (Do Not Call) List Management - NeuralSync
Manage Do Not Call list with import/export and manual entry.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
import io
import csv

from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar

# Apply iOS 18.2 dark mode styling
apply_ios_styling()
render_sidebar("DNC List")

# Page configuration
st.title("Do Not Call (DNC) List")

# Initialize database
db = get_db()

# Tabs for different operations
tab1, tab2, tab3 = st.tabs(["DNC List", "Add Number", "Import/Export"])

# ==================== TAB 1: DNC LIST ====================
with tab1:
    st.markdown("### DNC List")

    # Search functionality
    search_query = st.text_input(
        "Search by phone number",
        placeholder="Enter phone number to search...",
        key="dnc_search"
    )

    # Get DNC list
    dnc_list = db.get_dnc_list()

    if dnc_list:
        df = pd.DataFrame(dnc_list)

        # Apply search filter
        if search_query:
            df = df[df['phone'].str.contains(search_query, case=False, na=False)]

        # Display statistics
        st.metric("Total DNC Numbers", len(df))

        # Display table
        if len(df) > 0:
            # Prepare display DataFrame
            display_df = df.copy()

            # Format added_at
            if 'added_at' in display_df.columns:
                display_df['added_at'] = pd.to_datetime(display_df['added_at'])
                display_df['Date Added'] = display_df['added_at'].dt.strftime('%Y-%m-%d %H:%M:%S')
            else:
                display_df['Date Added'] = 'N/A'

            # Select columns to display
            display_columns = ['phone', 'reason', 'Date Added']
            if 'phone' in display_df.columns and 'reason' in display_df.columns:
                display_df_filtered = display_df[display_columns].copy()
                display_df_filtered.columns = ['Phone', 'Reason', 'Date Added']

                st.dataframe(
                    display_df_filtered,
                    use_container_width=True,
                    hide_index=True,
                    height=400
                )

            # Delete functionality
            st.markdown("### Remove from DNC")

            col1, col2 = st.columns([3, 1])

            with col1:
                # Create dropdown with phone numbers
                phone_options = df['phone'].tolist() if 'phone' in df.columns else []
                selected_phone = st.selectbox(
                    "Select phone number to remove",
                    ["-- Select --"] + phone_options,
                    key="delete_phone"
                )

            with col2:
                st.write("")  # Spacer
                st.write("")  # Spacer
                if st.button("Remove", type="primary", use_container_width=True, key="delete_btn"):
                    if selected_phone != "-- Select --":
                        if db.remove_from_dnc(selected_phone):
                            st.success(f"Removed {selected_phone} from DNC list")
                            st.rerun()
                        else:
                            st.error("Failed to remove number from DNC list")
                    else:
                        st.warning("Please select a phone number to remove")
        else:
            st.info("No DNC numbers found matching your search.")
    else:
        st.info("DNC list is empty. Add numbers using the 'Add Number' tab.")

# ==================== TAB 2: ADD NUMBER ====================
with tab2:
    st.markdown("### Add Number to DNC List")

    with st.form("add_dnc_form", clear_on_submit=True):
        st.write("Enter the phone number and reason to add to the DNC list:")

        col1, col2 = st.columns(2)

        with col1:
            new_phone = st.text_input(
                "Phone Number *",
                placeholder="+1234567890",
                help="Enter phone number in E.164 format (e.g., +1234567890)"
            )

        with col2:
            new_reason = st.text_input(
                "Reason",
                placeholder="Customer request, Complaint, etc.",
                help="Optional reason for adding to DNC list"
            )

        # Submit button
        submitted = st.form_submit_button("Add to DNC List", type="primary", use_container_width=True)

        if submitted:
            if new_phone:
                # Validate phone number format (basic validation)
                if len(new_phone) >= 10:
                    # Check if already in DNC
                    if db.is_dnc(new_phone):
                        st.warning(f"{new_phone} is already in the DNC list")
                    else:
                        # Add to DNC
                        result = db.add_to_dnc(new_phone, new_reason if new_reason else None)
                        if result:
                            st.success(f"Added {new_phone} to DNC list")
                            st.rerun()
                        else:
                            st.error("Failed to add number to DNC list")
                else:
                    st.error("Please enter a valid phone number (at least 10 digits)")
            else:
                st.error("Phone number is required")

# ==================== TAB 3: IMPORT/EXPORT ====================
with tab3:
    st.markdown("### Import/Export DNC List")

    # Export section
    st.markdown("#### Export DNC List")

    dnc_list_export = db.get_dnc_list()

    if dnc_list_export:
        df_export = pd.DataFrame(dnc_list_export)

        # Format for export
        if 'added_at' in df_export.columns:
            df_export['added_at'] = pd.to_datetime(df_export['added_at']).dt.strftime('%Y-%m-%d %H:%M:%S')

        # Select columns for export
        export_columns = ['phone', 'reason', 'added_at']
        df_export_filtered = df_export[export_columns].copy()
        df_export_filtered.columns = ['Phone', 'Reason', 'Date Added']

        # Create CSV
        csv_buffer = io.StringIO()
        df_export_filtered.to_csv(csv_buffer, index=False)

        st.download_button(
            label="Download DNC List (CSV)",
            data=csv_buffer.getvalue(),
            file_name=f"dnc_list_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )

        st.success(f"Ready to export {len(df_export_filtered)} numbers")
    else:
        st.info("No numbers in DNC list to export")

    st.markdown("---")

    # Import section
    st.markdown("#### Import DNC List")

    st.info("""
    **Import Format:**
    - CSV file with columns: `Phone`, `Reason` (optional)
    - Phone numbers should be in E.164 format (e.g., +1234567890)
    - First row should be the header
    - Duplicate numbers will be skipped
    """)

    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=['csv'],
        help="Upload a CSV file with phone numbers to add to DNC list"
    )

    if uploaded_file is not None:
        try:
            # Read CSV
            df_import = pd.read_csv(uploaded_file)

            # Display preview
            st.write("**Preview of uploaded file:**")
            st.dataframe(df_import.head(10), use_container_width=True)

            # Check for required columns
            if 'Phone' in df_import.columns:
                st.success(f"Found {len(df_import)} numbers in the uploaded file")

                # Import button
                if st.button("Import Numbers to DNC List", type="primary", use_container_width=True):
                    imported = 0
                    skipped = 0
                    errors = 0

                    progress_bar = st.progress(0)
                    status_text = st.empty()

                    for idx, row in df_import.iterrows():
                        phone = str(row['Phone']).strip()
                        reason = str(row.get('Reason', '')).strip() if 'Reason' in row else None

                        # Update progress
                        progress = (idx + 1) / len(df_import)
                        progress_bar.progress(progress)
                        status_text.text(f"Processing {idx + 1}/{len(df_import)}: {phone}")

                        # Validate phone number
                        if len(phone) >= 10:
                            # Check if already in DNC
                            if db.is_dnc(phone):
                                skipped += 1
                            else:
                                # Add to DNC
                                result = db.add_to_dnc(phone, reason)
                                if result:
                                    imported += 1
                                else:
                                    errors += 1
                        else:
                            errors += 1

                    progress_bar.empty()
                    status_text.empty()

                    # Show results
                    st.success(f"""
                    **Import Complete!**
                    - Imported: {imported}
                    - Skipped (duplicates): {skipped}
                    - Errors: {errors}
                    """)

                    if imported > 0:
                        st.rerun()
            else:
                st.error("CSV file must have a 'Phone' column")

        except Exception as e:
            st.error(f"Error reading CSV file: {str(e)}")

# Footer
st.markdown("---")
st.caption("NeuralSync - DNC List Management")
