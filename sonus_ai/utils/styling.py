"""
Sonus AI - Clean Light Dashboard Styling
Modern light theme with blue accents.
"""


def get_ios_css() -> str:
    """Get clean light dashboard CSS for Streamlit application."""
    return """
    <style>
    /* ==================== GLOBAL STYLES & FONTS ==================== */

    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    :root {
        --bg-main: #f5f5f7;
        --bg-sidebar: #ffffff;
        --bg-card: #ffffff;
        --bg-card-hover: #f0f0f2;
        --border-color: rgba(0, 0, 0, 0.08);
        --text-primary: #1d1d1f;
        --text-secondary: #6e6e73;
        --text-muted: #86868b;
        --accent: #007AFF;
        --accent-hover: #0063d1;
        --green: #34C759;
        --red: #FF3B30;
        --yellow: #FF9500;
        --radius: 16px;
        --radius-sm: 12px;
    }

    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        -webkit-font-smoothing: antialiased;
    }

    /* ==================== MAIN BACKGROUND ==================== */

    .stApp {
        background: var(--bg-main) !important;
    }

    .main {
        background: transparent !important;
    }

    .block-container {
        padding-top: 0.5rem !important;
        padding-bottom: 2rem !important;
        max-width: 1400px !important;
    }

    /* ==================== SIDEBAR ==================== */

    [data-testid="stSidebar"] {
        background: var(--bg-sidebar) !important;
        border-right: 1px solid var(--border-color) !important;
    }

    [data-testid="stSidebar"] > div:first-child {
        background: transparent !important;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] div {
        color: #1d1d1f !important;
    }
    
    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(0,0,0,0.08) !important;
    }

    /* ==================== TYPOGRAPHY ==================== */

    h1, h2, h3, h4, h5, h6 {
        color: var(--text-primary) !important;
        font-weight: 600 !important;
    }

    h1 { font-size: 1.75rem !important; }
    h2 { font-size: 1.4rem !important; }
    h3 { font-size: 1.15rem !important; }

    p, div, span, label {
        color: var(--text-secondary) !important;
    }

    /* ==================== BUTTONS ==================== */

    .stButton > button {
        background: #007AFF !important;
        color: #ffffff !important;
        border: 1px solid #007AFF !important;
        border-radius: var(--radius) !important;
        padding: 0.5rem 1.25rem !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        transition: all 0.15s ease !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important;
    }

    .stButton > button:hover {
        background: #0063d1 !important;
        border-color: #0063d1 !important;
        color: #ffffff !important;
    }
    
    .stButton > button p,
    .stButton > button span {
        color: #ffffff !important;
    }

    .stButton > button[kind="primary"] {
        background: var(--accent) !important;
        border-color: var(--accent) !important;
        color: white !important;
    }

    .stButton > button[kind="primary"]:hover {
        background: var(--accent-hover) !important;
        border-color: var(--accent-hover) !important;
    }

    [data-testid="stBaseButton-secondary"] {
        background: #007AFF !important;
        color: #ffffff !important;
        border: 1px solid #007AFF !important;
        border-radius: var(--radius) !important;
    }

    [data-testid="stBaseButton-secondary"]:hover {
        background: #0063d1 !important;
    }
    
    [data-testid="stBaseButton-secondary"] p,
    [data-testid="stBaseButton-secondary"] span {
        color: #ffffff !important;
    }

    [data-testid="stFormSubmitButton"] button {
        background: var(--accent) !important;
        color: white !important;
        border: 1px solid var(--accent) !important;
        border-radius: var(--radius) !important;
    }

    /* ==================== INPUTS ==================== */

    .stTextInput > div > div > input,
    .stSelectbox > div > div > select,
    .stNumberInput > div > div > input {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius-sm) !important;
        color: var(--text-primary) !important;
        padding: 0.5rem 0.875rem !important;
    }

    .stTextInput > div > div > input:focus,
    .stSelectbox > div > div > select:focus {
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 3px rgba(0, 122, 255, 0.1) !important;
    }

    /* ==================== SELECTBOX/DROPDOWN ==================== */
    
    .stSelectbox > div > div,
    .stSelectbox [data-baseweb="select"],
    .stSelectbox [data-baseweb="select"] > div,
    [data-baseweb="select"] {
        background: #ffffff !important;
        border-color: var(--border-color) !important;
    }

    .stSelectbox [data-baseweb="select"] > div > div,
    .stSelectbox [data-baseweb="select"] span,
    [data-baseweb="select"] span {
        color: var(--text-primary) !important;
    }

    .stSelectbox svg,
    [data-baseweb="select"] svg {
        fill: var(--text-secondary) !important;
    }

    [data-baseweb="popover"],
    [data-baseweb="popover"] > div,
    [data-baseweb="menu"],
    ul[role="listbox"] {
        background: #ffffff !important;
        border: 1px solid var(--border-color) !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08) !important;
    }

    [data-baseweb="menu"] li,
    li[role="option"],
    [role="option"] {
        background: #ffffff !important;
        color: var(--text-primary) !important;
    }

    li[role="option"]:hover,
    [role="option"]:hover {
        background: var(--bg-card-hover) !important;
    }

    /* ==================== TEXT AREA ==================== */
    
    .stTextArea > div > div > textarea {
        background: #ffffff !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius-sm) !important;
        color: var(--text-primary) !important;
        font-family: 'SF Mono', 'Monaco', monospace !important;
        font-size: 0.8rem !important;
    }

    /* ==================== NUMBER INPUT ==================== */
    
    .stNumberInput > div > div > input {
        background: #ffffff !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
    }

    .stNumberInput button {
        background: var(--bg-card-hover) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
    }

    /* ==================== METRICS ==================== */

    [data-testid="stMetricValue"] {
        color: var(--text-primary) !important;
        font-size: 1.75rem !important;
        font-weight: 700 !important;
    }

    [data-testid="stMetricLabel"] {
        color: var(--text-muted) !important;
        font-size: 0.75rem !important;
        text-transform: uppercase !important;
        letter-spacing: 0.03em !important;
    }

    /* ==================== TABS ==================== */

    .stTabs [data-baseweb="tab-list"] {
        background: transparent !important;
        border-bottom: 1px solid var(--border-color) !important;
    }

    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        color: var(--text-muted) !important;
        border-bottom: 2px solid transparent !important;
        padding: 0.6rem 1.25rem !important;
        font-weight: 500 !important;
    }

    .stTabs [aria-selected="true"],
    .stTabs [data-baseweb="tab"][aria-selected="true"],
    .stTabs button[aria-selected="true"] {
        background: #007AFF !important;
        color: #ffffff !important;
        border-bottom: none !important;
        border-radius: 8px 8px 0 0 !important;
    }
    
    .stTabs [aria-selected="true"] *,
    .stTabs [data-baseweb="tab"][aria-selected="true"] *,
    .stTabs button[aria-selected="true"] * {
        color: #ffffff !important;
    }

    /* ==================== DATA TABLES ==================== */

    .dataframe {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius) !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important;
    }

    .dataframe thead tr th {
        background: var(--bg-card-hover) !important;
        color: var(--text-primary) !important;
        font-weight: 600 !important;
        border-bottom: 1px solid var(--border-color) !important;
    }

    .dataframe tbody tr td {
        color: var(--text-secondary) !important;
    }

    .dataframe tbody tr:hover {
        background: var(--bg-card-hover) !important;
    }

    /* ==================== EXPANDERS ==================== */

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] > div:first-child {
        background: #ffffff !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius) !important;
        color: var(--text-primary) !important;
    }

    [data-testid="stExpander"] [data-testid="stExpanderDetails"] {
        background: #ffffff !important;
        border: 1px solid var(--border-color) !important;
        border-top: none !important;
    }

    [data-testid="stExpander"] p,
    [data-testid="stExpander"] span {
        color: var(--text-primary) !important;
    }

    /* ==================== ALERTS ==================== */

    .stInfo, div[data-testid="stInfo"] {
        background: rgba(0, 122, 255, 0.08) !important;
        border-left: 4px solid #007AFF !important;
    }

    .stSuccess, div[data-testid="stSuccess"] {
        background: rgba(52, 199, 89, 0.08) !important;
        border-left: 4px solid #34C759 !important;
    }

    .stWarning, div[data-testid="stWarning"] {
        background: rgba(255, 149, 0, 0.08) !important;
        border-left: 4px solid #FF9500 !important;
    }

    .stError, div[data-testid="stError"] {
        background: rgba(255, 59, 48, 0.08) !important;
        border-left: 4px solid #FF3B30 !important;
    }

    .stAlert p, [data-testid="stAlert"] p {
        color: var(--text-primary) !important;
    }

    /* ==================== FORMS ==================== */
    
    [data-testid="stForm"],
    .stForm {
        background: #ffffff !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 16px !important;
        padding: 1rem !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important;
    }

    /* ==================== FILE UPLOADER ==================== */

    [data-testid="stFileUploadDropzone"] {
        background: #ffffff !important;
        border: 1px dashed var(--border-color) !important;
        border-radius: var(--radius) !important;
    }

    [data-testid="stFileUploadDropzone"]:hover {
        border-color: var(--accent) !important;
    }

    /* ==================== DIALOGS/MODALS ==================== */

    [role="dialog"],
    div[data-baseweb="modal"] > div {
        background: #ffffff !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 16px !important;
        box-shadow: 0 8px 32px rgba(0,0,0,0.12) !important;
    }

    [role="dialog"] p,
    [role="dialog"] span,
    [role="dialog"] label,
    [role="dialog"] h1,
    [role="dialog"] h2,
    [role="dialog"] h3 {
        color: var(--text-primary) !important;
    }

    [role="dialog"] input,
    [role="dialog"] select,
    [role="dialog"] textarea {
        background: var(--bg-card-hover) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
    }

    [data-baseweb="modal-backdrop"] {
        background: rgba(0, 0, 0, 0.4) !important;
    }

    /* ==================== SCROLLBAR ==================== */

    ::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }

    ::-webkit-scrollbar-track {
        background: transparent;
    }

    ::-webkit-scrollbar-thumb {
        background: rgba(0, 0, 0, 0.15);
        border-radius: 3px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: rgba(0, 0, 0, 0.25);
    }

    /* ==================== HIDE STREAMLIT BRANDING ==================== */

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    [data-testid="stSidebarNav"] {display: none !important;}

    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    /* ==================== TOOLTIPS ==================== */

    div[role="tooltip"] {
        background: #ffffff !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08) !important;
    }

    /* ==================== DATA EDITOR ==================== */

    [data-testid="stDataFrame"] th,
    [data-testid="stDataFrame"] td {
        background: #ffffff !important;
        color: var(--text-primary) !important;
        border-color: var(--border-color) !important;
    }

    /* ==================== PROGRESS & SPINNER ==================== */

    .stProgress > div > div {
        background: var(--bg-card-hover) !important;
    }

    .stProgress > div > div > div {
        background: var(--accent) !important;
    }

    /* ==================== RADIO & CHECKBOX ==================== */

    .stRadio label,
    .stCheckbox span {
        color: var(--text-primary) !important;
    }

    /* ==================== MULTISELECT ==================== */
    
    .stMultiSelect [data-baseweb="tag"] {
        background: var(--accent) !important;
        color: white !important;
    }

    .stMultiSelect [data-baseweb="select"] > div {
        background: #ffffff !important;
        border-color: var(--border-color) !important;
    }

    
    /* ==================== SIDEBAR NAV LINKS ==================== */
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] {
        padding: 0 !important;
        margin: 0.2rem 0.5rem !important;
        min-height: auto !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] a {
        padding: 0.65rem 1rem !important;
        margin: 0 !important;
        border-radius: 10px !important;
        display: block !important;
        background: #007AFF !important;
        color: #ffffff !important;
        font-size: 0.9rem !important;
        text-decoration: none !important;
        line-height: 1.2 !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
        background: #0063d1 !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] a p,
    [data-testid="stSidebar"] [data-testid="stPageLink"] a span {
        color: #ffffff !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] p {
        margin: 0 !important;
        padding: 0 !important;
    }

    /* Hide default streamlit nav */
    [data-testid="stSidebarNav"] {
        display: none !important;
    }

    
    /* ==================== WHITE TEXT ON BLUE ==================== */
    
    /* Any element with blue background should have white text */
    [style*="background: #007AFF"] span,
    [style*="background: #007AFF"] p,
    [style*="background: #007AFF"] div,
    [style*="background:#007AFF"] span,
    [style*="background:#007AFF"] p,
    [style*="background:#007AFF"] div {
        color: #ffffff !important;
    }
    
    /* Primary buttons */
    .stButton > button[kind="primary"],
    [data-testid="stBaseButton-primary"] {
        color: #ffffff !important;
    }
    
    .stButton > button[kind="primary"] p,
    .stButton > button[kind="primary"] span,
    [data-testid="stBaseButton-primary"] p,
    [data-testid="stBaseButton-primary"] span {
        color: #ffffff !important;
    }
    
    /* Form submit buttons */
    [data-testid="stFormSubmitButton"] button,
    [data-testid="stFormSubmitButton"] button p,
    [data-testid="stFormSubmitButton"] button span {
        color: #ffffff !important;
    }
    
    /* Active/selected tabs */
    .stTabs [aria-selected="true"] p,
    .stTabs [aria-selected="true"] span {
        color: #007AFF !important;
    }

    </style>
    """


def get_status_badge(status: str, text: str = None) -> str:
    """Generate HTML for a status badge."""
    if text is None:
        text = status.upper()
    colors = {
        "green": "#34C759",
        "red": "#FF3B30",
        "blue": "#007AFF",
        "yellow": "#FF9500",
    }
    color = colors.get(status, "#8E8E93")
    return f'<span style="color: {color}; font-weight: 600;">{text}</span>'


def get_status_dot(color: str = "green") -> str:
    """Generate HTML for a status dot."""
    colors = {
        "green": "#34C759",
        "red": "#FF3B30",
        "yellow": "#FF9500",
    }
    c = colors.get(color, "#8E8E93")
    return f'<span style="display: inline-block; width: 8px; height: 8px; background: {c}; border-radius: 50%; margin-right: 0.5rem;"></span>'


def apply_ios_styling():
    """Apply styling to Streamlit app."""
    import streamlit as st

    st.markdown(get_ios_css(), unsafe_allow_html=True)


def show_loading_skeleton(rows: int = 3) -> None:
    """Display loading skeleton placeholders."""
    import streamlit as st

    skeleton_css = """
    <style>
    @keyframes skeleton-pulse {
        0% { opacity: 0.4; }
        50% { opacity: 0.7; }
        100% { opacity: 0.4; }
    }
    .skeleton-row {
        display: flex;
        align-items: center;
        gap: 1rem;
        margin-bottom: 1rem;
        padding: 1rem;
        background: #ffffff;
        border-radius: 12px;
        border: 1px solid rgba(0,0,0,0.08);
    }
    .skeleton-avatar {
        width: 40px;
        height: 40px;
        background: linear-gradient(90deg, #e8e8e8 25%, #f5f5f5 50%, #e8e8e8 75%);
        border-radius: 50%;
        animation: skeleton-pulse 1.5s ease-in-out infinite;
    }
    .skeleton-line {
        height: 12px;
        background: linear-gradient(90deg, #e8e8e8 25%, #f5f5f5 50%, #e8e8e8 75%);
        border-radius: 6px;
        animation: skeleton-pulse 1.5s ease-in-out infinite;
        margin-bottom: 8px;
    }
    .skeleton-line.short { width: 40%; }
    .skeleton-line.medium { width: 70%; }
    
    /* ==================== SIDEBAR NAV LINKS ==================== */
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] {
        padding: 0 !important;
        margin: 0.2rem 0.5rem !important;
        min-height: auto !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] a {
        padding: 0.65rem 1rem !important;
        margin: 0 !important;
        border-radius: 10px !important;
        display: block !important;
        background: #007AFF !important;
        color: #ffffff !important;
        font-size: 0.9rem !important;
        text-decoration: none !important;
        line-height: 1.2 !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
        background: #0063d1 !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] a p,
    [data-testid="stSidebar"] [data-testid="stPageLink"] a span {
        color: #ffffff !important;
    }
    
    [data-testid="stSidebar"] [data-testid="stPageLink"] p {
        margin: 0 !important;
        padding: 0 !important;
    }

    /* Hide default streamlit nav */
    [data-testid="stSidebarNav"] {
        display: none !important;
    }

    
    /* ==================== WHITE TEXT ON BLUE ==================== */
    
    /* Any element with blue background should have white text */
    [style*="background: #007AFF"] span,
    [style*="background: #007AFF"] p,
    [style*="background: #007AFF"] div,
    [style*="background:#007AFF"] span,
    [style*="background:#007AFF"] p,
    [style*="background:#007AFF"] div {
        color: #ffffff !important;
    }
    
    /* Primary buttons */
    .stButton > button[kind="primary"],
    [data-testid="stBaseButton-primary"] {
        color: #ffffff !important;
    }
    
    .stButton > button[kind="primary"] p,
    .stButton > button[kind="primary"] span,
    [data-testid="stBaseButton-primary"] p,
    [data-testid="stBaseButton-primary"] span {
        color: #ffffff !important;
    }
    
    /* Form submit buttons */
    [data-testid="stFormSubmitButton"] button,
    [data-testid="stFormSubmitButton"] button p,
    [data-testid="stFormSubmitButton"] button span {
        color: #ffffff !important;
    }
    
    /* Active/selected tabs */
    .stTabs [aria-selected="true"] p,
    .stTabs [aria-selected="true"] span {
        color: #007AFF !important;
    }

    </style>
    """

    skeleton_html = skeleton_css + "<div>"
    for i in range(rows):
        skeleton_html += f"""
        <div class="skeleton-row">
            <div class="skeleton-avatar"></div>
            <div style="flex:1">
                <div class="skeleton-line"></div>
                <div class="skeleton-line medium"></div>
                <div class="skeleton-line short"></div>
            </div>
        </div>
        """
    skeleton_html += "</div>"
    st.markdown(skeleton_html, unsafe_allow_html=True)


def render_sidebar(current_page: str = None):
    """Render the shared sidebar navigation."""
    import streamlit as st
    from pathlib import Path
    import base64

    # Logo
    logo_path = Path(__file__).parent.parent / "assets" / "logo3.png"
    if logo_path.exists():
        with open(logo_path, "rb") as f:
            logo_data = base64.b64encode(f.read()).decode()
        st.sidebar.markdown(
            f"""
            <div style="text-align: center; padding: 1rem 0 1.5rem 0;">
                <img src="data:image/png;base64,{logo_data}" style="max-width: 140px; height: auto;">
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Navigation using st.page_link (Streamlit native)
    nav_items = [
        ("Home", "main.py"),
        ("Campaigns", "pages/2_Campaigns.py"),
        ("Leads", "pages/3_Leads.py"),
        ("Live Calls", "pages/4_Live_Calls.py"),
        ("Call History", "pages/5_Call_History.py"),
        ("DNC", "pages/6_DNC.py"),
        ("Agents", "pages/7_Agents.py"),
        ("Settings", "pages/8_Settings.py"),
    ]

    st.sidebar.markdown(
        "<div style='margin-top: 0.5rem;'></div>", unsafe_allow_html=True
    )

    for name, page in nav_items:
        st.sidebar.page_link(page, label=name)

    # Footer
    st.sidebar.markdown(
        """
        <div style="
            position: fixed;
            bottom: 1rem;
            left: 0;
            width: 250px;
            text-align: center;
            color: #86868b;
            font-size: 0.7rem;
        ">
            Sonus AI v1.0
        </div>
        """,
        unsafe_allow_html=True,
    )
