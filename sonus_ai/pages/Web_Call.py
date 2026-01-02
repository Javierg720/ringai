"""
Web Call Page - xAI Grok Speech-to-Speech Voice Agent

Direct integration with xAI's real-time speech-to-speech API.
No separate STT or TTS needed - pure end-to-end voice.

SECURE HTTPS CONNECTION REQUIRED for microphone access!
"""

import streamlit as st

from utils.styling import apply_ios_styling, render_sidebar

apply_ios_styling()
render_sidebar("Web Call")

# Create a direct link to open the Grok Voice page in new tab with secure WebSocket
st.markdown("""
<div style="text-align: center; padding: 30px;">
    <h2>🎤 xAI Grok Voice - Speech-to-Speech AI Assistant</h2>
    <p style="color: #666;">Click the button below to open the secure voice interface</p>
</div>
<div style="display: flex; justify-content: center; margin-bottom: 20px;">
    <a href="https://dialer.ringai.us/static/grok-call.html" target="_blank" style="background: linear-gradient(135deg, #22c55e, #16a34a); color: white; padding: 16px 32px; border-radius: 12px; text-decoration: none; font-weight: 600; display: inline-block; box-shadow: 0 4px 15px rgba(34, 197, 94, 0.4);">
        📞 Open Grok Voice (Secure)
    </a>
</div>

<style>
    a:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(34, 197, 94, 0.6);
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
### 🔧 How to Use

1. **Click the green button above** - Opens Grok Voice in a new secure tab
2. **Allow microphone access** - Browser will ask for permission  
3. **Click "Call Grok"** - Connects to xAI Grok real-time API
4. **Start talking** - Pure speech-to-speech, no separate STT/TTS needed!

> **Note:** The Grok Voice server uses xAI Grok's realtime WebSocket API for true speech-to-speech (no intermediate steps!)
""", unsafe_allow_html=True)
