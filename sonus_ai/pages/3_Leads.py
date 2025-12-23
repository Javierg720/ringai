"""
Sonus AI - Leads Management Page
Comprehensive lead management with CSV import, manual entry, and call actions.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Optional, List, Dict, Any
import io
import re
import logging

# Configure logging for detailed error tracking
logger = logging.getLogger(__name__)

from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar


# ==================== ERROR HANDLING UTILITIES ====================


def get_call_error_details(error: Exception) -> tuple:
    """
    Parse call-related errors and return user-friendly message with error code.

    Returns:
        tuple: (user_message, error_code, suggestion)
    """
    error_str = str(error).lower()
    error_type = type(error).__name__

    # AMI/Asterisk connection errors
    if "connection" in error_str or "refused" in error_str:
        return (
            "Cannot connect to phone system",
            "ERR_AMI_CONN",
            "Check that Asterisk is running and AMI is configured.",
        )
    if "timeout" in error_str:
        return (
            "Phone system connection timed out",
            "ERR_AMI_TIMEOUT",
            "The phone system may be overloaded. Try again in a moment.",
        )
    if "authentication" in error_str or "login" in error_str:
        return (
            "Phone system authentication failed",
            "ERR_AMI_AUTH",
            "Check AMI credentials in configuration.",
        )

    # Call origination errors
    if "channel" in error_str or "trunk" in error_str:
        return (
            "No available phone lines",
            "ERR_NO_CHANNEL",
            "All phone lines are busy. Try again later.",
        )
    if "invalid" in error_str and "number" in error_str:
        return (
            "Invalid phone number format",
            "ERR_INVALID_PHONE",
            "Check that the phone number is correct.",
        )

    # Import errors
    if "import" in error_str or "module" in error_str:
        return (
            "Phone system module not available",
            "ERR_IMPORT",
            "The Asterisk integration may not be properly installed.",
        )

    # Generic fallback
    return (
        "Call could not be initiated",
        f"ERR_CALL_{error_type.upper()[:8]}",
        "Check the system logs for more details.",
    )


def show_call_error(error: Exception, phone: str):
    """Display user-friendly call error with logging."""
    user_msg, error_code, suggestion = get_call_error_details(error)

    # Log detailed error for debugging
    logger.error(
        f"[{error_code}] Call to {phone} failed: {type(error).__name__}: {error}"
    )

    st.error(
        f"{user_msg}\n\n`Error code: {error_code}`\n\n**Suggestion:** {suggestion}"
    )


def show_import_error(error: Exception, context: str = "CSV import"):
    """Display user-friendly import error with logging."""
    error_str = str(error).lower()

    if "encoding" in error_str or "decode" in error_str:
        user_msg = "File encoding not supported"
        error_code = "ERR_CSV_ENCODING"
        suggestion = "Save your CSV file with UTF-8 encoding and try again."
    elif "empty" in error_str:
        user_msg = "CSV file appears to be empty"
        error_code = "ERR_CSV_EMPTY"
        suggestion = "Ensure your file contains data rows."
    elif "parse" in error_str or "column" in error_str:
        user_msg = "CSV structure could not be parsed"
        error_code = "ERR_CSV_PARSE"
        suggestion = "Check that the file is a valid CSV with proper delimiters."
    elif "memory" in error_str:
        user_msg = "File is too large to process"
        error_code = "ERR_CSV_SIZE"
        suggestion = (
            "Split your file into smaller chunks (max 50,000 rows recommended)."
        )
    else:
        user_msg = "Error reading CSV file"
        error_code = "ERR_CSV_GEN"
        suggestion = "Ensure your CSV is properly formatted with headers."

    logger.error(f"[{error_code}] {context}: {type(error).__name__}: {error}")
    st.error(
        f"{user_msg}\n\n`Error code: {error_code}`\n\n**Suggestion:** {suggestion}"
    )


# ==================== PAGE CONFIG ====================

apply_ios_styling()
render_sidebar("Leads")


# ==================== HELPER FUNCTIONS ====================


def normalize_phone(phone: str) -> str:
    """Normalize phone number to consistent format."""
    if not phone:
        return ""
    # Remove all non-digit characters
    digits = re.sub(r"\D", "", str(phone))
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
        "phone": None,
        "firstname": None,
        "lastname": None,
        "name": None,
        "email": None,
        "company": None,
        "address1": None,
        "city": None,
        "state": None,
        "zip": None,
        "data_source": None,
    }

    # Direct exact matches first (case-insensitive)
    direct_mappings = {
        "phone": [
            "phone",
            "telephone",
            "tel",
            "mobile",
            "cell",
            "phonenumber",
            "phone_number",
        ],
        "firstname": ["firstname", "first_name", "first", "fname"],
        "lastname": ["lastname", "last_name", "last", "lname"],
        "name": ["name", "fullname", "full_name", "contact_name", "contactname"],
        "email": ["email", "e-mail", "emailaddress", "email_address"],
        "company": [
            "company",
            "companyname",
            "company_name",
            "business",
            "organization",
        ],
        "address1": [
            "address1",
            "address",
            "street",
            "streetaddress",
            "street_address",
            "address_1",
        ],
        "city": ["city", "town"],
        "state": ["state", "province", "region", "st"],
        "zip": ["zip", "zipcode", "zip_code", "postalcode", "postal_code", "postal"],
        "data_source": [
            "data_source",
            "datasource",
            "source",
            "lead_source",
            "leadsource",
        ],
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
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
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
    return campaign["name"] if campaign else "Unknown"


async def initiate_call(phone: str, lead_id: int, agent_id: int = None):
    """Initiate immediate call to lead via Asterisk/VoIP Studio.

    Args:
        phone: Phone number to call
        lead_id: Lead ID for tracking
        agent_id: Optional agent ID for the call
    """
    try:
        from core.asterisk_ami import get_ami_client

        ami = await get_ami_client()
        db = get_db()

        # Format phone number
        clean_phone = re.sub(r"\D", "", phone)
        if len(clean_phone) == 10:
            clean_phone = "1" + clean_phone

        # Get caller ID from config
        caller_id = "+13056024475"

        # Originate call via Asterisk AMI to bot extension 9092
        result = await ami.originate_call(
            destination=clean_phone,
            caller_id=caller_id,
            extension="9092",
            context="audiosocket-dial",
            variables={
                "LEAD_ID": str(lead_id),
                "CALL_TYPE": "manual",
                "agent_id": str(agent_id) if agent_id else "",
            },
        )

        if result.get("Response") == "Success":
            # Update lead attempts and last called
            db.update_lead(
                lead_id,
                attempts=(db.get_lead(lead_id)["attempts"] or 0) + 1,
                last_called=datetime.now().isoformat(),
            )
            return True, f"Call initiated via VoIP Studio"
        else:
            return False, result.get("Message", "Unknown error")

    except Exception as e:
        return False, str(e)


# ==================== SESSION STATE INITIALIZATION ====================

if "leads_page" not in st.session_state:
    st.session_state.leads_page = {
        "uploaded_file": None,
        "preview_df": None,
        "column_mapping": None,
        "selected_leads": [],
        "search_query": "",
        "filter_campaign": None,
        "filter_status": None,
        "sort_column": "created_at",
        "sort_ascending": False,
        "current_page": 1,
        "selected_agent_id": None,  # Agent to use for manual calls
    }

# Pagination settings
LEADS_PER_PAGE = 300


# ==================== MAIN PAGE ====================

st.markdown('<h1 style="color: #007AFF;">Lead Management</h1>', unsafe_allow_html=True)
st.markdown("Import, manage, and call your leads")

# Get database instance
db = get_db()

# Create tabs for different sections
tab1, tab2, tab3 = st.tabs(["All Leads", "Import CSV", "Add Lead"])


# ==================== EDIT LEAD DIALOG ====================


@st.dialog("Edit Lead")
def edit_lead_dialog(lead_id):
    lead_to_edit = db.get_lead(lead_id)
    if not lead_to_edit:
        logger.warning(
            f"[ERR_LEAD_404] Attempted to edit non-existent lead ID: {lead_id}"
        )
        st.error(
            "Lead not found. It may have been deleted.\n\n`Error code: ERR_LEAD_404`\n\n**Suggestion:** Refresh the page to see current leads."
        )
        return

    edit_col1, edit_col2 = st.columns(2)

    with edit_col1:
        edit_phone = st.text_input("Phone *", value=lead_to_edit["phone"] or "")
        edit_firstname = st.text_input(
            "First Name", value=lead_to_edit.get("firstname") or ""
        )
        edit_lastname = st.text_input(
            "Last Name", value=lead_to_edit.get("lastname") or ""
        )
        edit_email = st.text_input("Email", value=lead_to_edit["email"] or "")
        edit_company = st.text_input("Company", value=lead_to_edit.get("company") or "")

    with edit_col2:
        status_list = [
            "new",
            "pending",
            "called",
            "contacted",
            "answered",
            "voicemail",
            "no_answer",
            "converted",
            "dnc",
        ]
        current_status = lead_to_edit["status"] or "new"
        if current_status not in status_list:
            status_list.append(current_status)
        edit_status = st.selectbox(
            "Status",
            options=status_list,
            index=status_list.index(current_status),
        )
        edit_city = st.text_input("City", value=lead_to_edit.get("city") or "")
        edit_state = st.text_input("State", value=lead_to_edit.get("state") or "")
        edit_zip = st.text_input("ZIP", value=lead_to_edit.get("zip") or "")

    btn_col1, btn_col2 = st.columns(2)

    with btn_col1:
        if st.button("Save", type="primary", use_container_width=True):
            if edit_phone:
                db.update_lead(
                    lead_id,
                    phone=normalize_phone(edit_phone),
                    firstname=edit_firstname if edit_firstname else None,
                    lastname=edit_lastname if edit_lastname else None,
                    email=edit_email if edit_email else None,
                    company=edit_company if edit_company else None,
                    status=edit_status,
                    city=edit_city if edit_city else None,
                    state=edit_state if edit_state else None,
                    zip=edit_zip if edit_zip else None,
                )
                st.session_state.editing_lead_id = None
                st.rerun()
            else:
                st.error(
                    "Phone number is required.\n\n`Error code: ERR_VAL_PHONE`\n\n**Suggestion:** Enter a valid phone number to save the lead."
                )

    with btn_col2:
        if st.button("Cancel", use_container_width=True):
            st.session_state.editing_lead_id = None
            st.rerun()


# ==================== TAB 1: ALL LEADS ====================

with tab1:
    # Show edit dialog if editing
    if "editing_lead_id" in st.session_state and st.session_state.editing_lead_id:
        edit_lead_dialog(st.session_state.editing_lead_id)

    # Filters row 1
    col1, col2, col3, col4, col5 = st.columns([3, 2, 2, 1.5, 1.5])

    with col1:
        search_query = st.text_input(
            "Search",
            value=st.session_state.leads_page["search_query"],
            placeholder="Search by phone, name, or email...",
            key="search_input",
        )
        st.session_state.leads_page["search_query"] = search_query

    with col2:
        campaigns = db.get_all_campaigns()
        campaign_options = ["All Campaigns"] + [c["name"] for c in campaigns]
        campaign_filter = st.selectbox(
            "Campaign", options=campaign_options, key="campaign_filter"
        )

    with col3:
        status_options = [
            "All Status",
            "new",
            "pending",
            "called",
            "contacted",
            "answered",
            "voicemail",
            "no_answer",
            "converted",
            "dnc",
        ]
        status_filter = st.selectbox(
            "Status", options=status_options, key="status_filter"
        )

    with col4:
        attempts_options = ["All Attempts", "0 (Never called)", "1+", "2+", "3+", "5+"]
        attempts_filter = st.selectbox(
            "Attempts", options=attempts_options, key="attempts_filter"
        )

    with col5:
        st.markdown("&nbsp;")
        refresh_btn = st.button("Refresh", use_container_width=True)

    # Agent selector for manual calls
    agents = db.get_all_agents()
    if agents:
        agent_col1, agent_col2 = st.columns([2, 10])
        with agent_col1:
            agent_options = {agent["name"]: agent["id"] for agent in agents}
            agent_names = list(agent_options.keys())

            # Get current selection index
            current_agent_id = st.session_state.leads_page.get("selected_agent_id")
            default_idx = 0
            if current_agent_id:
                for i, agent in enumerate(agents):
                    if agent["id"] == current_agent_id:
                        default_idx = i
                        break

            selected_agent_name = st.selectbox(
                "Agent for Calls",
                options=agent_names,
                index=default_idx,
                key="agent_selector",
                help="Select which AI agent to use when making manual calls",
            )
            st.session_state.leads_page["selected_agent_id"] = agent_options[
                selected_agent_name
            ]

    # Bulk actions bar
    st.markdown("---")
    bulk_col1, bulk_col2, bulk_col3, bulk_col4, bulk_col5 = st.columns([2, 2, 2, 2, 4])

    with bulk_col1:
        select_all = st.checkbox("Select All", key="select_all_leads")

    with bulk_col2:
        if st.button("Delete Selected", use_container_width=True):
            if st.session_state.leads_page["selected_leads"]:
                deleted_count = len(st.session_state.leads_page["selected_leads"])
                for lead_id in st.session_state.leads_page["selected_leads"]:
                    db.delete_lead(lead_id)
                st.toast(f"Deleted {deleted_count} leads")
                st.session_state.leads_page["selected_leads"] = []
                st.rerun()

    with bulk_col3:
        if st.button("Reset to New", use_container_width=True):
            if st.session_state.leads_page["selected_leads"]:
                reset_count = len(st.session_state.leads_page["selected_leads"])
                for lead_id in st.session_state.leads_page["selected_leads"]:
                    db.update_lead(lead_id, status="new", attempts=0)
                st.toast(f"Reset {reset_count} leads to 'new' status")
                st.session_state.leads_page["selected_leads"] = []
                st.rerun()
            else:
                st.warning(
                    "No leads selected. Select leads using the checkboxes first."
                )

    with bulk_col4:
        if st.button("Add to Campaign", use_container_width=True):
            if st.session_state.leads_page["selected_leads"]:
                st.session_state.show_campaign_selector = True

    # Show campaign selector if needed
    if (
        "show_campaign_selector" in st.session_state
        and st.session_state.show_campaign_selector
    ):
        with bulk_col5:
            campaign_to_add = st.selectbox(
                "Select Campaign",
                options=[c["name"] for c in campaigns],
                key="bulk_campaign_select",
            )
            if st.button("Confirm", use_container_width=True):
                campaign_id = next(
                    (c["id"] for c in campaigns if c["name"] == campaign_to_add), None
                )
                if campaign_id:
                    for lead_id in st.session_state.leads_page["selected_leads"]:
                        db.update_lead(lead_id, campaign_id=campaign_id)
                    added_count = len(st.session_state.leads_page["selected_leads"])
                    st.toast(f"Added {added_count} leads to {campaign_to_add}")
                    st.session_state.leads_page["selected_leads"] = []
                    st.session_state.show_campaign_selector = False
                    st.rerun()

    st.markdown("---")

    # Fetch leads with filters
    all_leads = db.get_all_leads()

    # Apply filters
    filtered_leads = all_leads

    # Campaign filter
    if campaign_filter != "All Campaigns":
        campaign_id = next(
            (c["id"] for c in campaigns if c["name"] == campaign_filter), None
        )
        if campaign_id:
            filtered_leads = [
                l for l in filtered_leads if l["campaign_id"] == campaign_id
            ]

    # Status filter
    if status_filter != "All Status":
        filtered_leads = [l for l in filtered_leads if l["status"] == status_filter]

    # Attempts filter
    if attempts_filter != "All Attempts":
        if attempts_filter == "0 (Never called)":
            filtered_leads = [l for l in filtered_leads if (l["attempts"] or 0) == 0]
        elif attempts_filter == "1+":
            filtered_leads = [l for l in filtered_leads if (l["attempts"] or 0) >= 1]
        elif attempts_filter == "2+":
            filtered_leads = [l for l in filtered_leads if (l["attempts"] or 0) >= 2]
        elif attempts_filter == "3+":
            filtered_leads = [l for l in filtered_leads if (l["attempts"] or 0) >= 3]
        elif attempts_filter == "5+":
            filtered_leads = [l for l in filtered_leads if (l["attempts"] or 0) >= 5]

    # Search filter
    if search_query:
        search_lower = search_query.lower()
        filtered_leads = [
            l
            for l in filtered_leads
            if (l["phone"] and search_lower in l["phone"].lower())
            or (l.get("firstname") and search_lower in l.get("firstname", "").lower())
            or (l.get("lastname") and search_lower in l.get("lastname", "").lower())
            or (l["email"] and search_lower in l["email"].lower())
        ]

    # Pagination calculations
    total_leads = len(filtered_leads)
    total_pages = max(1, (total_leads + LEADS_PER_PAGE - 1) // LEADS_PER_PAGE)

    # Initialize current_page if not exists (for existing sessions)
    if "current_page" not in st.session_state.leads_page:
        st.session_state.leads_page["current_page"] = 1

    # Ensure current page is valid
    if st.session_state.leads_page["current_page"] > total_pages:
        st.session_state.leads_page["current_page"] = 1

    current_page = st.session_state.leads_page["current_page"]
    start_idx = (current_page - 1) * LEADS_PER_PAGE
    end_idx = min(start_idx + LEADS_PER_PAGE, total_leads)

    # Get leads for current page
    page_leads = filtered_leads[start_idx:end_idx]

    # Display leads count and pagination info
    if total_leads > 0:
        st.markdown(
            f"**{total_leads} leads** found — Showing {start_idx + 1}-{end_idx} (Page {current_page} of {total_pages})"
        )
    else:
        st.markdown(f"**0 leads** found")

    # Pagination controls
    if total_pages > 1:
        page_col1, page_col2, page_col3, page_col4, page_col5 = st.columns(
            [1, 1, 2, 1, 1]
        )

        with page_col1:
            if st.button(
                "⏮ First", use_container_width=True, disabled=(current_page == 1)
            ):
                st.session_state.leads_page["current_page"] = 1
                st.rerun()

        with page_col2:
            if st.button(
                "◀ Prev", use_container_width=True, disabled=(current_page == 1)
            ):
                st.session_state.leads_page["current_page"] = current_page - 1
                st.rerun()

        with page_col3:
            # Page number input
            new_page = st.number_input(
                "Page",
                min_value=1,
                max_value=total_pages,
                value=current_page,
                key="page_input",
                label_visibility="collapsed",
            )
            if new_page != current_page:
                st.session_state.leads_page["current_page"] = new_page
                st.rerun()

        with page_col4:
            if st.button(
                "Next ▶",
                use_container_width=True,
                disabled=(current_page == total_pages),
            ):
                st.session_state.leads_page["current_page"] = current_page + 1
                st.rerun()

        with page_col5:
            if st.button(
                "Last ⏭",
                use_container_width=True,
                disabled=(current_page == total_pages),
            ):
                st.session_state.leads_page["current_page"] = total_pages
                st.rerun()

    # Display leads table
    if page_leads:
        # Table header
        header_cols = st.columns([0.5, 2, 1.5, 1.5, 2, 1.5, 1, 1, 1.5, 2.5])
        headers = [
            "☑",
            "Phone",
            "First Name",
            "Last Name",
            "Email",
            "Campaign",
            "Status",
            "Attempts",
            "Last Called",
            "Actions",
        ]

        for col, header in zip(header_cols, headers):
            col.markdown(f"**{header}**")

        st.markdown("---")

        # Select all functionality (only selects current page)
        if select_all:
            st.session_state.leads_page["selected_leads"] = [
                l["id"] for l in page_leads
            ]

        # Table rows (paginated)
        for lead in page_leads:
            row_cols = st.columns([0.5, 2, 1.5, 1.5, 2, 1.5, 1, 1, 1.5, 2.5])

            with row_cols[0]:
                is_selected = st.checkbox(
                    "Select",
                    value=lead["id"] in st.session_state.leads_page["selected_leads"],
                    key=f"select_{lead['id']}",
                    label_visibility="collapsed",
                )
                if (
                    is_selected
                    and lead["id"] not in st.session_state.leads_page["selected_leads"]
                ):
                    st.session_state.leads_page["selected_leads"].append(lead["id"])
                elif (
                    not is_selected
                    and lead["id"] in st.session_state.leads_page["selected_leads"]
                ):
                    st.session_state.leads_page["selected_leads"].remove(lead["id"])

            with row_cols[1]:
                st.text(lead["phone"] or "N/A")

            with row_cols[2]:
                st.text(lead.get("firstname") or "N/A")

            with row_cols[3]:
                st.text(lead.get("lastname") or "N/A")

            with row_cols[4]:
                st.text(lead["email"] or "N/A")

            with row_cols[5]:
                st.text(get_campaign_name(lead["campaign_id"]))

            with row_cols[6]:
                status = lead["status"] or "new"
                st.text(status)

            with row_cols[7]:
                st.text(str(lead["attempts"] or 0))

            with row_cols[8]:
                st.text(format_last_called(lead["last_called"]))

            with row_cols[9]:
                action_col1, action_col2 = st.columns(2)

                with action_col1:
                    if st.button(
                        "📞 Call", key=f"call_{lead['id']}", use_container_width=True
                    ):
                        with st.spinner("Initiating call..."):
                            try:
                                import asyncio

                                # Format phone number to E.164
                                phone = lead["phone"].strip()
                                phone = (
                                    phone.replace("-", "")
                                    .replace(" ", "")
                                    .replace("(", "")
                                    .replace(")", "")
                                    .replace(".", "")
                                )
                                if not phone.startswith("+"):
                                    if phone.startswith("1") and len(phone) == 11:
                                        phone = "+" + phone  # Already has country code
                                    else:
                                        phone = "+1" + phone  # Add country code

                                # Get Asterisk AMI and originate call via VoIP Studio
                                from core.asterisk_ami import get_ami_client

                                # Run async call in sync context
                                loop = asyncio.new_event_loop()
                                asyncio.set_event_loop(loop)

                                # Get selected agent_id for the call
                                agent_id = st.session_state.leads_page.get(
                                    "selected_agent_id"
                                )

                                # Get AMI client
                                ami = loop.run_until_complete(get_ami_client())

                                result = loop.run_until_complete(
                                    ami.originate_call(
                                        destination=phone.replace("+", ""),
                                        caller_id="+13056024475",
                                        extension="9092",
                                        context="audiosocket-dial",
                                        variables={
                                            "lead_id": str(lead["id"]),
                                            "lead_name": lead.get(
                                                "name", lead.get("first_name", "")
                                            ),
                                            "agent_id": str(agent_id)
                                            if agent_id
                                            else "",
                                            "manual_call": "true",
                                        },
                                    )
                                )
                                loop.close()

                                # Update lead record
                                db.update_lead(
                                    lead["id"],
                                    attempts=(lead["attempts"] or 0) + 1,
                                    last_called=datetime.now().isoformat(),
                                )

                                if result.get("Response") == "Success":
                                    st.toast(f"Call initiated to {phone}")
                                else:
                                    ami_msg = result.get("Message", "Unknown error")
                                    error_code = "ERR_AMI_ORIG"
                                    if "busy" in ami_msg.lower():
                                        error_code = "ERR_LINE_BUSY"
                                        suggestion = "All lines are currently in use. Try again in a moment."
                                    elif "invalid" in ami_msg.lower():
                                        error_code = "ERR_INVALID_NUM"
                                        suggestion = (
                                            "Check that the phone number is valid."
                                        )
                                    else:
                                        suggestion = "Check Asterisk logs for details."
                                    logger.error(
                                        f"[{error_code}] Call origination failed: {ami_msg}"
                                    )
                                    st.error(
                                        f"Call could not be placed: {ami_msg}\n\n`Error code: {error_code}`\n\n**Suggestion:** {suggestion}"
                                    )
                                st.rerun()

                            except Exception as e:
                                show_call_error(e, lead["phone"])

                with action_col2:
                    if st.button(
                        "✏️ Edit", key=f"edit_{lead['id']}", use_container_width=True
                    ):
                        st.session_state.editing_lead_id = lead["id"]
                        st.rerun()

            st.markdown(
                "<hr style='margin: 0.25rem 0; border-color: rgba(0,0,0,0.08);'>",
                unsafe_allow_html=True,
            )
    else:
        st.info("No leads found. Import a CSV or add leads manually.")


# ==================== TAB 2: CSV IMPORT ====================

with tab2:
    st.markdown(
        '<h3 style="color: #007AFF;">Import Leads from CSV</h3>', unsafe_allow_html=True
    )
    st.markdown(
        "Upload a CSV file with lead data. We'll auto-detect phone, name, and email columns."
    )

    # File uploader
    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=["csv"],
        help="Drag and drop or click to upload",
        key="csv_uploader",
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
                    index=get_col_index(detected_mapping["phone"], col_list),
                    key="phone_column_select",
                )

            with col2:
                firstname_column = st.selectbox(
                    "First Name",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping["firstname"], col_list, True),
                    key="firstname_column_select",
                )

            with col3:
                lastname_column = st.selectbox(
                    "Last Name",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping["lastname"], col_list, True),
                    key="lastname_column_select",
                )

            with col4:
                email_column = st.selectbox(
                    "Email",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping["email"], col_list, True),
                    key="email_column_select",
                )

            # Row 2: Company + Address fields
            col5, col6, col7, col8 = st.columns(4)

            with col5:
                company_column = st.selectbox(
                    "Company",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping["company"], col_list, True),
                    key="company_column_select",
                )

            with col6:
                address_column = st.selectbox(
                    "Address",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping["address1"], col_list, True),
                    key="address_column_select",
                )

            with col7:
                city_column = st.selectbox(
                    "City",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping["city"], col_list, True),
                    key="city_column_select",
                )

            with col8:
                state_column = st.selectbox(
                    "State",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping["state"], col_list, True),
                    key="state_column_select",
                )

            # Row 3: Zip + Data Source
            col9, col10, col11, col12 = st.columns(4)

            with col9:
                zip_column = st.selectbox(
                    "ZIP Code",
                    options=col_list_with_none,
                    index=get_col_index(detected_mapping["zip"], col_list, True),
                    key="zip_column_select",
                )

            with col10:
                source_column = st.selectbox(
                    "Data Source",
                    options=col_list_with_none,
                    index=get_col_index(
                        detected_mapping["data_source"], col_list, True
                    ),
                    key="source_column_select",
                )

            # Preview section
            st.markdown("### Preview (First 5 Rows)")

            # Create preview dataframe
            preview_data = []
            for idx in range(min(5, len(df))):
                row = df.iloc[idx]
                fname = get_csv_value(row, firstname_column) or ""
                lname = get_csv_value(row, lastname_column) or ""
                full_name = f"{fname} {lname}".strip() if fname or lname else ""

                preview_data.append(
                    {
                        "Phone": normalize_phone(str(row[phone_column]))
                        if phone_column
                        else "N/A",
                        "Name": full_name or "N/A",
                        "Email": get_csv_value(row, email_column) or "N/A",
                        "Company": get_csv_value(row, company_column) or "N/A",
                        "City": get_csv_value(row, city_column) or "N/A",
                        "State": get_csv_value(row, state_column) or "N/A",
                    }
                )

            preview_df = pd.DataFrame(preview_data)
            st.dataframe(preview_df, use_container_width=True)

            # Campaign assignment
            st.markdown("### Assign to Campaign (Optional)")

            campaign_options = ["None"] + [c["name"] for c in campaigns]
            selected_campaign = st.selectbox(
                "Campaign", options=campaign_options, key="import_campaign_select"
            )

            # Import button
            st.markdown("---")

            col1, col2, col3 = st.columns([2, 2, 8])

            with col1:
                if st.button(
                    "Confirm Import", type="primary", use_container_width=True
                ):
                    # Get campaign ID if selected
                    campaign_id = None
                    if selected_campaign != "None":
                        campaign_id = next(
                            (
                                c["id"]
                                for c in campaigns
                                if c["name"] == selected_campaign
                            ),
                            None,
                        )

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
                                campaign_id=campaign_id,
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
                    st.toast(f"Import completed: {success_count} leads added")
                    st.metric("Successfully Imported", success_count)
                    if duplicate_count > 0:
                        st.warning(
                            f"{duplicate_count} duplicate phone numbers skipped (already in database)"
                        )
                    if error_count > 0:
                        st.error(
                            f"{error_count} rows had validation errors (invalid phone or email format)\n\n`Error code: ERR_CSV_VALIDATION`"
                        )

            with col2:
                if st.button("Cancel", use_container_width=True):
                    st.session_state.leads_page["uploaded_file"] = None
                    st.rerun()

        except Exception as e:
            show_import_error(e, f"reading {uploaded_file.name}")


# ==================== TAB 3: ADD LEAD MANUALLY ====================

with tab3:
    st.markdown(
        '<h3 style="color: #007AFF;">Add Lead Manually</h3>', unsafe_allow_html=True
    )
    st.markdown("Enter lead information below")

    with st.form("add_lead_form"):
        col1, col2 = st.columns(2)

        with col1:
            phone_input = st.text_input(
                "Phone Number *",
                placeholder="e.g., +1 555-123-4567",
                help="Required field",
            )

            firstname_input = st.text_input("First Name", placeholder="e.g., John")
            lastname_input = st.text_input("Last Name", placeholder="e.g., Doe")

        with col2:
            email_input = st.text_input("Email", placeholder="e.g., john@example.com")

            campaign_for_lead = st.selectbox(
                "Campaign", options=["None"] + [c["name"] for c in campaigns]
            )

        col1, col2, col3 = st.columns([2, 2, 8])

        with col1:
            submit_btn = st.form_submit_button(
                "Add Lead", type="primary", use_container_width=True
            )

        with col2:
            clear_btn = st.form_submit_button("Clear", use_container_width=True)

        if submit_btn:
            # Validate phone
            if not phone_input:
                st.error(
                    "Phone number is required.\n\n`Error code: ERR_VAL_001`\n\n**Suggestion:** Enter a phone number with at least 10 digits."
                )
            else:
                normalized_phone = normalize_phone(phone_input)

                if len(normalized_phone) < 10:
                    st.error(
                        "Phone number too short: Must have at least 10 digits.\n\n`Error code: ERR_VAL_PHONE_LEN`\n\n**Suggestion:** Enter a full phone number including area code."
                    )
                elif email_input and not validate_email(email_input):
                    st.error(
                        "Invalid email format: Please use format name@domain.com\n\n`Error code: ERR_VAL_EMAIL`"
                    )
                else:
                    # Get campaign ID
                    campaign_id = None
                    if campaign_for_lead != "None":
                        campaign_id = next(
                            (
                                c["id"]
                                for c in campaigns
                                if c["name"] == campaign_for_lead
                            ),
                            None,
                        )

                    # Create lead
                    try:
                        lead_id = db.create_lead(
                            phone=normalized_phone,
                            firstname=firstname_input if firstname_input else None,
                            lastname=lastname_input if lastname_input else None,
                            email=email_input if email_input else None,
                            campaign_id=campaign_id,
                        )

                        if lead_id:
                            st.toast(f"Lead added successfully (ID: {lead_id})")
                            st.balloons()
                        else:
                            logger.warning(
                                f"[ERR_DUP_PHONE] Duplicate phone number: {normalized_phone}"
                            )
                            st.error(
                                f"Duplicate phone number: {normalized_phone} already exists in the database.\n\n`Error code: ERR_DUP_PHONE`\n\n**Suggestion:** Search for the existing lead or use a different number."
                            )
                    except Exception as e:
                        logger.error(
                            f"[ERR_DB_LEAD] Failed to create lead: {type(e).__name__}: {e}"
                        )
                        st.error(
                            f"Database error while adding lead. Please try again.\n\n`Error code: ERR_DB_LEAD`"
                        )


# ==================== FOOTER ====================

st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #1d1d1f; font-size: 0.875rem;'>
        Sonus AI Lead Management • Built with Streamlit
    </div>
    """,
    unsafe_allow_html=True,
)
