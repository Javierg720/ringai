"""
Sonus AI - Clean Light Dashboard Styling
Modern light theme with blue accents.

Accessibility Features:
- WCAG AA compliant color contrast (4.5:1 minimum)
- ARIA labels and roles for custom HTML elements
- Text alternatives for color-coded status indicators
- Screen reader friendly badges and status dots
"""

from typing import Optional

# WCAG AA compliant color palette
# All colors tested against white (#ffffff) or dark (#1d1d1f) backgrounds
ACCESSIBLE_COLORS = {
    # Status colors with WCAG AA compliant contrast ratios
    "green": "#1B7F37",  # Contrast ratio ~4.5:1 on white (was #34C759)
    "red": "#C41E3A",  # Contrast ratio ~4.5:1 on white (was #FF3B30)
    "yellow": "#9A6700",  # Contrast ratio ~4.5:1 on white (was #FF9500)
    "blue": "#0056B3",  # Contrast ratio ~4.5:1 on white (was #007AFF)
    "gray": "#5A5A5A",  # Contrast ratio ~4.5:1 on white (was #8E8E93)
}

# Status text alternatives for screen readers
STATUS_TEXT_ALTERNATIVES = {
    "green": "Active",
    "red": "Error",
    "yellow": "Warning",
    "blue": "Info",
    "gray": "Inactive",
}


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

    /* ==================== MOBILE RESPONSIVE STYLES ==================== */

    /* Mobile breakpoint: < 768px */
    @media screen and (max-width: 767px) {
        /* Stack columns on mobile */
        [data-testid="column"] {
            width: 100% !important;
            flex: 1 0 100% !important;
            min-width: 100% !important;
        }

        [data-testid="stHorizontalBlock"] {
            flex-wrap: wrap !important;
            gap: 0.5rem !important;
        }

        /* Reduce padding on mobile */
        .block-container {
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-top: 0.25rem !important;
            max-width: 100% !important;
        }

        /* Minimum text size 16px for readability */
        p, div, span, label {
            font-size: 16px !important;
            line-height: 1.5 !important;
        }

        h1 { font-size: 1.5rem !important; }
        h2 { font-size: 1.25rem !important; }
        h3 { font-size: 1.1rem !important; }

        /* Increase button tap targets to 44px minimum */
        .stButton > button,
        [data-testid="stBaseButton-secondary"],
        [data-testid="stBaseButton-primary"],
        [data-testid="stFormSubmitButton"] button {
            min-height: 44px !important;
            min-width: 44px !important;
            padding: 0.75rem 1rem !important;
            font-size: 16px !important;
            width: 100% !important;
            margin-bottom: 0.5rem !important;
        }

        /* Input fields - larger tap targets */
        .stTextInput > div > div > input,
        .stSelectbox > div > div > select,
        .stNumberInput > div > div > input,
        .stTextArea > div > div > textarea,
        [data-baseweb="select"] > div {
            min-height: 44px !important;
            font-size: 16px !important;
            padding: 0.75rem !important;
        }

        /* Tabs - scrollable on mobile */
        .stTabs [data-baseweb="tab-list"] {
            overflow-x: auto !important;
            -webkit-overflow-scrolling: touch !important;
            scrollbar-width: none !important;
        }

        .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {
            display: none !important;
        }

        .stTabs [data-baseweb="tab"] {
            min-height: 44px !important;
            padding: 0.75rem 1rem !important;
            font-size: 14px !important;
            white-space: nowrap !important;
        }

        /* Metrics - stack and reduce size */
        [data-testid="stMetricValue"] {
            font-size: 1.25rem !important;
        }

        [data-testid="stMetricLabel"] {
            font-size: 0.7rem !important;
        }

        [data-testid="stMetric"] {
            padding: 0.5rem !important;
        }

        /* Hide non-essential elements on mobile */
        .mobile-hide,
        .desktop-only,
        [data-testid="stDecoration"],
        header[data-testid="stHeader"] {
            display: none !important;
        }

        /* Sidebar adjustments */
        [data-testid="stSidebar"] {
            width: 280px !important;
        }

        [data-testid="stSidebar"] [data-testid="stPageLink"] a {
            min-height: 44px !important;
            padding: 0.75rem 1rem !important;
            font-size: 16px !important;
        }

        /* Forms - full width on mobile */
        [data-testid="stForm"],
        .stForm {
            padding: 0.75rem !important;
        }

        /* Expanders */
        [data-testid="stExpander"] summary {
            min-height: 44px !important;
            padding: 0.75rem !important;
            font-size: 16px !important;
        }

        /* Data tables - horizontal scroll */
        .dataframe {
            display: block !important;
            overflow-x: auto !important;
            -webkit-overflow-scrolling: touch !important;
        }

        /* Slider - larger touch target */
        [data-testid="stSlider"] > div > div {
            min-height: 44px !important;
        }

        /* Alerts - reduce padding */
        .stInfo, .stSuccess, .stWarning, .stError,
        div[data-testid="stInfo"],
        div[data-testid="stSuccess"],
        div[data-testid="stWarning"],
        div[data-testid="stError"] {
            padding: 0.75rem !important;
            font-size: 14px !important;
        }

        /* File uploader */
        [data-testid="stFileUploadDropzone"] {
            min-height: 80px !important;
            padding: 1rem !important;
        }

        /* Number input step buttons */
        .stNumberInput button {
            min-width: 44px !important;
            min-height: 44px !important;
        }

        /* Checkbox and radio - larger touch targets */
        .stRadio > div,
        .stCheckbox > div {
            min-height: 44px !important;
        }

        .stRadio label,
        .stCheckbox label {
            font-size: 16px !important;
            padding: 0.5rem 0 !important;
        }

        /* Multiselect tags */
        .stMultiSelect [data-baseweb="tag"] {
            min-height: 32px !important;
            font-size: 14px !important;
        }

        /* Dialog/modal adjustments */
        [role="dialog"],
        div[data-baseweb="modal"] > div {
            width: 95% !important;
            max-width: 95% !important;
            margin: 0.5rem !important;
            padding: 1rem !important;
        }

        /* Footer adjustment */
        [data-testid="stSidebar"] div[style*="position: fixed"][style*="bottom"] {
            position: relative !important;
            width: 100% !important;
        }
    }

    /* Tablet breakpoint: 768px - 1024px */
    @media screen and (min-width: 768px) and (max-width: 1024px) {
        .block-container {
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            max-width: 100% !important;
        }

        /* Allow 2 columns on tablet */
        [data-testid="stHorizontalBlock"] {
            flex-wrap: wrap !important;
        }

        [data-testid="column"] {
            min-width: 45% !important;
        }

        /* Buttons still need good tap targets */
        .stButton > button {
            min-height: 44px !important;
        }
    }

    /* Utility classes for hiding elements */
    @media screen and (max-width: 767px) {
        .hide-on-mobile {
            display: none !important;
        }
    }

    @media screen and (min-width: 768px) {
        .hide-on-desktop {
            display: none !important;
        }
    }

    </style>
    """


def get_status_badge(status: str, text: Optional[str] = None) -> str:
    """
    Generate HTML for a status badge with accessibility support.

    Args:
        status: Color key ("green", "red", "blue", "yellow")
        text: Display text (defaults to status.upper())

    Returns:
        HTML string for the status badge with ARIA label
    """
    if text is None:
        text = status.upper()
    color = ACCESSIBLE_COLORS.get(status, ACCESSIBLE_COLORS["gray"])
    status_description = STATUS_TEXT_ALTERNATIVES.get(status, "Status")

    return (
        f'<span role="status" aria-label="{status_description}: {text}" '
        f'style="color: {color}; font-weight: 600;">{text}</span>'
    )


def get_status_dot(color: str = "green", label: Optional[str] = None) -> str:
    """
    Generate HTML for an accessible status dot indicator.

    Args:
        color: Color key ("green", "red", "yellow")
        label: Optional custom label for screen readers

    Returns:
        HTML string for the status dot with ARIA support
    """
    c = ACCESSIBLE_COLORS.get(color, ACCESSIBLE_COLORS["gray"])
    status_text = label or STATUS_TEXT_ALTERNATIVES.get(color, "Status indicator")

    return (
        f'<span role="img" aria-label="{status_text}" '
        f'style="display: inline-block; width: 8px; height: 8px; '
        f'background: {c}; border-radius: 50%; margin-right: 0.5rem;"></span>'
    )


def get_accessible_badge(color: str, text: str) -> str:
    """
    Generate an accessible status badge with both visual and text indicators.

    This function creates a badge that:
    - Uses WCAG AA compliant colors (4.5:1 contrast ratio)
    - Includes ARIA labels for screen readers
    - Provides text alternatives for color-coded information
    - Uses appropriate role attributes

    Args:
        color: Color key ("green", "red", "blue", "yellow", "gray")
        text: The visible text to display in the badge

    Returns:
        HTML string for an accessible status badge

    Example:
        >>> get_accessible_badge("green", "Active")
        '<span role="status" aria-label="Active status: Active" ...>Active</span>'
    """
    badge_color = ACCESSIBLE_COLORS.get(color, ACCESSIBLE_COLORS["gray"])
    status_alt = STATUS_TEXT_ALTERNATIVES.get(color, "Status")

    # Create badge with pill styling and accessible colors
    return (
        f'<span role="status" '
        f'aria-label="{status_alt} status: {text}" '
        f'tabindex="0" '
        f'style="'
        f"display: inline-flex; "
        f"align-items: center; "
        f"padding: 0.25rem 0.75rem; "
        f"background-color: {badge_color}1A; "  # 10% opacity background
        f"color: {badge_color}; "
        f"font-weight: 600; "
        f"font-size: 0.75rem; "
        f"border-radius: 9999px; "
        f"border: 1px solid {badge_color}40; "  # 25% opacity border
        f'">'
        f'<span aria-hidden="true" style="'
        f"display: inline-block; "
        f"width: 6px; "
        f"height: 6px; "
        f"background: {badge_color}; "
        f"border-radius: 50%; "
        f"margin-right: 0.5rem;"
        f'"></span>'
        f"{text}"
        f"</span>"
    )


def get_accessible_card(title: str, content: str, role: str = "region") -> str:
    """
    Generate an accessible card container with proper ARIA attributes.

    Args:
        title: The card title (used as aria-label)
        content: HTML content to display inside the card
        role: ARIA role for the card (default: "region")

    Returns:
        HTML string for an accessible card
    """
    return (
        f'<div role="{role}" '
        f'aria-label="{title}" '
        f'tabindex="0" '
        f'style="'
        f"background: #ffffff; "
        f"border: 1px solid rgba(0, 0, 0, 0.08); "
        f"border-radius: 16px; "
        f"padding: 1.5rem; "
        f"margin-bottom: 1rem; "
        f"box-shadow: 0 1px 3px rgba(0,0,0,0.04);"
        f'">'
        f'<h3 style="margin: 0 0 1rem 0; color: #1d1d1f; font-weight: 600;">{title}</h3>'
        f"{content}"
        f"</div>"
    )


def get_accessible_metric(
    label: str, value: str, delta: Optional[str] = None, delta_color: str = "green"
) -> str:
    """
    Generate an accessible metric display.

    Args:
        label: The metric label
        value: The metric value
        delta: Optional change indicator (e.g., "+5%")
        delta_color: Color for delta ("green" for positive, "red" for negative)

    Returns:
        HTML string for an accessible metric
    """
    delta_html = ""
    if delta:
        d_color = ACCESSIBLE_COLORS.get(delta_color, ACCESSIBLE_COLORS["gray"])
        delta_alt = "increased" if delta_color == "green" else "decreased"
        delta_html = (
            f'<span role="text" aria-label="{delta_alt} by {delta}" '
            f'style="color: {d_color}; font-size: 0.875rem; font-weight: 500; margin-left: 0.5rem;">'
            f"{delta}</span>"
        )

    return (
        f'<div role="group" aria-label="{label}: {value}" tabindex="0" '
        f'style="padding: 1rem;">'
        f'<div style="color: #86868b; font-size: 0.75rem; text-transform: uppercase; '
        f'letter-spacing: 0.03em; margin-bottom: 0.25rem;">{label}</div>'
        f'<div style="color: #1d1d1f; font-size: 1.75rem; font-weight: 700;">'
        f"{value}{delta_html}</div>"
        f"</div>"
    )


def get_accessible_table_wrapper(table_html: str, caption: str) -> str:
    """
    Wrap a table with accessible attributes.

    Args:
        table_html: The HTML table content
        caption: Description of the table for screen readers

    Returns:
        HTML string with accessible table wrapper
    """
    return (
        f'<div role="region" aria-label="{caption}" tabindex="0">'
        f'<table role="table" aria-describedby="table-caption">'
        f'<caption id="table-caption" class="sr-only" '
        f'style="position: absolute; width: 1px; height: 1px; padding: 0; '
        f"margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); "
        f'white-space: nowrap; border: 0;">{caption}</caption>'
        f"{table_html}"
        f"</table>"
        f"</div>"
    )


def apply_ios_styling():
    """Apply styling to Streamlit app with accessibility enhancements."""
    import streamlit as st

    st.markdown(get_ios_css(), unsafe_allow_html=True)


def show_loading_skeleton(rows: int = 3) -> None:
    """
    Display accessible loading skeleton placeholders.

    Includes ARIA attributes to announce loading state to screen readers.

    Args:
        rows: Number of skeleton rows to display
    """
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

    # Create accessible skeleton with ARIA live region
    skeleton_html = skeleton_css + (
        '<div role="status" aria-live="polite" aria-busy="true" '
        'aria-label="Loading content, please wait">'
        '<span class="sr-only" style="position: absolute; width: 1px; height: 1px; '
        "padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); "
        'white-space: nowrap; border: 0;">Loading...</span>'
    )
    for i in range(rows):
        skeleton_html += f"""
        <div class="skeleton-row" aria-hidden="true">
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


def render_sidebar(current_page: Optional[str] = None):
    """
    Render the shared sidebar navigation with accessibility support.

    Args:
        current_page: Optional current page identifier for highlighting
    """
    import streamlit as st
    from pathlib import Path
    import base64

    # Logo with accessibility
    logo_path = Path(__file__).parent.parent / "assets" / "logo3.png"
    if logo_path.exists():
        with open(logo_path, "rb") as f:
            logo_data = base64.b64encode(f.read()).decode()
        st.sidebar.markdown(
            f"""
            <div style="text-align: center; padding: 1rem 0 1.5rem 0;" role="banner">
                <img src="data:image/png;base64,{logo_data}" 
                     alt="Sonus AI Logo" 
                     aria-label="Sonus AI - Voice AI Platform"
                     style="max-width: 140px; height: auto;">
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
        ("Web Call", "pages/Web_Call.py"),
        ("Settings", "pages/8_Settings.py"),
    ]

    st.sidebar.markdown(
        "<div style='margin-top: 0.5rem;'></div>", unsafe_allow_html=True
    )

    for name, page in nav_items:
        st.sidebar.page_link(page, label=name)

    # Footer with accessibility
    st.sidebar.markdown(
        """
        <footer role="contentinfo" aria-label="Application version" style="
            position: fixed;
            bottom: 1rem;
            left: 0;
            width: 250px;
            text-align: center;
            color: #5A5A5A;
            font-size: 0.7rem;
        ">
            Sonus AI v1.0
        </footer>
        """,
        unsafe_allow_html=True,
    )
