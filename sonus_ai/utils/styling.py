"""
Sonus AI - Clean Dark Dashboard Styling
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
        --text-muted: rgba(255, 255, 255, 0.65);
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

    /* Secondary buttons - using correct Streamlit selector */
    [data-testid="stBaseButton-secondary"] {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        border-radius: var(--radius) !important;
    }

    [data-testid="stBaseButton-secondary"]:hover {
        background: var(--bg-card-hover) !important;
        border-color: rgba(255, 255, 255, 0.3) !important;
        color: var(--text-primary) !important;
    }

    /* Also target by kind attribute as fallback */
    .stButton > button[kind="secondary"],
    button[kind="secondary"] {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
    }

    /* Form submit buttons */
    [data-testid="stFormSubmitButton"] button,
    .stFormSubmitButton button {
        background: var(--accent) !important;
        color: white !important;
        border: 1px solid var(--accent) !important;
        border-radius: var(--radius) !important;
    }

    [data-testid="stFormSubmitButton"] button:hover,
    .stFormSubmitButton button:hover {
        background: var(--accent-hover) !important;
        border-color: var(--accent-hover) !important;
    }

    /* Ensure all button text is visible */
    button, .stButton button {
        color: var(--text-primary) !important;
    }

    /* Download buttons */
    [data-testid="stDownloadButton"] button {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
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

    /* ==================== SELECTBOX/DROPDOWN COMPLETE FIX ==================== */
    
    /* Main selectbox container */
    .stSelectbox > div > div,
    .stSelectbox [data-baseweb="select"],
    .stSelectbox [data-baseweb="select"] > div,
    [data-baseweb="select"] {
        background: #1e1e1e !important;
        background-color: #1e1e1e !important;
        border-color: rgba(255, 255, 255, 0.1) !important;
    }

    /* Selectbox input/display area */
    .stSelectbox [data-baseweb="select"] > div,
    [data-baseweb="select"] > div:first-child {
        background: #1e1e1e !important;
        background-color: #1e1e1e !important;
        color: #ffffff !important;
    }

    /* Selected value text */
    .stSelectbox [data-baseweb="select"] > div > div,
    .stSelectbox [data-baseweb="select"] span,
    [data-baseweb="select"] > div > div > div,
    [data-baseweb="select"] span {
        color: #ffffff !important;
        background: transparent !important;
    }

    /* Dropdown arrow/icon */
    .stSelectbox svg,
    [data-baseweb="select"] svg {
        fill: #ffffff !important;
        color: #ffffff !important;
    }

    /* Dropdown menu container */
    [data-baseweb="popover"],
    [data-baseweb="popover"] > div,
    [data-baseweb="menu"],
    [data-baseweb="menu"] > div,
    ul[role="listbox"],
    div[role="listbox"] {
        background: #1e1e1e !important;
        background-color: #1e1e1e !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
    }

    /* Dropdown menu items */
    [data-baseweb="menu"] li,
    [data-baseweb="menu"] ul li,
    li[role="option"],
    div[role="option"],
    [role="option"] {
        background: #1e1e1e !important;
        background-color: #1e1e1e !important;
        color: #ffffff !important;
    }

    /* Dropdown menu item hover */
    [data-baseweb="menu"] li:hover,
    [data-baseweb="menu"] ul li:hover,
    li[role="option"]:hover,
    div[role="option"]:hover,
    [role="option"]:hover,
    [role="option"][aria-selected="true"] {
        background: #2a2a2a !important;
        background-color: #2a2a2a !important;
        color: #ffffff !important;
    }

    /* Listbox container */
    [role="listbox"] {
        background: #1e1e1e !important;
        background-color: #1e1e1e !important;
    }

    /* Fix any white inner divs in select */
    [data-baseweb="select"] div,
    [data-baseweb="popover"] div {
        background-color: transparent !important;
    }

    /* Ensure text is visible */
    [data-baseweb="select"] * {
        color: #ffffff !important;
    }

    /* ==================== DATE PICKER FIX ==================== */
    
    .stDateInput > div > div > input,
    [data-baseweb="input"] input {
        background: #1e1e1e !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
    }

    [data-baseweb="calendar"],
    [data-baseweb="datepicker"],
    [data-baseweb="datepicker"] > div {
        background: #1e1e1e !important;
        color: #ffffff !important;
    }

    [data-baseweb="calendar"] div,
    [data-baseweb="datepicker"] div {
        background: transparent !important;
        color: #ffffff !important;
    }

    [data-baseweb="calendar"] button {
        background: #1e1e1e !important;
        color: #ffffff !important;
    }

    [data-baseweb="calendar"] button:hover {
        background: #2a2a2a !important;
    }

    /* ==================== MULTISELECT FIX ==================== */
    
    .stMultiSelect [data-baseweb="tag"] {
        background: var(--accent) !important;
        color: white !important;
    }

    .stMultiSelect [data-baseweb="select"] > div,
    .stMultiSelect > div > div {
        background: #1e1e1e !important;
        border-color: rgba(255, 255, 255, 0.1) !important;
    }

    .stMultiSelect input {
        color: #ffffff !important;
    }

    /* ==================== NUMBER INPUT FIX ==================== */
    
    .stNumberInput > div > div > input {
        background: #1e1e1e !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
    }

    .stNumberInput button {
        background: #2a2a2a !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
    }

    /* ==================== TEXT AREA ==================== */
    
    .stTextArea > div > div > textarea {
        background: #0a0a0a !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius-sm) !important;
        color: #ffffff !important;
        font-family: 'SF Mono', 'Monaco', monospace !important;
        font-size: 0.8rem !important;
    }

    /* ==================== RADIO BUTTONS ==================== */
    
    .stRadio > div {
        background: transparent !important;
    }

    .stRadio label {
        color: #ffffff !important;
    }

    .stRadio > div > div {
        background: transparent !important;
    }

    /* ==================== CHECKBOX FIX ==================== */
    
    .stCheckbox > label > div {
        background: transparent !important;
    }

    .stCheckbox span {
        color: #ffffff !important;
    }

    /* ==================== INFO/WARNING/ERROR BOXES ==================== */
    
    .stAlert > div,
    [data-testid="stAlert"] > div {
        background: #1e1e1e !important;
        color: #ffffff !important;
    }

    .stAlert p,
    [data-testid="stAlert"] p {
        color: #ffffff !important;
    }

    /* Info box */
    .stInfo, div[data-testid="stInfo"] {
        background: rgba(0, 122, 255, 0.1) !important;
        border-left: 4px solid #007AFF !important;
    }

    /* Success box */
    .stSuccess, div[data-testid="stSuccess"] {
        background: rgba(48, 209, 88, 0.1) !important;
        border-left: 4px solid #30D158 !important;
    }

    /* Warning box */
    .stWarning, div[data-testid="stWarning"] {
        background: rgba(255, 159, 10, 0.1) !important;
        border-left: 4px solid #FF9F0A !important;
    }

    /* Error box */
    .stError, div[data-testid="stError"] {
        background: rgba(255, 59, 48, 0.1) !important;
        border-left: 4px solid #FF3B30 !important;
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

    .streamlit-expanderHeader,
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] > div:first-child {
        background: #1e1e1e !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: var(--radius) !important;
        color: #ffffff !important;
    }

    .streamlit-expanderContent,
    [data-testid="stExpander"] > div:last-child,
    [data-testid="stExpander"] [data-testid="stExpanderDetails"] {
        background: #1e1e1e !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-top: none !important;
        border-radius: 0 0 var(--radius) var(--radius) !important;
    }

    [data-testid="stExpander"] p,
    [data-testid="stExpander"] span,
    [data-testid="stExpander"] div {
        color: #ffffff !important;
    }

    [data-testid="stExpander"] svg {
        fill: #ffffff !important;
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
        background: rgba(255, 255, 255, 0.25);
        border-radius: 3px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: rgba(255, 255, 255, 0.4);
    }

    /* ==================== DIALOGS/MODALS ==================== */

    /* Force dark background on all dialog elements */
    [data-testid="stModal"],
    [data-testid="stDialog"],
    [role="dialog"],
    div[data-baseweb="modal"] {
        background: #1e1e1e !important;
    }

    [data-testid="stModal"] > div,
    [data-testid="stDialog"] > div,
    [role="dialog"] > div,
    div[data-baseweb="modal"] > div,
    div[data-modal-container="true"] {
        background: #1e1e1e !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 16px !important;
    }

    /* Modal inner content */
    [role="dialog"] [data-testid="stVerticalBlock"],
    [data-baseweb="modal"] [data-testid="stVerticalBlock"] {
        background: #1e1e1e !important;
    }

    /* Force white text on all dialog text elements */
    [data-testid="stModal"] p,
    [data-testid="stModal"] span,
    [data-testid="stModal"] label,
    [data-testid="stModal"] div,
    [data-testid="stDialog"] p,
    [data-testid="stDialog"] span,
    [data-testid="stDialog"] label,
    [data-testid="stDialog"] div,
    [role="dialog"] p,
    [role="dialog"] span,
    [role="dialog"] label,
    [role="dialog"] div,
    [data-baseweb="modal"] p,
    [data-baseweb="modal"] span,
    [data-baseweb="modal"] label,
    [data-baseweb="modal"] div {
        color: #ffffff !important;
        background: transparent !important;
    }

    [data-testid="stModal"] h1,
    [data-testid="stModal"] h2,
    [data-testid="stModal"] h3,
    [data-testid="stDialog"] h1,
    [data-testid="stDialog"] h2,
    [data-testid="stDialog"] h3,
    [role="dialog"] h1,
    [role="dialog"] h2,
    [role="dialog"] h3,
    [data-baseweb="modal"] h1,
    [data-baseweb="modal"] h2,
    [data-baseweb="modal"] h3 {
        color: #ffffff !important;
    }

    /* Dialog/Modal input fields - dark gray background */
    [data-testid="stModal"] input,
    [data-testid="stModal"] select,
    [data-testid="stDialog"] input,
    [data-testid="stDialog"] select,
    [role="dialog"] input,
    [role="dialog"] select,
    [data-baseweb="modal"] input,
    [data-baseweb="modal"] select {
        background: #2a2a2a !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
    }

    /* Dialog Agent Prompt text area - gray background with white text */
    [role="dialog"] [data-testid="stTextArea-dialog_prompt"] textarea,
    [data-baseweb="modal"] [data-testid="stTextArea-dialog_prompt"] textarea {
        background: #3a3a3a !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
    }

    /* Dialog Voicemail text area - white background with gray text */
    [role="dialog"] [data-testid="stTextArea-dialog_vm"] textarea,
    [data-baseweb="modal"] [data-testid="stTextArea-dialog_vm"] textarea {
        background: #ffffff !important;
        color: #333333 !important;
        border: 1px solid rgba(0, 0, 0, 0.2) !important;
    }

    /* Default dialog text areas (fallback) */
    [role="dialog"] textarea,
    [data-baseweb="modal"] textarea {
        background: #2a2a2a !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
    }

    /* Dialog selectbox styling */
    [role="dialog"] [data-baseweb="select"] > div,
    [data-baseweb="modal"] [data-baseweb="select"] > div {
        background: #2a2a2a !important;
        border-color: rgba(255, 255, 255, 0.15) !important;
    }

    [role="dialog"] [data-baseweb="select"] > div > div,
    [data-baseweb="modal"] [data-baseweb="select"] > div > div {
        color: #ffffff !important;
    }

    /* Dialog slider labels - gray text */
    [role="dialog"] [data-testid="stSlider"] label,
    [role="dialog"] .stSlider label,
    [data-baseweb="modal"] [data-testid="stSlider"] label {
        color: rgba(255, 255, 255, 0.7) !important;
    }

    /* Dialog slider thumb value - gray */
    [role="dialog"] [data-testid="stThumbValue"],
    [data-baseweb="modal"] [data-testid="stThumbValue"] {
        color: rgba(255, 255, 255, 0.7) !important;
    }

    /* Dialog sliders - white track and thumb */
    [role="dialog"] [data-baseweb="slider"],
    [data-baseweb="modal"] [data-baseweb="slider"] {
        background: transparent !important;
    }

    [role="dialog"] [data-baseweb="slider"] [role="slider"],
    [data-baseweb="modal"] [data-baseweb="slider"] [role="slider"] {
        background: #ffffff !important;
    }

    [role="dialog"] [data-baseweb="slider"] > div > div,
    [data-baseweb="modal"] [data-baseweb="slider"] > div > div {
        background: rgba(255, 255, 255, 0.3) !important;
    }

    [role="dialog"] [data-baseweb="slider"] > div > div > div,
    [data-baseweb="modal"] [data-baseweb="slider"] > div > div > div {
        background: #007AFF !important;
    }

    /* Slider thumb */
    [role="dialog"] [data-baseweb="slider"] [data-testid="stThumb"],
    [data-baseweb="modal"] [data-baseweb="slider"] [data-testid="stThumb"],
    [role="dialog"] .stSlider > div > div > div > div,
    [data-baseweb="modal"] .stSlider > div > div > div > div {
        background: #ffffff !important;
        border: 2px solid #007AFF !important;
    }

    /* Dialog backdrop */
    [data-testid="stModalBackdrop"],
    [data-baseweb="modal-backdrop"] {
        background: rgba(0, 0, 0, 0.8) !important;
    }

    /* Dialog close button */
    [role="dialog"] button[kind="icon"],
    [data-baseweb="modal"] button[kind="icon"] {
        color: #ffffff !important;
    }

    /* ==================== TOOLTIPS ==================== */

    [data-testid="stTooltipContent"],
    [data-baseweb="tooltip"] {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
    }

    [data-baseweb="tooltip"] div {
        color: var(--text-primary) !important;
        background: var(--bg-card) !important;
    }

    /* Tooltip arrow */
    [data-baseweb="tooltip"] [data-popper-arrow] {
        background: var(--bg-card) !important;
    }

    /* Help icon tooltips */
    .stTooltipIcon + div,
    [data-testid="stMarkdownContainer"] + div[role="tooltip"] {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
    }

    /* Generic tooltip styling */
    div[role="tooltip"] {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 8px !important;
    }

    div[role="tooltip"] * {
        color: var(--text-primary) !important;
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

    /* ==================== FORMS ==================== */
    
    [data-testid="stForm"],
    .stForm {
        background: #1e1e1e !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 16px !important;
        padding: 1rem !important;
    }

    /* ==================== CATCH-ALL WHITE BACKGROUND FIX ==================== */
    
    /* Force dark background on any element with white/light background */
    div[style*="background: white"],
    div[style*="background-color: white"],
    div[style*="background: rgb(255"],
    div[style*="background-color: rgb(255"],
    div[style*="background: #fff"],
    div[style*="background-color: #fff"],
    div[style*="background: #FFF"],
    div[style*="background-color: #FFF"] {
        background: #1e1e1e !important;
        background-color: #1e1e1e !important;
    }

    /* Fix any remaining input containers */
    [data-baseweb="base-input"],
    [data-baseweb="input"] {
        background: #1e1e1e !important;
    }

    [data-baseweb="base-input"] > div,
    [data-baseweb="input"] > div {
        background: #1e1e1e !important;
    }

    /* Fix icon containers in inputs */
    [data-baseweb="base-input"] svg,
    [data-baseweb="input"] svg {
        fill: rgba(255, 255, 255, 0.7) !important;
    }

    /* Toast notifications */
    [data-testid="stToast"],
    .stToast {
        background: #1e1e1e !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
    }

    [data-testid="stToast"] div,
    [data-testid="stToast"] p,
    [data-testid="stToast"] span {
        color: #ffffff !important;
    }

    /* Audio player */
    audio {
        background: #1e1e1e !important;
        border-radius: 8px !important;
    }

    /* Ensure all generic containers stay dark */
    .element-container > div,
    .stMarkdown > div {
        background: transparent !important;
    }

    /* Data editor */
    [data-testid="stDataFrame"],
    [data-testid="stDataFrameResizable"] {
        background: #1e1e1e !important;
    }

    [data-testid="stDataFrame"] div,
    [data-testid="stDataFrameResizable"] div {
        background: transparent !important;
    }

    [data-testid="stDataFrame"] th,
    [data-testid="stDataFrame"] td {
        background: #1e1e1e !important;
        color: #ffffff !important;
        border-color: rgba(255, 255, 255, 0.1) !important;
    }

    /* Progress bar */
    .stProgress > div > div {
        background: #2a2a2a !important;
    }

    .stProgress > div > div > div {
        background: var(--accent) !important;
    }

    /* Spinner */
    .stSpinner > div {
        border-color: var(--accent) transparent transparent transparent !important;
    }

    </style>
    """


def get_status_badge(status: str, text: str = None) -> str:
    """Generate HTML for a status badge."""
    if text is None:
        text = status.upper()
    # Color wheel equivalents of iMessage blue (#007AFF)
    colors = {
        "green": "#30D158",
        "red": "#FF3B30",
        "blue": "#007AFF",
        "yellow": "#FF9F0A",
    }
    color = colors.get(status, "#8E8E93")
    return f'<span style="color: {color}; font-weight: 600;">{text}</span>'


def get_status_dot(color: str = "green") -> str:
    """Generate HTML for a status dot."""
    # Color wheel equivalents of iMessage blue (#007AFF)
    colors = {
        "green": "#30D158",
        "red": "#FF3B30",
        "yellow": "#FF9F0A",
    }
    c = colors.get(color, "#8E8E93")
    return f'<span style="display: inline-block; width: 8px; height: 8px; background: {c}; border-radius: 50%; margin-right: 0.5rem;"></span>'


def apply_ios_styling():
    """Apply styling to Streamlit app."""
    import streamlit as st

    st.markdown(get_ios_css(), unsafe_allow_html=True)


def show_loading_skeleton(rows: int = 3) -> None:
    """
    Display loading skeleton placeholders with pulsing animation.

    Args:
        rows: Number of skeleton rows to display (default 3)
    """
    import streamlit as st

    skeleton_css = """
    <style>
    @keyframes skeleton-pulse {
        0% { opacity: 0.4; }
        50% { opacity: 0.7; }
        100% { opacity: 0.4; }
    }
    .skeleton-container {
        padding: 1rem 0;
    }
    .skeleton-row {
        display: flex;
        align-items: center;
        gap: 1rem;
        margin-bottom: 1rem;
        padding: 1rem;
        background: #1e1e1e;
        border-radius: 12px;
        border: 1px solid rgba(255,255,255,0.06);
    }
    .skeleton-avatar {
        width: 40px;
        height: 40px;
        background: linear-gradient(90deg, #2a2a2a 25%, #3a3a3a 50%, #2a2a2a 75%);
        background-size: 200% 100%;
        border-radius: 50%;
        animation: skeleton-pulse 1.5s ease-in-out infinite;
    }
    .skeleton-content {
        flex: 1;
    }
    .skeleton-line {
        height: 12px;
        background: linear-gradient(90deg, #2a2a2a 25%, #3a3a3a 50%, #2a2a2a 75%);
        background-size: 200% 100%;
        border-radius: 6px;
        animation: skeleton-pulse 1.5s ease-in-out infinite;
        margin-bottom: 8px;
    }
    .skeleton-line:last-child {
        margin-bottom: 0;
        width: 60%;
    }
    .skeleton-line.short {
        width: 40%;
    }
    .skeleton-line.medium {
        width: 70%;
    }
    </style>
    """

    skeleton_html = skeleton_css + '<div class="skeleton-container">'

    for i in range(rows):
        skeleton_html += f"""
        <div class="skeleton-row" style="animation-delay: {i * 0.1}s;">
            <div class="skeleton-avatar"></div>
            <div class="skeleton-content">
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

    with st.sidebar:
        # Logo at top
        logo_path = Path(__file__).parent.parent / "assets" / "logo.png"
        if logo_path.exists():
            with open(logo_path, "rb") as f:
                logo_data = base64.b64encode(f.read()).decode()
            st.markdown(
                f"""
                <div style='text-align: center; padding: 0 0 1rem 0;'>
                    <img src="data:image/png;base64,{logo_data}" style="width: 120px; height: auto;" />
                    <p style='margin: 0.5rem 0 0 0; font-size: 1.4rem; font-weight: 700; color: #ffffff;'>Sonus AI</p>
                </div>
            """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div style='text-align: center; padding: 0 0 1rem 0;'>
                    <h1 style='margin: 0; font-size: 1.2rem; color: #007AFF;'>
                        Sonus AI
                    </h1>
                    <p style='margin: 0.25rem 0 0 0; color: rgba(255, 255, 255, 0.7); font-size: 0.7rem;'>
                        AI Voice Automation
                    </p>
                </div>
            """,
                unsafe_allow_html=True,
            )

        st.markdown("<hr style='margin: 0.25rem 0;'>", unsafe_allow_html=True)

        # Define pages (SignalWire Cloud - Asterisk removed)
        pages = {
            "Home": "main.py",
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

            if st.button(
                page_name,
                use_container_width=True,
                type=btn_type,
                key=f"nav_{page_name}",
            ):
                if not is_current:
                    st.switch_page(page_path)

        # Footer - push to bottom
        st.markdown(
            "<div style='flex-grow: 1; min-height: 200px;'></div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div style='text-align: center;'>
                <p style='margin: 0; color: rgba(255, 255, 255, 0.55); font-size: 0.65rem;'>
                    v2.0.0 SignalWire
                </p>
            </div>
        """,
            unsafe_allow_html=True,
        )
