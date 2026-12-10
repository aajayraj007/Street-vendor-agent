"""
app.py – StreetSmart AI: Street Vendor Digitalization Agent
Main Streamlit application entry point.
"""

import io
import os
import base64
import re
from urllib.parse import quote

import streamlit as st
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

import ai_engine as ai

# ---------------------------------------------------------------------------
# Page configuration (must be first Streamlit call)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="StreetSmart AI",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Light green-and-white theme
# ---------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
/* ================================================================
   FOUNDATION – lock the entire app to a light background with
   dark text. The .streamlit/config.toml base="light" does most of
   the work; these rules harden every edge case.
   ================================================================ */

/* Root app shell */
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > .main {
    background-color: #f2f9f4 !important;
}

/* Inner content block */
.main .block-container {
    background-color: #f2f9f4 !important;
    padding-top: 1.5rem;
    padding-bottom: 2.5rem;
    max-width: 980px;
}

/* Default font + text colour for everything */
html, body {
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif !important;
    background-color: #f2f9f4 !important;
    color: #0d1f12 !important;
}

/* Catch-all dark text – overrides any inherited dark-theme colour */
p, li, span, div, label, td, th, caption,
.stMarkdown, .stMarkdown * {
    color: #0d1f12;
}

h1, h2, h3, h4, h5, h6 {
    color: #0a3d1f !important;
    font-weight: 700;
}

/* ================================================================
   SIDEBAR – dark green with white readable text
   ================================================================ */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #124d22 0%, #1e7e34 55%, #28a745 100%) !important;
}
[data-testid="stSidebar"] *,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] div {
    color: #ffffff !important;
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4 {
    color: #d4f7de !important;
    font-weight: 700;
}
/* Sidebar selectbox (language dropdown) */
[data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div {
    background-color: #145a27 !important;
    color: #ffffff !important;
    border: 1.5px solid #4ade80 !important;
    border-radius: 6px;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] svg {
    fill: #ffffff !important;
}
/* Sidebar buttons */
[data-testid="stSidebar"] .stButton > button {
    background: rgba(255,255,255,0.15) !important;
    color: #ffffff !important;
    border: 1.5px solid rgba(255,255,255,0.4) !important;
    font-weight: 600;
    border-radius: 8px;
    text-align: left;
    transition: background 0.15s;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255,255,255,0.28) !important;
    color: #ffffff !important;
    border-color: rgba(255,255,255,0.7) !important;
    transform: none;
    box-shadow: none;
}

/* ================================================================
   HERO HEADER BANNER
   ================================================================ */
.hero-header {
    background: linear-gradient(135deg, #124d22 0%, #1e7e34 50%, #28a745 100%);
    border-radius: 16px;
    padding: 2.2rem 2.5rem;
    margin-bottom: 1.8rem;
    text-align: center;
}
.hero-header h1 {
    font-size: 2.4rem;
    font-weight: 800;
    margin: 0 0 0.3rem 0;
    color: #ffffff !important;
    text-shadow: 0 2px 6px rgba(0,0,0,0.35);
}
.hero-header p {
    font-size: 1.05rem;
    color: #d4f7de !important;
    margin: 0;
}

/* ================================================================
   SECTION HEADINGS
   ================================================================ */
.section-title {
    color: #0a3d1f !important;
    font-weight: 800 !important;
    font-size: 1.5rem;
    border-bottom: 3px solid #81c784;
    padding-bottom: 0.45rem;
    margin-bottom: 1.2rem;
}

/* ================================================================
   FEATURE / INFO CARDS (dashboard grid + UPI benefits box)
   ================================================================ */
.feature-card {
    background: #ffffff;
    border: 2px solid #a5d6a7;
    border-radius: 12px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 1rem;
}
.feature-card h3 {
    color: #0a3d1f !important;
    font-weight: 700;
    font-size: 1.05rem;
    margin-top: 0;
    margin-bottom: 0.5rem;
}
.feature-card p, .feature-card li, .feature-card span {
    color: #1a1a1a !important;
}
.feature-card b, .feature-card strong {
    color: #0a3d1f !important;
}

/* ================================================================
   AI RESULT BOX
   ================================================================ */
.result-box {
    background: #ffffff;
    border: 2px solid #28a745;
    border-left: 5px solid #1e7e34;
    border-radius: 12px;
    padding: 1.6rem 1.8rem;
    margin: 0.6rem 0 1rem 0;
    line-height: 1.8;
}
/* Force all text nodes inside to black */
.result-box, .result-box p, .result-box li,
.result-box td, .result-box th,
.result-box span, .result-box div {
    color: #0d1f12 !important;
}
.result-box strong, .result-box b {
    color: #0a3d1f !important;
    font-weight: 700;
}
.result-box h1, .result-box h2, .result-box h3,
.result-box h4, .result-box h5 {
    color: #0a3d1f !important;
    font-weight: 700;
    border-bottom: 1px solid #c8e6c9;
    padding-bottom: 0.2rem;
    margin-top: 1.1rem;
    margin-bottom: 0.4rem;
}
.result-box table {
    width: 100%;
    border-collapse: collapse;
    margin: 0.7rem 0;
}
.result-box th {
    background: #e8f5e9 !important;
    color: #0a3d1f !important;
    font-weight: 700;
    padding: 0.45rem 0.75rem;
    border: 1px solid #a5d6a7;
    text-align: left;
}
.result-box td {
    padding: 0.45rem 0.75rem;
    border: 1px solid #c8e6c9;
    color: #0d1f12 !important;
    background: #ffffff;
}
.result-box tr:nth-child(even) td {
    background: #f1f8f2;
}
.result-box hr {
    border: none;
    border-top: 1.5px solid #c8e6c9;
    margin: 0.9rem 0;
}
.result-box code {
    background: #e8f5e9;
    color: #0a3d1f !important;
    padding: 0.1rem 0.4rem;
    border-radius: 4px;
    font-size: 0.9em;
}

/* ================================================================
   METRIC STAT CARDS
   ================================================================ */
.metric-card {
    background: #ffffff;
    border: 2px solid #a5d6a7;
    border-radius: 12px;
    padding: 1.2rem;
    text-align: center;
    box-shadow: 0 2px 8px rgba(30,126,52,0.10);
}
.metric-card .metric-value {
    font-size: 2rem;
    font-weight: 800;
    color: #0a3d1f !important;
}
.metric-card .metric-label {
    color: #374151 !important;
    font-size: 0.88rem;
    font-weight: 600;
    margin-top: 0.3rem;
}

/* ================================================================
   MAIN-AREA BUTTONS (green, white text)
   ================================================================ */
.main .stButton > button,
[data-testid="stForm"] .stButton > button {
    background: linear-gradient(135deg, #145a27, #1e7e34) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    font-size: 1rem;
    padding: 0.55rem 1.6rem;
    transition: filter 0.15s, box-shadow 0.15s;
}
.main .stButton > button:hover,
[data-testid="stForm"] .stButton > button:hover {
    filter: brightness(1.12);
    box-shadow: 0 4px 14px rgba(30,126,52,0.4);
    color: #ffffff !important;
}
/* Form submit buttons */
[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(135deg, #145a27, #1e7e34) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    font-size: 1.05rem;
    width: 100%;
    padding: 0.6rem 1.5rem;
}
[data-testid="stFormSubmitButton"] > button:hover {
    filter: brightness(1.12);
    color: #ffffff !important;
}

/* ================================================================
   INPUT FIELDS – white bg, dark text, green border
   ================================================================ */
/* Text inputs */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea {
    background-color: #ffffff !important;
    color: #0d1f12 !important;
    border: 1.5px solid #81c784 !important;
    border-radius: 7px !important;
    font-size: 0.95rem;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stNumberInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #1e7e34 !important;
    box-shadow: 0 0 0 2.5px rgba(30,126,52,0.18) !important;
    outline: none;
}
/* Placeholder */
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color: #5a7a62 !important;
    opacity: 1;
}
/* Selectbox / dropdown */
[data-testid="stSelectbox"] > div > div,
[data-testid="stMultiSelect"] > div > div {
    background-color: #ffffff !important;
    color: #0d1f12 !important;
    border: 1.5px solid #81c784 !important;
    border-radius: 7px !important;
}
[data-testid="stSelectbox"] span,
[data-testid="stMultiSelect"] span {
    color: #0d1f12 !important;
}
/* Dropdown arrow icon */
[data-testid="stSelectbox"] svg {
    fill: #1e7e34 !important;
}
/* Number input +/- buttons */
[data-testid="stNumberInput"] button {
    background: #e8f5e9 !important;
    color: #0a3d1f !important;
    border: 1px solid #a5d6a7 !important;
}

/* ALL input / widget labels */
label, .stTextInput label, .stTextArea label,
.stSelectbox label, .stNumberInput label,
.stMultiSelect label, .stSlider label,
[data-testid="stWidgetLabel"] {
    color: #0a3d1f !important;
    font-weight: 600 !important;
    font-size: 0.95rem;
}

/* ================================================================
   STREAMLIT NATIVE ALERT / INFO / WARNING / SUCCESS BOXES
   ================================================================ */
[data-testid="stAlert"],
[data-testid="stNotification"] {
    border-radius: 8px;
}
[data-testid="stAlert"] *,
[data-testid="stNotification"] * {
    color: #0d1f12 !important;
}
/* Specific overrides per type */
div[data-testid="stAlert"][data-baseweb="notification"][kind="info"] {
    background-color: #e3f2fd !important;
    border-left: 4px solid #1565c0 !important;
}
div[data-testid="stAlert"][kind="success"] {
    background-color: #e8f5e9 !important;
    border-left: 4px solid #1e7e34 !important;
}
div[data-testid="stAlert"][kind="warning"] {
    background-color: #fff8e1 !important;
    border-left: 4px solid #f9a825 !important;
}
div[data-testid="stAlert"][kind="error"] {
    background-color: #ffebee !important;
    border-left: 4px solid #c62828 !important;
}

/* ================================================================
   BADGES (Demo / Live)
   ================================================================ */
.demo-badge {
    display: inline-block;
    background: #fff8e1;
    color: #6d3a00 !important;
    border: 2px solid #f59e0b;
    border-radius: 6px;
    padding: 0.28rem 0.95rem;
    font-size: 0.85rem;
    font-weight: 700;
    margin-bottom: 0.8rem;
}
.live-badge {
    display: inline-block;
    background: #e8f5e9;
    color: #0a3d1f !important;
    border: 2px solid #28a745;
    border-radius: 6px;
    padding: 0.28rem 0.95rem;
    font-size: 0.85rem;
    font-weight: 700;
    margin-bottom: 0.8rem;
}

/* ================================================================
   UPI STEP CARDS
   ================================================================ */
.upi-step {
    background: #f1f8f2;
    border-left: 5px solid #1e7e34;
    border-radius: 0 10px 10px 0;
    padding: 0.85rem 1.1rem;
    margin-bottom: 0.65rem;
}
.upi-step b {
    color: #0a3d1f !important;
    font-size: 0.97rem;
}
.upi-step span {
    color: #1a1a1a !important;
    font-size: 0.93rem;
}

/* ================================================================
   QR CODE DISPLAY BOX
   ================================================================ */
.qr-container {
    background: #ffffff;
    border: 2px solid #a5d6a7;
    border-radius: 14px;
    padding: 1.6rem;
    text-align: center;
    max-width: 290px;
    margin: 0 auto;
    box-shadow: 0 4px 14px rgba(0,0,0,0.09);
}
.qr-container p {
    color: #0a3d1f !important;
    font-weight: 700;
    font-size: 1rem;
    margin-top: 0.9rem;
    margin-bottom: 0.2rem;
}
.qr-container span {
    color: #374151 !important;
    font-size: 0.85rem;
}

/* ================================================================
   PRICING COST BOX
   ================================================================ */
.cost-box {
    background: #e8f5e9;
    border: 1.5px solid #a5d6a7;
    border-radius: 8px;
    padding: 0.85rem 1.1rem;
    margin-top: 0.6rem;
    color: #0a3d1f !important;
    font-weight: 600;
    font-size: 0.95rem;
}

/* ================================================================
   TABS
   ================================================================ */
[data-testid="stTabs"] [role="tablist"] {
    border-bottom: 2px solid #a5d6a7;
}
[data-testid="stTabs"] [role="tab"] {
    color: #374151 !important;
    font-weight: 600;
    font-size: 0.95rem;
    padding: 0.4rem 1rem;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    color: #0a3d1f !important;
    font-weight: 700;
    border-bottom: 3px solid #1e7e34 !important;
}

/* ================================================================
   EXPANDERS
   ================================================================ */
[data-testid="stExpander"] {
    background: #ffffff;
    border: 1.5px solid #a5d6a7 !important;
    border-radius: 10px !important;
    margin-bottom: 0.5rem;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: #0a3d1f !important;
    font-weight: 700 !important;
    font-size: 0.98rem;
}
[data-testid="stExpander"] .stMarkdown p,
[data-testid="stExpander"] .stMarkdown li,
[data-testid="stExpander"] .stMarkdown strong {
    color: #0d1f12 !important;
}

/* ================================================================
   MARKDOWN TABLES (st.markdown native render)
   ================================================================ */
.stMarkdown table {
    border-collapse: collapse;
    width: 100%;
    margin: 0.5rem 0;
}
.stMarkdown th {
    background: #e8f5e9 !important;
    color: #0a3d1f !important;
    font-weight: 700;
    padding: 0.45rem 0.7rem;
    border: 1px solid #a5d6a7;
    text-align: left;
}
.stMarkdown td {
    padding: 0.45rem 0.7rem;
    border: 1px solid #c8e6c9;
    color: #0d1f12 !important;
    background: #ffffff;
}
.stMarkdown tr:nth-child(even) td {
    background: #f1f8f2;
}

/* ================================================================
   st.metric WIDGET
   ================================================================ */
[data-testid="stMetricLabel"] p,
[data-testid="stMetricLabel"] {
    color: #374151 !important;
    font-weight: 600;
}
[data-testid="stMetricValue"],
[data-testid="stMetricValue"] * {
    color: #0a3d1f !important;
    font-weight: 800 !important;
}
[data-testid="stMetricDelta"] {
    color: #1e7e34 !important;
}

/* ================================================================
   CHECKBOXES
   ================================================================ */
.stCheckbox label p,
.stCheckbox label {
    color: #0d1f12 !important;
    font-weight: 500;
}

/* ================================================================
   SELECT SLIDER
   ================================================================ */
[data-testid="stSlider"] p,
[data-testid="stSlider"] label {
    color: #0d1f12 !important;
    font-weight: 500;
}
[data-testid="stSlider"] [data-testid="stTickBar"] span {
    color: #374151 !important;
    font-size: 0.82rem;
}

/* ================================================================
   DOWNLOAD BUTTON
   ================================================================ */
[data-testid="stDownloadButton"] > button {
    background: #e8f5e9 !important;
    color: #0a3d1f !important;
    border: 1.5px solid #81c784 !important;
    border-radius: 8px !important;
    font-weight: 600;
}
[data-testid="stDownloadButton"] > button:hover {
    background: #c8e6c9 !important;
    color: #0a3d1f !important;
}

/* ================================================================
   CODE BLOCKS (st.code)
   ================================================================ */
[data-testid="stCode"] {
    background: #f1f8f2 !important;
    border: 1px solid #a5d6a7 !important;
    border-radius: 8px;
}
[data-testid="stCode"] code,
[data-testid="stCode"] pre {
    color: #0a3d1f !important;
    background: transparent !important;
}

/* ================================================================
   SPINNER
   ================================================================ */
[data-testid="stSpinner"] p {
    color: #0a3d1f !important;
    font-weight: 600;
}

/* ================================================================
   FOOTER
   ================================================================ */
.app-footer {
    text-align: center;
    color: #4a7a56 !important;
    font-size: 0.8rem;
    margin-top: 2.5rem;
    padding-top: 1rem;
    border-top: 1.5px solid #a5d6a7;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Language configuration
# ---------------------------------------------------------------------------
LANGUAGES = {
    "English": "en",
    "हिंदी (Hindi)": "hi",
    "தமிழ் (Tamil)": "ta",
    "मराठी (Marathi)": "mr",
}

UI_STRINGS = {
    "en": {
        "nav_home": "🏠 Dashboard",
        "nav_profile": "👤 Business Profile",
        "nav_pricing": "💰 Smart Pricing",
        "nav_payment": "📱 UPI & Payments",
        "nav_marketing": "📣 Marketing Content",
        "nav_schemes": "🏛️ Government Schemes",
        "nav_visibility": "📍 Business Visibility",
        "nav_ask": "💬 Ask Anything",
        "language_label": "🌐 Language",
        "mode_label": "Mode",
        "generate": "✨ Generate",
        "demo_mode": "⚠️ Demo Mode",
        "ai_mode": "✅ AI Powered",
        "copy_tip": "Copy the text above to use it!",
    },
    "hi": {
        "nav_home": "🏠 डैशबोर्ड",
        "nav_profile": "👤 व्यवसाय प्रोफ़ाइल",
        "nav_pricing": "💰 स्मार्ट मूल्य निर्धारण",
        "nav_payment": "📱 UPI और भुगतान",
        "nav_marketing": "📣 मार्केटिंग सामग्री",
        "nav_schemes": "🏛️ सरकारी योजनाएं",
        "nav_visibility": "📍 व्यवसाय दृश्यता",
        "nav_ask": "💬 कुछ भी पूछें",
        "language_label": "🌐 भाषा",
        "mode_label": "मोड",
        "generate": "✨ उत्पन्न करें",
        "demo_mode": "⚠️ डेमो मोड",
        "ai_mode": "✅ AI संचालित",
        "copy_tip": "ऊपर के टेक्स्ट को कॉपी करें!",
    },
    "ta": {
        "nav_home": "🏠 டாஷ்போர்டு",
        "nav_profile": "👤 வணிக சுயவிவரம்",
        "nav_pricing": "💰 ஸ்மார்ட் விலை நிர்ணயம்",
        "nav_payment": "📱 UPI மற்றும் பணம்",
        "nav_marketing": "📣 சந்தைப்படுத்தல்",
        "nav_schemes": "🏛️ அரசு திட்டங்கள்",
        "nav_visibility": "📍 வணிக புலனாயம்",
        "nav_ask": "💬 எதுவும் கேளுங்கள்",
        "language_label": "🌐 மொழி",
        "mode_label": "முறை",
        "generate": "✨ உருவாக்கு",
        "demo_mode": "⚠️ டெமோ முறை",
        "ai_mode": "✅ AI இயக்கம்",
        "copy_tip": "மேலே உள்ள உரையை நகலெடுக்கவும்!",
    },
    "mr": {
        "nav_home": "🏠 डॅशबोर्ड",
        "nav_profile": "👤 व्यवसाय प्रोफाइल",
        "nav_pricing": "💰 स्मार्ट किंमत",
        "nav_payment": "📱 UPI आणि पेमेंट",
        "nav_marketing": "📣 मार्केटिंग सामग्री",
        "nav_schemes": "🏛️ सरकारी योजना",
        "nav_visibility": "📍 व्यवसाय दृश्यमानता",
        "nav_ask": "💬 काहीही विचारा",
        "language_label": "🌐 भाषा",
        "mode_label": "मोड",
        "generate": "✨ तयार करा",
        "demo_mode": "⚠️ डेमो मोड",
        "ai_mode": "✅ AI चालित",
        "copy_tip": "वरील मजकूर कॉपी करा!",
    },
}


def t(key: str) -> str:
    """Translate a UI string key to the current language."""
    lang = st.session_state.get("lang_code", "en")
    return UI_STRINGS.get(lang, UI_STRINGS["en"]).get(key, key)


# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------
if "lang_code" not in st.session_state:
    st.session_state["lang_code"] = "en"
if "page" not in st.session_state:
    st.session_state["page"] = "Dashboard"


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def render_sidebar():
    with st.sidebar:
        st.markdown("## 🛒 StreetSmart AI")
        st.markdown("*Your Digital Business Partner*")
        st.markdown("---")

        # Language selector
        lang_name = st.selectbox(
            t("language_label"),
            list(LANGUAGES.keys()),
            index=0,
            key="lang_selector",
        )
        st.session_state["lang_code"] = LANGUAGES[lang_name]

        st.markdown("---")
        st.markdown("### 📋 Navigation")

        pages = [
            t("nav_home"),
            t("nav_profile"),
            t("nav_pricing"),
            t("nav_payment"),
            t("nav_marketing"),
            t("nav_schemes"),
            t("nav_visibility"),
            t("nav_ask"),
        ]
        page_keys = [
            "Dashboard", "Business Profile", "Smart Pricing",
            "UPI & Payments", "Marketing Content", "Government Schemes",
            "Business Visibility", "Ask Anything"
        ]

        for label, key in zip(pages, page_keys):
            if st.button(label, key=f"nav_{key}", use_container_width=True):
                st.session_state["page"] = key

        st.markdown("---")
        # IBM connection status – uses get_ibm_status() for a specific message
        ibm_ok, ibm_msg = ai.get_ibm_status()
        if ibm_ok:
            st.markdown(
                '<div style="background:#1a5e2a;border:1px solid #4ade80;'
                'border-radius:8px;padding:0.6rem;text-align:center;color:#d4f7de;font-size:0.85rem">'
                '✅ IBM Granite Connected</div>',
                unsafe_allow_html=True
            )
        else:
            # Show a specific reason (never the raw API key)
            st.markdown(
                '<div style="background:#78350f;border:1px solid #fbbf24;'
                'border-radius:8px;padding:0.5rem 0.6rem;color:#fef3c7;font-size:0.78rem">'
                f'⚠️ Demo Mode<br><span style="font-size:0.72rem;opacity:0.85">{ibm_msg}</span>'
                '</div>',
                unsafe_allow_html=True
            )

        st.markdown(
            '<div style="margin-top:1.5rem;color:#d4f7de;font-size:0.75rem;text-align:center">'
            'StreetSmart AI v1.0<br>Powered by IBM Granite</div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Helper: show result with badge
# ---------------------------------------------------------------------------
def show_result(text: str, is_demo: bool):
    # Badge line
    if is_demo:
        st.markdown(
            '<span class="demo-badge">⚠️ Demo Mode – Add IBM credentials for personalised AI responses</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<span class="live-badge">✅ IBM Granite AI Response</span>', unsafe_allow_html=True)

    # Render content via st.markdown inside a styled container so all
    # Markdown (bold, tables, headings, bullets) renders correctly with
    # enforced dark text – not raw symbols in a plain <div>.
    st.markdown('<div class="result-box">', unsafe_allow_html=True)
    st.markdown(text)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown(f"*💡 {t('copy_tip')}*")


# ---------------------------------------------------------------------------
# Page: Dashboard
# ---------------------------------------------------------------------------
def page_dashboard():
    lang = st.session_state.get("lang_code", "en")

    st.markdown(
        """
        <div class="hero-header">
            <h1>🛒 StreetSmart AI</h1>
            <p>Street Vendor Digitalization Agent – Your AI-Powered Business Partner</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Quick stats row
    cols = st.columns(4)
    stats = [
        ("7", "Features Available"),
        ("4", "Languages"),
        ("4", "Knowledge Docs"),
        ("100%", "Free to Use"),
    ]
    for col, (val, label) in zip(cols, stats):
        with col:
            st.markdown(
                f'<div class="metric-card">'
                f'<div class="metric-value">{val}</div>'
                f'<div class="metric-label">{label}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # Feature cards
    features = [
        ("👤", "Business Profile Generator",
         "Create a professional business profile to share with customers online and offline."),
        ("💰", "Smart Pricing Suggestions",
         "Get AI-powered pricing advice based on your costs and local market rates."),
        ("📱", "UPI & QR Code Setup",
         "Step-by-step guide to accept digital payments. Generate your own QR code."),
        ("📣", "Marketing Content",
         "Generate WhatsApp messages, social media posts, and festival announcements."),
        ("🏛️", "Government Schemes",
         "Discover loans, subsidies, and schemes available for street vendors."),
        ("📍", "Business Visibility",
         "Practical tips to get more customers – both online and in your locality."),
        ("💬", "Ask Anything",
         "Have a business question? Ask in your language and get clear answers."),
    ]

    for i in range(0, len(features), 2):
        c1, c2 = st.columns(2)
        for col, (icon, title, desc) in zip([c1, c2], features[i:i+2]):
            with col:
                st.markdown(
                    f'<div class="feature-card">'
                    f'<h3>{icon} {title}</h3>'
                    f'<p style="color:#374151;margin:0">{desc}</p>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

    # Quick start
    st.markdown('<h3 class="section-title">🚀 Quick Start</h3>', unsafe_allow_html=True)
    st.info(
        "👈 Use the **sidebar** to navigate to any feature. "
        "Select your language at the top of the sidebar. "
        "All features work in **Demo Mode** even without IBM credentials."
    )

    if not ai.is_ibm_configured():
        st.warning(
            "🔑 **To unlock full AI power**: Add your IBM watsonx.ai credentials to the `.env` file. "
            "See `README.md` for setup instructions. The app works fully in demo mode without them."
        )


# ---------------------------------------------------------------------------
# Page: Business Profile Generator
# ---------------------------------------------------------------------------
def page_business_profile():
    lang = st.session_state.get("lang_code", "en")
    st.markdown('<h2 class="section-title">👤 Business Profile Generator</h2>', unsafe_allow_html=True)
    st.markdown("*Fill in your details to create a professional business profile.*")

    with st.form("profile_form"):
        c1, c2 = st.columns(2)
        with c1:
            vendor_name = st.text_input("Your Name / Business Name *", placeholder="e.g., Meena Devi / Meena's Tiffin")
            location = st.text_input("Location / Area *", placeholder="e.g., Near Tambaram Station, Chennai")
            years = st.selectbox("Years in Business", ["Less than 1 year", "1-2 years", "3-5 years", "5-10 years", "10+ years"])
        with c2:
            business_type = st.selectbox(
                "Type of Business *",
                ["Food / Tiffin Stall", "Vegetable / Fruit Vendor", "Chai / Tea Stall",
                 "Clothing / Textile", "Mobile Accessories", "Household Items",
                 "Flowers / Puja Items", "Footwear", "Toys / Gifts", "Other"]
            )
            products = st.text_input("Main Products / Specialties *", placeholder="e.g., Idli, Dosa, Vada, Sambar")

        usp = st.text_area(
            "What makes your business special?",
            placeholder="e.g., Fresh homemade food, 10 years experience, cheapest in the area...",
            height=80
        )
        submitted = st.form_submit_button(t("generate"), use_container_width=True)

    if submitted:
        if not vendor_name or not business_type or not location or not products:
            st.error("Please fill in all required fields (marked with *).")
        else:
            with st.spinner("Generating your business profile..."):
                result, is_demo = ai.generate_business_profile(
                    vendor_name, business_type, location, products, years,
                    usp or "Quality and consistency", lang
                )
            st.markdown("---")
            show_result(result, is_demo)
            st.download_button(
                "📥 Download Profile",
                data=result,
                file_name=f"{vendor_name.replace(' ', '_')}_profile.txt",
                mime="text/plain",
            )


# ---------------------------------------------------------------------------
# Page: Smart Pricing
# ---------------------------------------------------------------------------
def page_smart_pricing():
    lang = st.session_state.get("lang_code", "en")
    st.markdown('<h2 class="section-title">💰 Smart Pricing Suggestions</h2>', unsafe_allow_html=True)
    st.markdown("*Enter your costs and get AI-powered pricing recommendations.*")

    with st.form("pricing_form"):
        c1, c2 = st.columns(2)
        with c1:
            product_name = st.text_input("Product / Item Name *", placeholder="e.g., Masala Dosa")
            business_type = st.selectbox(
                "Business Type",
                ["Food / Tiffin", "Vegetables / Fruits", "Chai / Beverages",
                 "Clothing / Textile", "Accessories", "Other"]
            )
            raw_cost = st.number_input("Raw Material Cost per Unit (₹) *", min_value=0.0, value=8.0, step=0.5)
        with c2:
            overhead_cost = st.number_input("Overhead Cost per Unit (₹) *", min_value=0.0, value=2.0, step=0.5,
                                             help="Gas, packaging, transport, rent per unit")
            competitor_price = st.number_input("Competitor's Selling Price (₹)", min_value=0.0, value=25.0, step=1.0)
            st.markdown(
                f'<div class="cost-box">💰 <b>Total Cost:</b> ₹{raw_cost + overhead_cost:.1f} per unit</div>',
                unsafe_allow_html=True
            )

        submitted = st.form_submit_button(t("generate"), use_container_width=True)

    if submitted:
        if not product_name:
            st.error("Please enter the product name.")
        else:
            with st.spinner("Calculating optimal pricing..."):
                result, is_demo = ai.suggest_pricing(
                    product_name, raw_cost, overhead_cost, competitor_price, business_type, lang
                )
            st.markdown("---")
            show_result(result, is_demo)

            # Quick profit calculator
            st.markdown('<h4 style="color:#0a3d1f;font-weight:700">📊 Quick Profit Calculator</h4>', unsafe_allow_html=True)
            total_cost = raw_cost + overhead_cost
            if competitor_price > total_cost:
                suggested = round((total_cost * 1.4), -1) if total_cost * 1.4 < competitor_price else round(competitor_price * 0.95, -1)
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Your Cost/unit", f"₹{total_cost:.1f}")
                with col2:
                    st.metric("Suggested Price", f"₹{max(suggested, total_cost*1.3):.0f}")
                with col3:
                    margin = ((max(suggested, total_cost*1.3) - total_cost) / max(suggested, total_cost*1.3)) * 100
                    st.metric("Profit Margin", f"{margin:.0f}%")


# ---------------------------------------------------------------------------
# Page: UPI & Payments + QR Code Generator
# ---------------------------------------------------------------------------
def page_upi_payments():
    lang = st.session_state.get("lang_code", "en")
    st.markdown('<h2 class="section-title">📱 UPI & Digital Payments</h2>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📖 UPI Setup Guide", "🔲 Generate QR Code"])

    with tab1:
        st.markdown(
            """
            <div class="feature-card">
            <h3>✅ Why Accept Digital Payments?</h3>
            <ul>
                <li><b>₹1,200/year cashback</b> from PM SVANidhi for digital transactions</li>
                <li><b>No cash handling risk</b> – safer and simpler</li>
                <li><b>Transaction history</b> helps get bank loans</li>
                <li><b>More customers</b> – many prefer UPI over cash</li>
            </ul>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("### 📲 Step-by-Step UPI Setup")
        steps = [
            ("Step 1", "Download BHIM App", "Free government app. Available on Play Store and App Store. Best for beginners!"),
            ("Step 2", "Register Your Mobile Number", "Use the mobile number linked to your bank account."),
            ("Step 3", "Select Your Bank", "The app automatically detects your bank. Choose Jan Dhan or savings account."),
            ("Step 4", "Create UPI PIN", "Set a 4-digit secret PIN. Never share this with anyone!"),
            ("Step 5", "Get Your UPI ID", "Example: yourname@upi – share this with customers to receive payments."),
            ("Step 6", "Generate QR Code", "Go to 'Collect Money' in BHIM → Generate QR. Print it at your stall!"),
        ]
        for step_no, title, desc in steps:
            st.markdown(
                f'<div class="upi-step"><b>{step_no}: {title}</b><br>'
                f'<span style="color:#374151">{desc}</span></div>',
                unsafe_allow_html=True
            )

        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(
                '<div class="metric-card"><div class="metric-value">0%</div>'
                '<div class="metric-label">MDR (No fee for UPI)</div></div>',
                unsafe_allow_html=True
            )
        with c2:
            st.markdown(
                '<div class="metric-card"><div class="metric-value">₹1,200</div>'
                '<div class="metric-label">Annual Cashback</div></div>',
                unsafe_allow_html=True
            )
        with c3:
            st.markdown(
                '<div class="metric-card"><div class="metric-value">24/7</div>'
                '<div class="metric-label">Instant Transfers</div></div>',
                unsafe_allow_html=True
            )

        st.markdown("### 🔐 Security Tips")
        tips = [
            "Never share your UPI PIN with anyone",
            "Always check your phone notification before handing over goods",
            "Beware of fake payment screenshots",
            "Enable SMS alerts for all transactions",
        ]
        for tip in tips:
            st.markdown(f"✅ {tip}")

        st.markdown("### 📞 UPI Helplines")
        st.markdown(
            "| App | Helpline |\n|-----|----------|\n"
            "| NPCI / BHIM | 1800-120-1740 (Toll-free) |\n"
            "| PhonePe | 080-68727374 |\n"
            "| Paytm | 0120-4456456 |\n"
            "| Google Pay | In-app support |"
        )

    with tab2:
        st.markdown("### 🔲 Generate Your UPI QR Code")
        st.markdown("*Fill in your details to create a downloadable QR code for your stall.*")

        # --- Input type selector ---
        input_type = st.radio(
            "How would you like to identify your payment address?",
            ["UPI ID  (e.g. name@okaxis)", "Mobile Number  (10-digit)"],
            horizontal=True,
            key="qr_input_type",
        )
        use_mobile = input_type.startswith("Mobile")

        c1, c2 = st.columns(2)
        with c1:
            if use_mobile:
                mobile_raw = st.text_input(
                    "Your Registered Mobile Number *",
                    placeholder="e.g., 9876543210 or +919876543210",
                    help=(
                        "Enter the 10-digit mobile number registered with your bank / UPI app. "
                        "This app cannot verify whether the number is linked to UPI — "
                        "you must confirm this in your BHIM / PhonePe / Paytm app first."
                    ),
                )
                upi_id = ""
            else:
                mobile_raw = ""
                upi_id = st.text_input(
                    "Your UPI ID *",
                    placeholder="e.g., ajay@okaxis, shop@paytm, merchant@ybl",
                    help=(
                        "Copy your UPI ID exactly as shown in BHIM / PhonePe / Paytm. "
                        "Format: localpart@handle — do not change the handle suffix."
                    ),
                )

            payee_name = st.text_input(
                "Business / Merchant Name *",
                placeholder="e.g., Meena's Tiffin",
                help=(
                    "This name appears on the payer's screen. "
                    "It is a display label only — it is NOT verified against any bank account."
                ),
            )
        with c2:
            amount = st.text_input(
                "Fixed Amount ₹ (optional)",
                placeholder="Leave empty for customer to enter",
                help="Enter a fixed amount only if every transaction is the same price.",
            )
            if use_mobile:
                st.markdown(
                    '<div class="feature-card" style="margin-top:0.3rem">'
                    '<h3 style="font-size:0.9rem;margin-bottom:0.4rem">ℹ️ Mobile Number & UPI</h3>'
                    '<p style="font-size:0.85rem;margin:0">'
                    'A mobile number must be <b>registered</b> with a UPI app before it can receive payments. '
                    'This tool cannot verify that — only your payment app can confirm it. '
                    'If you are unsure, open <b>BHIM / PhonePe / Paytm</b>, go to your profile, '
                    'and copy your exact UPI ID (e.g. <code>9876543210@paytm</code>). '
                    'Then switch to <b>UPI ID</b> mode above.'
                    '</p></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="feature-card" style="margin-top:0.3rem">'
                    '<h3 style="font-size:0.9rem;margin-bottom:0.4rem">ℹ️ Where to find your UPI ID</h3>'
                    '<p style="font-size:0.85rem;margin:0">'
                    'Open <b>BHIM / PhonePe / Paytm / GPay</b> → Profile → UPI ID. '
                    'Common formats: <code>name@upi</code>, <code>number@paytm</code>, '
                    '<code>name@okaxis</code>, <code>name@ybl</code>.'
                    '</p></div>',
                    unsafe_allow_html=True,
                )

        if st.button("🔲 Generate QR Code", use_container_width=True):
            if use_mobile:
                if not mobile_raw or not payee_name:
                    st.error("Please enter your mobile number and business name.")
                else:
                    _generate_qr_mobile(mobile_raw, payee_name, amount)
            else:
                if not upi_id or not payee_name:
                    st.error("Please enter your UPI ID and business name.")
                else:
                    _generate_qr(upi_id, payee_name, amount, "")


# ---------------------------------------------------------------------------
# Validators
# ---------------------------------------------------------------------------
_UPI_RE    = re.compile(r'^[a-zA-Z0-9._\-]{2,256}@[a-zA-Z]{2,64}$')
_MOBILE_RE = re.compile(r'^(?:\+91[\-\s]?)?([6-9]\d{9})$')


def _validate_upi_id(upi_id: str) -> str | None:
    """Return an error string if the UPI ID is invalid, else None."""
    upi_id = upi_id.strip()
    if not upi_id:
        return "UPI ID cannot be empty."
    if not _UPI_RE.match(upi_id):
        return (
            f"**'{upi_id}'** does not look like a valid UPI ID.  \n"
            "A valid UPI ID must follow the format `localpart@handle`  \n"
            "Examples: `ajay@okaxis`, `shop@paytm`, `merchant@ybl`, `9876543210@upi`  \n"
            "Copy it exactly from your BHIM / PhonePe / Paytm profile and try again."
        )
    return None


def _validate_mobile(raw: str) -> tuple[str | None, str | None]:
    """
    Validate an Indian mobile number.
    Returns (normalised_10_digit, error_string).
    One of the two is always None.

    Accepted inputs:
      9876543210          plain 10-digit
      +919876543210       E.164 with +
      +91 98765 43210     E.164 with spaces
      91-9876543210       country-code without +, with hyphen
      919876543210        bare 12-digit with country code
    """
    cleaned = raw.strip().replace(" ", "").replace("-", "")
    m = _MOBILE_RE.match(cleaned)
    if not m:
        # Try stripping a bare '91' prefix (12-digit, no '+')
        if len(cleaned) == 12 and cleaned.startswith("91"):
            m = re.match(r'^([6-9]\d{9})$', cleaned[2:])
    if not m:
        return None, (
            f"**'{raw.strip()}'** is not a valid Indian mobile number.  \n"
            "Enter a 10-digit number starting with 6–9, "
            "optionally prefixed with +91, e.g. `9876543210` or `+919876543210`."
        )
    return m.group(1), None


# ---------------------------------------------------------------------------
# Shared QR rendering helper
# ---------------------------------------------------------------------------
def _render_qr_output(upi_string: str, pa_display: str, payee_name: str, payee_name_safe: str):
    """Render the QR image, download button and info messages."""
    try:
        import qrcode  # type: ignore
        from PIL import Image  # noqa: F401 – required by qrcode internally

        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=15,
            border=4,
        )
        qr.add_data(upi_string)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        img_bytes = buf.getvalue()
        img_b64 = base64.b64encode(img_bytes).decode()

        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown(
                f'<div class="qr-container">'
                f'<img src="data:image/png;base64,{img_b64}" '
                f'style="width:100%;max-width:240px;height:auto">'
                f'<p>{payee_name}</p>'
                f'<span style="color:#57606a;font-size:0.85rem">{pa_display}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            st.markdown("<br>", unsafe_allow_html=True)
            st.download_button(
                "📥 Download QR Code (PNG)",
                data=img_bytes,
                file_name=f"{payee_name_safe}_UPI_QR.png",
                mime="image/png",
                use_container_width=True,
            )

        st.success(
            f"✅ QR Code generated for **{payee_name}** (`{pa_display}`).  \n"
            "Download it, print it in A5 or A4 size, laminate it, and display it at your stall."
        )

        # Disclaimers — honesty-first
        st.warning(
            "⚠️ **Important — test before you use this QR code**  \n"
            "Scan this QR with a real UPI app (PhonePe, GPay, BHIM, Paytm) on a second phone "
            "and confirm the correct **merchant name** and **UPI ID** appear on the payment screen "
            "**before** you start accepting payments from customers.  \n\n"
            "**What this QR code does NOT guarantee:**  \n"
            "- It does not confirm that the UPI ID is registered or active.  \n"
            "- The merchant name shown to the payer is a display label only — "
            "it is not verified against any bank account or business registration.  \n"
            "- Always verify the payment has arrived in your bank app "
            "before handing over goods."
        )

        with st.expander("🔍 View UPI Payment String (for verification)"):
            st.code(upi_string, language="text")
            st.caption(
                "pa = payment address (UPI ID)  ·  "
                "pn = payee display name  ·  "
                "cu = currency  ·  "
                "am = amount (if set)"
            )

    except ImportError:
        st.error("QR code library not installed. Run: `pip install qrcode[pil]`")
        st.markdown(f"**Your UPI String**: `{upi_string}`")
        st.info("Paste the string above into any free online QR code generator.")


# ---------------------------------------------------------------------------
# Public entry points called from the UI
# ---------------------------------------------------------------------------
def _generate_qr(upi_id: str, payee_name: str, amount: str, note: str):
    """Generate a UPI QR from an explicit UPI ID."""

    upi_id = upi_id.strip()
    err = _validate_upi_id(upi_id)
    if err:
        st.error(err)
        return

    payee_name = payee_name.strip()

    upi_string = (
        "upi://pay"
        f"?pa={quote(upi_id, safe='')}"
        f"&pn={quote(payee_name, safe='')}"
    )
    if amount:
        amount = amount.strip()
        upi_string += f"&am={quote(amount, safe='')}"
    if note:
        note = note.strip()
        upi_string += f"&tn={quote(note, safe='')}"
    upi_string += "&cu=INR"

    _render_qr_output(upi_string, upi_id, payee_name, payee_name.replace(" ", "_"))


def _generate_qr_mobile(mobile_raw: str, payee_name: str, amount: str):
    """
    Handle the mobile-number input path.

    A bare 10-digit number is NOT automatically turned into a UPI ID —
    the user must confirm their actual UPI payment address first.
    We generate the QR with  pa=<number>@upi  as a best-effort hint,
    but show a prominent warning that this may not work if the number
    is not registered on the NPCI UPI handles (@upi / @ibl / etc.).
    """
    mobile, err = _validate_mobile(mobile_raw)
    if err:
        st.error(err)
        return

    payee_name = payee_name.strip()

    # Explain the ambiguity BEFORE generating anything
    st.warning(
        "⚠️ **Mobile Number ≠ UPI ID**  \n"
        f"Your 10-digit number **{mobile}** has been used with the `@upi` handle "
        f"(`{mobile}@upi`) as a best-effort payment address.  \n\n"
        "**This may not work** if your number is registered under a different handle "
        "(e.g. `@paytm`, `@okaxis`, `@ybl`).  \n\n"
        "To be sure:  \n"
        "1. Open **BHIM / PhonePe / Paytm / GPay** → Profile → Copy your exact UPI ID.  \n"
        "2. Switch to **UPI ID** mode above and paste it there.  \n\n"
        "This tool cannot verify whether your mobile number is registered with UPI "
        "or which handle it belongs to."
    )

    pa = f"{mobile}@upi"
    upi_string = (
        "upi://pay"
        f"?pa={quote(pa, safe='')}"
        f"&pn={quote(payee_name, safe='')}"
    )
    if amount:
        amount = amount.strip()
        upi_string += f"&am={quote(amount, safe='')}"
    upi_string += "&cu=INR"

    _render_qr_output(upi_string, pa, payee_name, payee_name.replace(" ", "_"))


# ---------------------------------------------------------------------------
# Page: Marketing Content Generator
# ---------------------------------------------------------------------------
def page_marketing():
    lang = st.session_state.get("lang_code", "en")
    st.markdown('<h2 class="section-title">📣 Marketing Content Generator</h2>', unsafe_allow_html=True)
    st.markdown("*Generate ready-to-use WhatsApp messages, social media posts, and festival announcements.*")

    with st.form("marketing_form"):
        c1, c2 = st.columns(2)
        with c1:
            business_name = st.text_input("Business Name *", placeholder="e.g., Meena's Tiffin")
            business_type = st.selectbox(
                "Business Type *",
                ["Food / Tiffin Stall", "Vegetable / Fruit Vendor", "Chai / Tea Stall",
                 "Clothing / Textile", "Mobile Accessories", "Household Items",
                 "Flowers / Puja Items", "Other"]
            )
            products = st.text_input("Main Products *", placeholder="e.g., Idli, Dosa, Vada")
        with c2:
            target_audience = st.text_input(
                "Target Customers",
                placeholder="e.g., Office workers, families, college students",
                value="Local residents and working people"
            )
            occasion = st.selectbox(
                "Content Purpose / Occasion *",
                ["Daily Promotion", "Weekend Special", "Festival Offer (Diwali)",
                 "Festival Offer (Pongal/Sankranti)", "Festival Offer (Holi)",
                 "Festival Offer (Eid)", "New Product Launch",
                 "Customer Appreciation", "General Marketing"]
            )

        submitted = st.form_submit_button(t("generate"), use_container_width=True)

    if submitted:
        if not business_name or not products:
            st.error("Please fill in required fields.")
        else:
            with st.spinner("Creating your marketing content..."):
                result, is_demo = ai.generate_marketing_content(
                    business_name, business_type, products,
                    target_audience, occasion, lang
                )
            st.markdown("---")
            show_result(result, is_demo)
            st.download_button(
                "📥 Download Content",
                data=result,
                file_name=f"{business_name.replace(' ','_')}_marketing.txt",
                mime="text/plain",
            )

    # Quick templates section
    st.markdown("---")
    st.markdown('<h4 style="color:#0a3d1f;font-weight:700">⚡ Quick Templates</h4>', unsafe_allow_html=True)
    st.markdown("*Copy and customize these templates for instant use:*")

    templates = {
        "📱 WhatsApp Daily Open": "🌅 Good Morning! We are OPEN today!\n📍 [Your Location]\n🕐 [Opening Hours]\n✨ Today's Special: [Item] – ₹[Price]\n💳 UPI/Cash accepted",
        "🎉 Weekend Special": "🎊 WEEKEND SPECIAL!\n[Item] at special price ₹[Price]\nOnly available Saturday & Sunday!\nFirst 20 customers get a free [small item]!\n📍 [Your Location]",
        "🙏 Festival Wishes": "Happy [Festival Name]! 🎉\nWishing you and your family joy and prosperity!\n🛒 Celebrating with Special [Festival] Thali at ₹[Price]\nPre-orders welcome! WhatsApp us.",
        "⭐ Thank You Post": "Thank you to all our wonderful customers! 🙏\nYour love and support means everything.\nWe've served [X] happy customers this month!\nTell your friends about us! #[YourArea]Food",
    }

    for title, template in templates.items():
        with st.expander(title):
            st.code(template, language=None)


# ---------------------------------------------------------------------------
# Page: Government Schemes
# ---------------------------------------------------------------------------
def page_schemes():
    lang = st.session_state.get("lang_code", "en")
    st.markdown('<h2 class="section-title">🏛️ Government Schemes & Benefits</h2>', unsafe_allow_html=True)
    st.markdown("*Discover loans, grants, and government support available for street vendors.*")

    # Quick info cards
    cols = st.columns(3)
    schemes_highlight = [
        ("PM SVANidhi", "₹10K–₹50K loan\nNo collateral\n7% interest subsidy"),
        ("MUDRA Loan", "Up to ₹10 lakhs\nShishu/Kishore/Tarun\nAny bank"),
        ("Cashback", "₹1,200/year\nFor digital payments\nAuto-credit"),
    ]
    for col, (name, details) in zip(cols, schemes_highlight):
        with col:
            st.markdown(
                f'<div class="metric-card">'
                f'<div style="font-size:1.1rem;font-weight:700;color:#0a3d1f">{name}</div>'
                f'<div style="color:#374151;font-size:0.85rem;margin-top:0.5rem;white-space:pre-line">{details}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<h4 style="color:#0a3d1f;font-weight:700">🔍 Ask About Government Schemes</h4>', unsafe_allow_html=True)

    with st.form("schemes_form"):
        c1, c2 = st.columns([2, 1])
        with c1:
            query = st.text_area(
                "What would you like to know?",
                placeholder="e.g., How do I apply for PM SVANidhi loan? What documents are needed? Are there schemes for women vendors?",
                height=100,
                value="How can I get a loan for my street vendor business?"
            )
        with c2:
            state = st.selectbox(
                "Your State",
                ["General (All India)", "Tamil Nadu", "Maharashtra", "Delhi",
                 "Karnataka", "Gujarat", "Rajasthan", "Uttar Pradesh",
                 "West Bengal", "Other"]
            )
            vendor_type = st.selectbox("Vendor Type", ["Food Vendor", "Vegetable/Fruit", "Clothing", "Other"])

        submitted = st.form_submit_button("🔍 Find Relevant Schemes", use_container_width=True)

    if submitted:
        if not query.strip():
            st.error("Please enter your question.")
        else:
            # Enrich the query with vendor type context so the response is more relevant
            enriched_query = f"{query} (Vendor type: {vendor_type})"
            with st.spinner("Searching knowledge base and generating answer..."):
                result, is_demo = ai.get_scheme_info(enriched_query, state, lang)
            st.markdown("---")
            show_result(result, is_demo)

    # Static quick-reference section
    st.markdown("---")
    st.markdown('<h4 style="color:#0a3d1f;font-weight:700">📋 Quick Reference</h4>', unsafe_allow_html=True)

    with st.expander("🏦 PM SVANidhi – How to Apply"):
        st.markdown(
            """
1. Visit **www.pmsvanidhi.mohua.gov.in** or download the PM SVANidhi app
2. Contact your nearest **Common Service Centre (CSC)**
3. Visit your **local municipality (ULB)** office

**Documents needed:**
- Aadhaar Card
- Voter ID or any government ID
- Mobile number linked to Aadhaar
- Passport photo
- Certificate of Vending (if available)

**Loan amounts:** ₹10,000 → ₹20,000 → ₹50,000 (with timely repayments)
            """
        )

    with st.expander("💰 MUDRA Loan – Key Facts"):
        st.markdown(
            """
**Three levels:**
- **Shishu**: Up to ₹50,000 – for new businesses
- **Kishore**: ₹50,001 to ₹5 lakhs – for growing businesses
- **Tarun**: ₹5 lakhs to ₹10 lakhs – for established businesses

**Where to apply:** Any public/private bank, or www.mudra.org.in

**No collateral required** for Shishu and most Kishore loans.
            """
        )

    with st.expander("🍽️ FSSAI Registration (Food Vendors)"):
        st.markdown(
            """
**Who needs it?** All vendors selling food items.

**Types:**
- **Basic Registration**: Annual turnover below ₹12 lakhs → Only ₹100/year!
- **State License**: ₹12 lakhs to ₹20 crores

**How to register:** Visit **foscos.fssai.gov.in**

**Benefits:** Legal protection, customer trust, required for online food delivery platforms.
            """
        )

    with st.expander("📋 Certificate of Vending"):
        st.markdown(
            """
**What is it?** Official document that recognizes you as a registered street vendor.

**How to get:**
1. Visit your local **Urban Local Body (ULB)** / Municipality
2. Town Vending Committee (TVC) will verify your details
3. Receive your Certificate

**Benefits:**
- Protection from police harassment
- Required for PM SVANidhi loan
- Legal right to vend in your zone
            """
        )


# ---------------------------------------------------------------------------
# Page: Business Visibility
# ---------------------------------------------------------------------------
def page_visibility():
    lang = st.session_state.get("lang_code", "en")
    st.markdown('<h2 class="section-title">📍 Local Business Visibility</h2>', unsafe_allow_html=True)
    st.markdown("*Get more customers with practical visibility strategies.*")

    with st.form("visibility_form"):
        c1, c2 = st.columns(2)
        with c1:
            business_type = st.selectbox(
                "Your Business Type *",
                ["Food / Tiffin Stall", "Vegetable / Fruit Vendor", "Chai / Tea Stall",
                 "Clothing / Textile", "Mobile Accessories", "Other"]
            )
            location = st.text_input("Your Location *", placeholder="e.g., Tambaram, Chennai")
        with c2:
            current_channels = st.multiselect(
                "Current Marketing Channels",
                ["Word of mouth only", "WhatsApp", "Facebook", "Instagram",
                 "Local flyers/banners", "Google Maps", "Justdial"],
                default=["Word of mouth only"]
            )
            budget = st.select_slider(
                "Monthly Marketing Budget",
                options=["₹0 (Free only)", "₹100-500", "₹500-1000", "₹1000-2000", "₹2000+"],
                value="₹0 (Free only)"
            )

        submitted = st.form_submit_button(t("generate"), use_container_width=True)

    if submitted:
        if not location:
            st.error("Please enter your location.")
        else:
            channels_str = ", ".join(current_channels) if current_channels else "none"
            with st.spinner("Generating visibility strategy..."):
                result, is_demo = ai.get_visibility_suggestions(
                    business_type, location, channels_str, budget, lang
                )
            st.markdown("---")
            show_result(result, is_demo)

    # Checklist section
    st.markdown("---")
    st.markdown('<h4 style="color:#0a3d1f;font-weight:700">✅ Visibility Checklist</h4>', unsafe_allow_html=True)

    checklist = {
        "🆓 Free Digital Actions": [
            "Register on Google My Business (get found on 'near me' searches)",
            "List on Justdial.com (India's biggest local search)",
            "Create WhatsApp Business profile with catalog",
            "Add your business to Google Maps with correct pin",
            "Ask 5 regular customers to leave Google reviews",
        ],
        "📱 Social Media (Low Effort)": [
            "Create Facebook Page for your business",
            "Join your area's local WhatsApp groups",
            "Post WhatsApp status daily (new arrivals, today's special)",
            "Take and share good photos of your products",
        ],
        "🎨 Physical Improvements": [
            "Make a clear, colorful business name board",
            "Display UPI/PhonePe/GPay payment logos",
            "Print and laminate your UPI QR code",
            "Keep your stall area clean and organized",
            "Display your FSSAI license (food vendors)",
        ],
    }

    for category, items in checklist.items():
        with st.expander(category, expanded=True):
            for item in items:
                st.checkbox(item, key=f"check_{item[:20]}")


# ---------------------------------------------------------------------------
# Page: Ask Anything
# ---------------------------------------------------------------------------
def page_ask_anything():
    lang = st.session_state.get("lang_code", "en")
    st.markdown('<h2 class="section-title">💬 Ask Anything</h2>', unsafe_allow_html=True)
    st.markdown("*Have a business question? Ask in your language and get a helpful answer.*")

    # Suggested questions
    st.markdown('<h4 style="color:#0a3d1f;font-weight:700">💡 Popular Questions</h4>', unsafe_allow_html=True)
    suggested = [
        "How do I get a PM SVANidhi loan?",
        "How to set up UPI payment at my stall?",
        "How to price my products correctly?",
        "How to get more customers?",
        "What is FSSAI registration?",
        "How to keep accounts for my business?",
    ]
    cols = st.columns(3)
    for i, q in enumerate(suggested):
        with cols[i % 3]:
            if st.button(q, key=f"sq_{i}", use_container_width=True):
                st.session_state["prefill_question"] = q

    st.markdown("---")
    # Read prefill without popping yet — Streamlit reruns on button click,
    # so we must keep the value in session_state until the form renders.
    # We only clear it after the form has had a chance to pick it up.
    prefill = st.session_state.get("prefill_question", "")

    with st.form("ask_form"):
        question = st.text_area(
            "Your Question",
            value=prefill,
            placeholder="Type your question here in English, Hindi, Tamil, or Marathi...",
            height=120,
        )
        submitted = st.form_submit_button("🔍 Get Answer", use_container_width=True)

    # Clear the prefill after the form has rendered so it doesn't persist next rerun
    if "prefill_question" in st.session_state:
        del st.session_state["prefill_question"]

    if submitted:
        if not question.strip():
            st.error("Please enter a question.")
        else:
            with st.spinner("Finding the best answer for you..."):
                result, is_demo = ai.answer_general_question(question, lang)
            st.markdown("---")
            show_result(result, is_demo)


# ---------------------------------------------------------------------------
# Main router
# ---------------------------------------------------------------------------
def main():
    render_sidebar()

    page = st.session_state.get("page", "Dashboard")

    if page == "Dashboard":
        page_dashboard()
    elif page == "Business Profile":
        page_business_profile()
    elif page == "Smart Pricing":
        page_smart_pricing()
    elif page == "UPI & Payments":
        page_upi_payments()
    elif page == "Marketing Content":
        page_marketing()
    elif page == "Government Schemes":
        page_schemes()
    elif page == "Business Visibility":
        page_visibility()
    elif page == "Ask Anything":
        page_ask_anything()
    else:
        page_dashboard()

    # Footer
    st.markdown(
        '<div class="app-footer">StreetSmart AI – Street Vendor Digitalization Agent<br>'
        'Powered by IBM Granite via watsonx.ai | Built with Streamlit<br>'
        '© 2024 | For educational and demonstration purposes</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
