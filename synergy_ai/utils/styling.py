"""
NeuralSync - Clean Dark Dashboard Styling
Modern dark theme with orange/coral accents.
"""


def get_ios_css() -> str:
    """Get clean dark dashboard CSS for Streamlit application."""
    return """
    <style>
    /* ==================== GLOBAL STYLES & FONTS ==================== */

    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    :root {
        --bg-main: #121212;
        --bg-sidebar: #1a1a1a;
        --bg-card: #1e1e1e;
        --bg-card-hover: #252525;
        --border-color: rgba(255, 255, 255, 0.06);
        --text-primary: #ffffff;
        --text-secondary: rgba(255, 255, 255, 0.7);
        --text-muted: rgba(255, 255, 255, 0.4);
        --accent: #007AFF;
        --accent-hover: #0063d1;
        --green: #30D158;
        --red: #FF3B30;
        --yellow: #FF9F0A;
        --radius: 16px;
        --radius-sm: 12px;
    }

    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        -webkit-font-smoothing: antialiased;
    }

    /* ==================== MAIN BACKGROUND ==================== */

    .stApp {
        background: var(--bg-main);
    }

    .main {
        background: transparent;
    }

    .block-container {
        padding-top: 2rem !important;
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
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius) !important;
        padding: 0.5rem 1.25rem !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
        transition: all 0.15s ease !important;
    }

    .stButton > button:hover {
        background: var(--accent) !important;
        border-color: var(--accent) !important;
        color: white !important;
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
        box-shadow: none !important;
    }

    /* Selectbox/Dropdown styling */
    .stSelectbox [data-baseweb="select"] > div {
        background: var(--bg-card) !important;
        border-color: var(--border-color) !important;
    }

    .stSelectbox [data-baseweb="select"] > div > div {
        color: var(--text-primary) !important;
    }

    /* Dropdown menu options */
    [data-baseweb="popover"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
    }

    [data-baseweb="menu"] {
        background: var(--bg-card) !important;
    }

    [data-baseweb="menu"] li {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
    }

    [data-baseweb="menu"] li:hover {
        background: var(--bg-card-hover) !important;
    }

    [role="listbox"] {
        background: var(--bg-card) !important;
    }

    [role="option"] {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
    }

    [role="option"]:hover {
        background: var(--bg-card-hover) !important;
    }

    /* Multiselect */
    .stMultiSelect [data-baseweb="tag"] {
        background: var(--accent) !important;
        color: white !important;
    }

    .stMultiSelect [data-baseweb="select"] > div {
        background: var(--bg-card) !important;
        border-color: var(--border-color) !important;
    }

    /* Text area */
    .stTextArea > div > div > textarea {
        background: #0a0a0a !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius-sm) !important;
        color: #ffffff !important;
        font-family: 'SF Mono', 'Monaco', monospace !important;
        font-size: 0.8rem !important;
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

    [data-testid="stMetricDelta"] {
        font-size: 0.75rem !important;
    }

    /* ==================== TABS ==================== */

    .stTabs [data-baseweb="tab-list"] {
        background: transparent !important;
        border-bottom: 1px solid var(--border-color) !important;
        gap: 0 !important;
    }

    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        color: var(--text-muted) !important;
        border: none !important;
        border-bottom: 2px solid transparent !important;
        padding: 0.6rem 1.25rem !important;
        font-weight: 500 !important;
        font-size: 0.875rem !important;
    }

    .stTabs [data-baseweb="tab"]:hover {
        color: var(--text-primary) !important;
    }

    .stTabs [aria-selected="true"] {
        color: var(--accent) !important;
        border-bottom: 2px solid var(--accent) !important;
        background: transparent !important;
    }

    /* ==================== DATA TABLES ==================== */

    .dataframe {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius) !important;
    }

    .dataframe thead tr th {
        background: rgba(255, 255, 255, 0.02) !important;
        color: var(--text-primary) !important;
        font-weight: 600 !important;
        font-size: 0.8rem !important;
        border-bottom: 1px solid var(--border-color) !important;
    }

    .dataframe tbody tr {
        border-bottom: 1px solid var(--border-color) !important;
    }

    .dataframe tbody tr:hover {
        background: rgba(255, 255, 255, 0.02) !important;
    }

    .dataframe tbody tr td {
        color: var(--text-secondary) !important;
        font-size: 0.85rem !important;
    }

    /* ==================== SLIDERS ==================== */

    .stSlider > div > div > div > div {
        background: var(--bg-card) !important;
    }

    .stSlider > div > div > div > div > div {
        background: var(--accent) !important;
    }

    /* ==================== CHECKBOXES & TOGGLES ==================== */

    .stCheckbox label span {
        color: var(--text-secondary) !important;
        font-size: 0.875rem !important;
    }

    /* ==================== ALERTS ==================== */

    .stAlert {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius) !important;
        color: var(--text-primary) !important;
    }

    /* ==================== FILE UPLOADER ==================== */

    [data-testid="stFileUploadDropzone"] {
        background: var(--bg-card) !important;
        border: 1px dashed var(--border-color) !important;
        border-radius: var(--radius) !important;
    }

    [data-testid="stFileUploadDropzone"]:hover {
        border-color: var(--accent) !important;
    }

    /* ==================== EXPANDERS ==================== */

    .streamlit-expanderHeader {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius) !important;
        color: var(--text-primary) !important;
    }

    .streamlit-expanderContent {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-top: none !important;
        border-radius: 0 0 var(--radius) var(--radius) !important;
    }

    /* ==================== SCROLLBAR ==================== */

    ::-webkit-scrollbar {
        width: 5px;
        height: 5px;
    }

    ::-webkit-scrollbar-track {
        background: transparent;
    }

    ::-webkit-scrollbar-thumb {
        background: rgba(255, 255, 255, 0.1);
        border-radius: 3px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: rgba(255, 255, 255, 0.2);
    }

    /* ==================== HIDE STREAMLIT BRANDING & AUTO-NAV ==================== */

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Hide auto-generated multipage navigation */
    [data-testid="stSidebarNav"] {display: none !important;}

    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    button[data-testid="stSidebarCollapseButton"],
    button[data-testid="baseButton-headerNoPadding"] {
        visibility: visible !important;
        color: var(--text-secondary) !important;
    }

    /* ==================== DIVIDERS ==================== */

    hr {
        border-color: var(--border-color) !important;
    }

    .stCaption, small {
        color: var(--text-muted) !important;
        font-size: 0.75rem !important;
    }

    </style>
    """


def get_status_badge(status: str, text: str = None) -> str:
    """Generate HTML for a status badge."""
    if text is None:
        text = status.upper()
    # Color wheel equivalents of iMessage blue (#007AFF)
    colors = {
        'green': '#30D158',
        'red': '#FF3B30',
        'blue': '#007AFF',
        'yellow': '#FF9F0A',
    }
    color = colors.get(status, '#8E8E93')
    return f'<span style="color: {color}; font-weight: 600;">{text}</span>'


def get_status_dot(color: str = "green") -> str:
    """Generate HTML for a status dot."""
    # Color wheel equivalents of iMessage blue (#007AFF)
    colors = {
        'green': '#30D158',
        'red': '#FF3B30',
        'yellow': '#FF9F0A',
    }
    c = colors.get(color, '#8E8E93')
    return f'<span style="display: inline-block; width: 8px; height: 8px; background: {c}; border-radius: 50%; margin-right: 0.5rem;"></span>'


def apply_ios_styling():
    """Apply styling to Streamlit app."""
    import streamlit as st
    st.markdown(get_ios_css(), unsafe_allow_html=True)


def render_sidebar(current_page: str = None):
    """Render the shared sidebar navigation."""
    import streamlit as st
    from pathlib import Path
    import base64

    with st.sidebar:
        # Logo at top
        logo_path = Path(__file__).parent.parent / "assets" / "logo.png"
        if logo_path.exists():
            with open(logo_path, "rb") as f:
                logo_data = base64.b64encode(f.read()).decode()
            st.markdown(f"""
                <div style='text-align: center; padding: 1rem 0 1.5rem 0;'>
                    <img src="data:image/png;base64,{logo_data}" style="width: 100px; height: auto; filter: invert(1);" />
                </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
                <div style='text-align: center; padding: 1rem 0 1.5rem 0;'>
                    <h1 style='margin: 0; font-size: 1.5rem; color: #007AFF;'>
                        NeuralSync
                    </h1>
                    <p style='margin: 0.25rem 0 0 0; color: rgba(255, 255, 255, 0.4); font-size: 0.7rem;'>
                        AI Voice Automation
                    </p>
                </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # Define pages
        pages = {
            "Home": "main.py",
            "Dashboard": "pages/1_Dashboard.py",
            "Campaigns": "pages/2_Campaigns.py",
            "Leads": "pages/3_Leads.py",
            "Live Calls": "pages/4_Live_Calls.py",
            "Call History": "pages/5_Call_History.py",
            "DNC List": "pages/6_DNC.py",
            "Agents": "pages/7_Agents.py",
            "Settings": "pages/8_Settings.py",
        }

        # Navigation buttons
        for page_name, page_path in pages.items():
            is_current = current_page == page_name
            btn_type = "primary" if is_current else "secondary"

            if st.button(page_name, use_container_width=True, type=btn_type, key=f"nav_{page_name}"):
                if not is_current:
                    st.switch_page(page_path)

        # Footer - push to bottom
        st.markdown("<div style='flex-grow: 1; min-height: 200px;'></div>", unsafe_allow_html=True)
        st.markdown("""
            <div style='text-align: center;'>
                <p style='margin: 0; color: rgba(255, 255, 255, 0.3); font-size: 0.65rem;'>
                    v1.0.0
                </p>
            </div>
        """, unsafe_allow_html=True)
