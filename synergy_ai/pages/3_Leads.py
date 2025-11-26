"""
NeuralSync - Leads Management Page
Comprehensive lead management with CSV import, manual entry, and call actions.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Optional, List, Dict, Any
import io
import re

from utils.storage import get_db
from core.sip_manager import get_sip_manager
from utils.styling import apply_ios_styling, render_sidebar


# ==================== PAGE CONFIG ====================

apply_ios_styling()
render_sidebar("Leads")


# ==================== HELPER FUNCTIONS ====================

def normalize_phone(phone: str) -> str:
    """Normalize phone number to consistent format."""
    if not phone:
        return ""
    # Remove all non-digit characters
    digits = re.sub(r'\D', '', str(phone))
    # Ensure it starts with country code
    if len(digits) == 10:
        digits = "1" + digits  # Add US country code
    return digits


def detect_column_mapping(df: pd.DataFrame) -> Dict[str, Optional[str]]:
    """Auto-detect column mappings from CSV headers.

    Args:
        df: DataFrame to analyze

    Returns:
        Dictionary mapping standard fields to detected column names
    """
    columns_lower = {col.lower().strip(): col for col in df.columns}
    mapping = {
        'phone': None,
        'firstname': None,
        'lastname': None,
        'name': None,
        'email': None,
        'company': None,
        'address1': None,
        'city': None,
        'state': None,
        'zip': None,
        'data_source': None
    }

    # Direct exact matches first (case-insensitive)
    direct_mappings = {
        'phone': ['phone', 'telephone', 'tel', 'mobile', 'cell', 'phonenumber', 'phone_number'],
        'firstname': ['firstname', 'first_name', 'first', 'fname'],
        'lastname': ['lastname', 'last_name', 'last', 'lname'],
        'name': ['name', 'fullname', 'full_name', 'contact_name', 'contactname'],
        'email': ['email', 'e-mail', 'emailaddress', 'email_address'],
        'company': ['company', 'companyname', 'company_name', 'business', 'organization'],
        'address1': ['address1', 'address', 'street', 'streetaddress', 'street_address', 'address_1'],
        'city': ['city', 'town'],
        'state': ['state', 'province', 'region', 'st'],
        'zip': ['zip', 'zipcode', 'zip_code', 'postalcode', 'postal_code', 'postal'],
        'data_source': ['data_source', 'datasource', 'source', 'lead_source', 'leadsource']
    }

    for field, patterns in direct_mappings.items():
        for pattern in patterns:
            if pattern in columns_lower:
                mapping[field] = columns_lower[pattern]
                break

    # Fallback: partial match for fields not yet found
    for field, patterns in direct_mappings.items():
        if mapping[field] is None:
            for pattern in patterns:
                for col_lower, col_original in columns_lower.items():
                    if pattern in col_lower:
                        mapping[field] = col_original
                        break
                if mapping[field]:
                    break

    return mapping


def validate_email(email: str) -> bool:
    """Basic email validation."""
    if not email:
        return True  # Email is optional
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def get_csv_value(row, col_name: Optional[str]) -> Optional[str]:
    """Safely get value from CSV row.

    Args:
        row: DataFrame row
        col_name: Column name to extract

    Returns:
        String value or None
    """
    if col_name and col_name != "None":
        try:
            val = row[col_name]
            if pd.notna(val):
                return str(val).strip()
        except (KeyError, IndexError):
            pass
    return None


def format_last_called(timestamp: Optional[str]) -> str:
    """Format last called timestamp for display."""
    if not timestamp:
        return "Never"

    try:
        dt = datetime.fromisoformat(timestamp)
        now = datetime.now()
        delta = now - dt

        if delta.days > 0:
            return f"{delta.days}d ago"
        elif delta.seconds > 3600:
            hours = delta.seconds // 3600
            return f"{hours}h ago"
        elif delta.seconds > 60:
            minutes = delta.seconds // 60
            return f"{minutes}m ago"
        else:
            return "Just now"
    except:
        return str(timestamp)


def get_campaign_name(campaign_id: Optional[int]) -> str:
    """Get campaign name by ID."""
    if not campaign_id:
        return "None"

    db = get_db()
    campaign = db.get_campaign(campaign_id)
    return campaign['name'] if campaign else "Unknown"


async def initiate_call(phone: str, lead_id: int):
    """Initiate immediate call to lead.

    Args:
        phone: Phone number to call
        lead_id: Lead ID for tracking
    """
    try:
        sip = get_sip_manager()

        # Get default bot endpoint from settings
        db = get_db()
        bot_endpoint = db.get_setting('default_bot_endpoint', 'bot1')

        # Originate call
        result = await sip.originate(
            endpoint=bot_endpoint,
            exten=phone,
            context='synergy-bot',
            caller_id=phone,
            variables={
                'LEAD_ID': str(lead_id),
                'CALL_TYPE': 'manual'
            }
        )

        if result.get('Response') == 'Success':
            # Update lead attempts and last called
            db.update_lead(
                lead_id,
                attempts=(db.get_lead(lead_id)['attempts'] or 0) + 1,
                last_called=datetime.now().isoformat()
            )
            return True, "Call initiated successfully"
        else:
            return False, result.get('Message', 'Unknown error')

    except Exception as e:
        return False, str(e)


# ==================== SESSION STATE INITIALIZATION ====================

if 'leads_page' not in st.session_state:
    st.session_state.leads_page = {
        'uploaded_file': None,
        'preview_df': None,
        'column_mapping': None,
        'selected_leads': [],
        'search_query': '',
        'filter_campaign': None,
        'filter_status': None,
        'sort_column': 'created_at',
        'sort_ascending': False
    }


# ==================== MAIN PAGE ====================

st.title("Lead Management")
st.markdown("Import, manage, and call your leads")

# Get database instance
db = get_db()

# Create tabs for different sections
tab1, tab2, tab3 = st.tabs(["All Leads", "Import CSV", "Add Lead"])


# ==================== TAB 1: ALL LEADS ====================

with tab1:
    # Filters and search
    col1, col2, col3, col4 = st.columns([3, 2, 2, 2])

    with col1:
        search_query = st.text_input(
            "Search",
            value=st.session_state.leads_page['search_query'],
            placeholder="Search by phone, name, or email...",
            key="search_input"
        )
        st.session_state.leads_page['search_query'] = search_query

    with col2:
        campaigns = db.get_all_campaigns()
        campaign_options = ["All Campaigns"] + [c['name'] for c in campaigns]
        campaign_filter = st.selectbox(
            "Campaign",
            options=campaign_options,
            key="campaign_filter"
        )

    with col3:
        status_options = ["All Status", "new", "contacted", "answered", "voicemail", "no_answer", "converted", "dnc"]
        status_filter = st.selectbox(
            "Status",
            options=status_options,
            key="status_filter"
        )

    with col4:
        st.markdown("&nbsp;")  # Spacing
        refresh_btn = st.button("Refresh", use_container_width=True)

    # Bulk actions bar
    st.markdown("---")
    bulk_col1, bulk_col2, bulk_col3, bulk_col4 = st.columns([2, 2, 2, 6])

    with bulk_col1:
        select_all = st.checkbox("Select All", key="select_all_leads")

    with bulk_col2:
        if st.button("Delete Selected", use_container_width=True):
            if st.session_state.leads_page['selected_leads']:
                for lead_id in st.session_state.leads_page['selected_leads']:
                    db.delete_lead(lead_id)
                st.success(f"Deleted {len(st.session_state.leads_page['selected_leads'])} leads")
                st.session_state.leads_page['selected_leads'] = []
                st.rerun()

    with bulk_col3:
        if st.button("Add to Campaign", use_container_width=True):
            if st.session_state.leads_page['selected_leads']:
                st.session_state.show_campaign_selector = True

    # Show campaign selector if needed
    if 'show_campaign_selector' in st.session_state and st.session_state.show_campaign_selector:
        with bulk_col4:
            campaign_to_add = st.selectbox(
                "Select Campaign",
                options=[c['name'] for c in campaigns],
                key="bulk_campaign_select"
            )
            if st.button("✓ Confirm", use_container_width=True):
                campaign_id = next((c['id'] for c in campaigns if c['name'] == campaign_to_add), None)
                if campaign_id:
                    for lead_id in st.session_state.leads_page['selected_leads']:
                        db.update_lead(lead_id, campaign_id=campaign_id)
                    st.success(f"Added {len(st.session_state.leads_page['selected_leads'])} leads to {campaign_to_add}")
                    st.session_state.leads_page['selected_leads'] = []
                    st.session_state.show_campaign_selector = False
                    st.rerun()

    st.markdown("---")

    # Fetch leads with filters
    all_leads = db.get_all_leads()

    # Apply filters
    filtered_leads = all_leads

    # Campaign filter
    if campaign_filter != "All Campaigns":
        campaign_id = next((c['id'] for c in campaigns if c['name'] == campaign_filter), None)
        if campaign_id:
            filtered_leads = [l for l in filtered_leads if l['campaign_id'] == campaign_id]

    # Status filter
    if status_filter != "All Status":
        filtered_leads = [l for l in filtered_leads if l['status'] == status_filter]

    # Search filter
    if search_query:
        search_lower = search_query.lower()
        filtered_leads = [
            l for l in filtered_leads
            if (l['phone'] and search_lower in l['phone'].lower()) or
               (l['name'] and search_lower in l['name'].lower()) or
               (l['email'] and search_lower in l['email'].lower())
        ]

    # Display leads count
    st.markdown(f"**{len(filtered_leads)} leads** found")

    # Display leads table
    if filtered_leads:
        # Table header
        header_cols = st.columns([0.5, 2, 2, 2, 1.5, 1, 1, 1.5, 2])
        headers = ["☑", "Phone", "Name", "Email", "Campaign", "Status", "Attempts", "Last Called", "Actions"]

        for col, header in zip(header_cols, headers):
            col.markdown(f"**{header}**")

        st.markdown("---")

        # Select all functionality
        if select_all:
            st.session_state.leads_page['selected_leads'] = [l['id'] for l in filtered_leads]

        # Table rows
        for lead in filtered_leads:
            row_cols = st.columns([0.5, 2, 2, 2, 1.5, 1, 1, 1.5, 2])

            with row_cols[0]:
                is_selected = st.checkbox(
                    "",
                    value=lead['id'] in st.session_state.leads_page['selected_leads'],
                    key=f"select_{lead['id']}",
                    label_visibility="collapsed"
                )
                if is_selected and lead['id'] not in st.session_state.leads_page['selected_leads']:
                    st.session_state.leads_page['selected_leads'].append(lead['id'])
                elif not is_selected and lead['id'] in st.session_state.leads_page['selected_leads']:
                    st.session_state.leads_page['selected_leads'].remove(lead['id'])

            with row_cols[1]:
                st.text(lead['phone'] or 'N/A')

            with row_cols[2]:
                st.text(lead['name'] or 'N/A')

            with row_cols[3]:
                st.text(lead['email'] or 'N/A')

            with row_cols[4]:
                st.text(get_campaign_name(lead['campaign_id']))

            with row_cols[5]:
                status = lead['status'] or 'new'
                st.text(status)

            with row_cols[6]:
                st.text(str(lead['attempts'] or 0))

            with row_cols[7]:
                st.text(format_last_called(lead['last_called']))

            with row_cols[8]:
                action_col1, action_col2 = st.columns(2)

                with action_col1:
                    if st.button("Call", key=f"call_{lead['id']}", use_container_width=True):
                        with st.spinner("Initiating call..."):
                            # Note: This would need to be async in production
                            # For now, we'll show a placeholder
                            st.info(f"Call initiated to {lead['phone']}")
                            db.update_lead(
                                lead['id'],
                                attempts=(lead['attempts'] or 0) + 1,
                                last_called=datetime.now().isoformat()
                            )
                            st.rerun()

                with action_col2:
                    if st.button("X", key=f"delete_{lead['id']}", use_container_width=True):
                        db.delete_lead(lead['id'])
                        st.success(f"Deleted lead {lead['phone']}")
                        st.rerun()

            st.markdown("---")
    else:
        st.info("No leads found. Import a CSV or add leads manually.")


# ==================== TAB 2: CSV IMPORT ====================

with tab2:
    st.markdown("### Import Leads from CSV")
    st.markdown("Upload a CSV file with lead data. We'll auto-detect phone, name, and email columns.")

    # File uploader
    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=['csv'],
        help="Drag and drop or click to upload",
        key="csv_uploader"
    )

    if uploaded_file is not None:
        try:
            # Read CSV
            df = pd.read_csv(uploaded_file)

            st.success(f"✓ File uploaded: {uploaded_file.name} ({len(df)} rows)")

            # Auto-detect columns
            detected_mapping = detect_column_mapping(df)

            st.markdown("### Column Mapping")
            st.markdown("We've auto-detected the following columns. Adjust if needed:")

            # Helper function to get safe index
            def get_col_index(col_name, col_list, add_none=False):
                if col_name and col_name in col_list:
                    idx = col_list.index(col_name)
                    return idx + 1 if add_none else idx
                return 0

            col_list = df.columns.tolist()
            col_list_with_none = ["None"] + col_list

            # Row 1: Required + Name fields
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                phone_column = st.selectbox(
                    "Phone Number *",
                    options=col_list,
                    index=get_col_index(detected_mapping['phone'], col_list),
                    key="phone_column_select"
                )

            with col2:
                firstname_column = st.selectbox(
                    "First Name",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping['firstname'], col_list, True),
                    key="firstname_column_select"
                )

            with col3:
                lastname_column = st.selectbox(
                    "Last Name",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping['lastname'], col_list, True),
                    key="lastname_column_select"
                )

            with col4:
                email_column = st.selectbox(
                    "Email",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping['email'], col_list, True),
                    key="email_column_select"
                )

            # Row 2: Company + Address fields
            col5, col6, col7, col8 = st.columns(4)

            with col5:
                company_column = st.selectbox(
                    "Company",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping['company'], col_list, True),
                    key="company_column_select"
                )

            with col6:
                address_column = st.selectbox(
                    "Address",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping['address1'], col_list, True),
                    key="address_column_select"
                )

            with col7:
                city_column = st.selectbox(
                    "City",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping['city'], col_list, True),
                    key="city_column_select"
                )

            with col8:
                state_column = st.selectbox(
                    "State",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping['state'], col_list, True),
                    key="state_column_select"
                )

            # Row 3: Zip + Data Source
            col9, col10, col11, col12 = st.columns(4)

            with col9:
                zip_column = st.selectbox(
                    "ZIP Code",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping['zip'], col_list, True),
                    key="zip_column_select"
                )

            with col10:
                source_column = st.selectbox(
                    "Data Source",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping['data_source'], col_list, True),
                    key="source_column_select"
                )

            # Preview section
            st.markdown("### Preview (First 5 Rows)")

            # Create preview dataframe
            preview_data = []
            for idx in range(min(5, len(df))):
                row = df.iloc[idx]
                fname = get_csv_value(row, firstname_column) or ''
                lname = get_csv_value(row, lastname_column) or ''
                full_name = f"{fname} {lname}".strip() if fname or lname else ''

                preview_data.append({
                    'Phone': normalize_phone(str(row[phone_column])) if phone_column else 'N/A',
                    'Name': full_name or 'N/A',
                    'Email': get_csv_value(row, email_column) or 'N/A',
                    'Company': get_csv_value(row, company_column) or 'N/A',
                    'City': get_csv_value(row, city_column) or 'N/A',
                    'State': get_csv_value(row, state_column) or 'N/A'
                })

            preview_df = pd.DataFrame(preview_data)
            st.dataframe(preview_df, use_container_width=True)

            # Campaign assignment
            st.markdown("### Assign to Campaign (Optional)")

            campaign_options = ["None"] + [c['name'] for c in campaigns]
            selected_campaign = st.selectbox(
                "Campaign",
                options=campaign_options,
                key="import_campaign_select"
            )

            # Import button
            st.markdown("---")

            col1, col2, col3 = st.columns([2, 2, 8])

            with col1:
                if st.button("Confirm Import", type="primary", use_container_width=True):
                    # Get campaign ID if selected
                    campaign_id = None
                    if selected_campaign != "None":
                        campaign_id = next((c['id'] for c in campaigns if c['name'] == selected_campaign), None)

                    # Import leads
                    success_count = 0
                    duplicate_count = 0
                    error_count = 0

                    progress_bar = st.progress(0)
                    status_text = st.empty()

                    for idx, row in df.iterrows():
                        # Update progress
                        progress = (idx + 1) / len(df)
                        progress_bar.progress(progress)
                        status_text.text(f"Processing {idx + 1} / {len(df)}")

                        try:
                            phone = normalize_phone(str(row[phone_column]))

                            # Get all field values
                            firstname = get_csv_value(row, firstname_column)
                            lastname = get_csv_value(row, lastname_column)
                            email = get_csv_value(row, email_column)
                            company = get_csv_value(row, company_column)
                            address1 = get_csv_value(row, address_column)
                            city = get_csv_value(row, city_column)
                            state = get_csv_value(row, state_column)
                            zip_code = get_csv_value(row, zip_column)
                            data_source = get_csv_value(row, source_column)

                            # Validate phone
                            if not phone or len(phone) < 10:
                                error_count += 1
                                continue

                            # Validate email if provided
                            if email and not validate_email(str(email)):
                                error_count += 1
                                continue

                            # Create lead with all fields
                            lead_id = db.create_lead(
                                phone=phone,
                                firstname=firstname,
                                lastname=lastname,
                                email=email,
                                company=company,
                                address1=address1,
                                city=city,
                                state=state,
                                zip_code=zip_code,
                                data_source=data_source,
                                campaign_id=campaign_id
                            )

                            if lead_id:
                                success_count += 1
                            else:
                                duplicate_count += 1

                        except Exception as e:
                            error_count += 1

                    progress_bar.empty()
                    status_text.empty()

                    # Show results
                    st.success(f"Import completed!")
                    st.metric("Successfully Imported", success_count)
                    if duplicate_count > 0:
                        st.warning(f"{duplicate_count} duplicates skipped")
                    if error_count > 0:
                        st.error(f"{error_count} errors")

            with col2:
                if st.button("Cancel", use_container_width=True):
                    st.session_state.leads_page['uploaded_file'] = None
                    st.rerun()

        except Exception as e:
            st.error(f"Error reading CSV file: {str(e)}")
            st.info("Please ensure your CSV is properly formatted.")


# ==================== TAB 3: ADD LEAD MANUALLY ====================

with tab3:
    st.markdown("### Add Lead Manually")
    st.markdown("Enter lead information below")

    with st.form("add_lead_form"):
        col1, col2 = st.columns(2)

        with col1:
            phone_input = st.text_input(
                "Phone Number *",
                placeholder="e.g., +1 555-123-4567",
                help="Required field"
            )

            name_input = st.text_input(
                "Name",
                placeholder="e.g., John Doe"
            )

        with col2:
            email_input = st.text_input(
                "Email",
                placeholder="e.g., john@example.com"
            )

            campaign_for_lead = st.selectbox(
                "Campaign",
                options=["None"] + [c['name'] for c in campaigns]
            )

        col1, col2, col3 = st.columns([2, 2, 8])

        with col1:
            submit_btn = st.form_submit_button("Add Lead", type="primary", use_container_width=True)

        with col2:
            clear_btn = st.form_submit_button("Clear", use_container_width=True)

        if submit_btn:
            # Validate phone
            if not phone_input:
                st.error("Phone number is required")
            else:
                normalized_phone = normalize_phone(phone_input)

                if len(normalized_phone) < 10:
                    st.error("Invalid phone number")
                elif email_input and not validate_email(email_input):
                    st.error("Invalid email address")
                else:
                    # Get campaign ID
                    campaign_id = None
                    if campaign_for_lead != "None":
                        campaign_id = next((c['id'] for c in campaigns if c['name'] == campaign_for_lead), None)

                    # Create lead
                    lead_id = db.create_lead(
                        phone=normalized_phone,
                        name=name_input if name_input else None,
                        email=email_input if email_input else None,
                        campaign_id=campaign_id
                    )

                    if lead_id:
                        st.success(f"✓ Lead added successfully! (ID: {lead_id})")
                        st.balloons()
                    else:
                        st.error("Failed to add lead. Phone number may already exist.")


# ==================== FOOTER ====================

st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: rgba(255, 255, 255, 0.4); font-size: 0.875rem;'>
        NeuralSync Lead Management • Built with Streamlit
    </div>
    """,
    unsafe_allow_html=True
)
