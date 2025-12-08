"""
Sonus AI - Live Calls Monitoring
Real-time call monitoring with call SID, duration, transcript snippets, bot state, and takeover.
"""

import streamlit as st
import time
import json
import requests
from datetime import datetime
from typing import Dict, List, Any, Optional

from utils.styling import apply_ios_styling, render_sidebar
from utils.storage import get_db

# Apply styling first
apply_ios_styling()
render_sidebar("Live Calls")

# Initialize session state
if "selected_call" not in st.session_state:
    st.session_state.selected_call = None
if "live_transcripts" not in st.session_state:
    st.session_state.live_transcripts = {}
if "call_cache" not in st.session_state:
    st.session_state.call_cache = {}
if "last_event_time" not in st.session_state:
    st.session_state.last_event_time = None


def format_duration(seconds: int) -> str:
    """Format seconds as MM:SS or HH:MM:SS."""
    if seconds < 3600:
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"
    else:
        hours, remainder = divmod(seconds, 3600)
        mins, secs = divmod(remainder, 60)
        return f"{hours:02d}:{mins:02d}:{secs:02d}"


def get_bot_state_display(state: str) -> tuple:
    """Get display info for bot state."""
    states = {
        "listening": ("🎧", "#3b82f6", "Listening"),
        "speaking": ("🗣️", "#22c55e", "Speaking"),
        "takeover": ("👤", "#f59e0b", "Live Agent"),
        "processing": ("⚙️", "#8b5cf6", "Processing"),
    }
    return states.get(state, ("❓", "#6b7280", state))


def get_status_color(status: str) -> str:
    """Get color for call status indicator."""
    colors = {
        "queued": "#b8b8b8",
        "ringing": "#FF9F0A",
        "in-progress": "#30D158",
        "completed": "#3b82f6",
        "busy": "#e85d04",
        "failed": "#ef4444",
        "no-answer": "#ef4444",
    }
    return colors.get(status, "#d0d0d0")


def get_active_calls_from_api() -> List[Dict[str, Any]]:
    """Get active calls from the API server."""
    try:
        response = requests.get("http://localhost:8080/calls/active", timeout=3)
        if response.status_code == 200:
            data = response.json()
            return data.get("calls", [])
    except:
        pass
    return []


def get_live_calls_from_signalwire() -> List[Dict[str, Any]]:
    """Get live calls directly from SignalWire API (fallback method)."""
    calls = []
    try:
        from core.signalwire_manager import get_signalwire_manager

        manager = get_signalwire_manager()
        call_sids = manager.list_active_calls()

        for sid in call_sids:
            try:
                call = manager.client.calls(sid).fetch()
                duration = call.duration or 0
                if call.start_time:
                    duration = int(
                        (
                            datetime.now() - call.start_time.replace(tzinfo=None)
                        ).total_seconds()
                    )

                calls.append(
                    {
                        "call_sid": sid,
                        "from_number": call.from_,
                        "to_number": call.to,
                        "status": call.status,
                        "direction": call.direction,
                        "duration": duration,
                        "start_time": call.start_time,
                        "state": "listening",  # Default state
                    }
                )
            except Exception:
                calls.append(
                    {
                        "call_sid": sid,
                        "status": "in-progress",
                        "duration": 0,
                        "state": "listening",
                    }
                )
    except Exception as e:
        st.error(f"Cannot connect to SignalWire: {e}")
    return calls


def takeover_call(call_sid: str) -> bool:
    """Take over a call from the bot."""
    try:
        response = requests.post(
            f"http://localhost:8080/calls/{call_sid}/takeover", timeout=5
        )
        return response.status_code == 200
    except:
        return False


def release_call(call_sid: str) -> bool:
    """Release a call back to the bot."""
    try:
        response = requests.post(
            f"http://localhost:8080/calls/{call_sid}/release", timeout=5
        )
        return response.status_code == 200
    except:
        return False


def hangup_call(call_sid: str) -> bool:
    """Hang up a call."""
    try:
        response = requests.post(
            f"http://localhost:8080/calls/{call_sid}/hangup", timeout=5
        )
        return response.status_code == 200
    except:
        return False


# ==================== MAIN UI ====================

st.title("Live Calls")
st.caption("Monitor active streams with real-time transcripts and bot state")

# Get calls from API first, fallback to SignalWire
api_calls = get_active_calls_from_api()
sw_calls = get_live_calls_from_signalwire()

# Merge calls - API has more detail
calls_dict = {}
for call in sw_calls:
    calls_dict[call["call_sid"]] = call

for call in api_calls:
    sid = call["call_sid"]
    if sid in calls_dict:
        calls_dict[sid].update(call)
    else:
        calls_dict[sid] = call

calls = list(calls_dict.values())

# Stats row
st.markdown("### Overview")
stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)

with stat_col1:
    st.metric("Active Calls", len(calls))

with stat_col2:
    speaking = len(
        [c for c in calls if c.get("state") == "speaking" or c.get("is_speaking")]
    )
    st.metric("Speaking", speaking)

with stat_col3:
    listening = len([c for c in calls if c.get("state") == "listening"])
    st.metric("Listening", listening)

with stat_col4:
    takeover = len(
        [c for c in calls if c.get("state") == "takeover" or c.get("takeover_active")]
    )
    st.metric("Live Agent", takeover)

st.markdown("---")

if not calls:
    st.markdown(
        """
        <div style="
            background: #ffffff;
            border-radius: 12px;
            border: 1px solid rgba(0,0,0,0.08);
            border-top: 3px solid #007AFF;
            padding: 3rem;
            text-align: center;
            color: #6e6e73;
        ">
            <div style="font-size: 2.5rem; margin-bottom: 1rem;">📞</div>
            <div style="font-size: 1.25rem; margin-bottom: 0.5rem; color: #007AFF;">No Active Calls</div>
            <div style="font-size: 0.9rem;">Start a campaign to see live calls here</div>
        </div>
    """,
        unsafe_allow_html=True,
    )
else:
    # Display calls in a table-like format
    st.markdown("### Active Streams")

    for call in calls:
        call_sid = call.get("call_sid", "")
        short_sid = call_sid[:12] + "..." if len(call_sid) > 12 else call_sid

        # Get state info
        state = call.get("state", "listening")
        if call.get("takeover_active"):
            state = "takeover"
        elif call.get("is_speaking"):
            state = "speaking"

        state_icon, state_color, state_label = get_bot_state_display(state)

        # Get duration
        duration = call.get("duration", 0)
        if not duration and call.get("start_time"):
            try:
                start = call["start_time"]
                if isinstance(start, datetime):
                    duration = int(
                        (datetime.now() - start.replace(tzinfo=None)).total_seconds()
                    )
            except:
                pass

        # Get phone/name
        phone = call.get("to_number") or call.get("caller_phone") or "Unknown"
        name = call.get("lead_name") or call.get("caller_name") or ""
        display = f"{name} ({phone})" if name else phone

        # Transcript snippet
        snippet = call.get("transcript_snippet", "")
        if len(snippet) > 80:
            snippet = snippet[:80] + "..."

        # Create expandable card for each call
        with st.expander(
            f"{state_icon} {short_sid} | {display} | {format_duration(duration)} | {state_label}",
            expanded=(st.session_state.selected_call == call_sid),
        ):
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown(f"**Call SID:** `{call_sid}`")
                st.markdown(f"**Phone:** {phone}")
                if name:
                    st.markdown(f"**Name:** {name}")
                st.markdown(f"**Duration:** {format_duration(duration)}")
                st.markdown(
                    f"**Status:** <span style='color:{get_status_color(call.get('status', 'in-progress'))}'>{call.get('status', 'in-progress')}</span>",
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f"**Bot State:** <span style='color:{state_color}'>{state_icon} {state_label}</span>",
                    unsafe_allow_html=True,
                )

                if snippet:
                    st.markdown("**Last Transcript:**")
                    st.caption(f'"{snippet}"')

            with col2:
                st.markdown("**Controls**")

                # Takeover / Release button
                if state == "takeover":
                    if st.button(
                        "🤖 Release to Bot",
                        key=f"release_{call_sid}",
                        use_container_width=True,
                        type="primary",
                    ):
                        if release_call(call_sid):
                            st.success("Released to bot!")
                            time.sleep(0.5)
                            st.rerun()
                        else:
                            st.error("Failed to release")
                else:
                    if st.button(
                        "👤 Take Over",
                        key=f"takeover_{call_sid}",
                        use_container_width=True,
                        type="secondary",
                    ):
                        if takeover_call(call_sid):
                            st.success("Takeover active!")
                            st.session_state.selected_call = call_sid
                            time.sleep(0.5)
                            st.rerun()
                        else:
                            st.error("Failed to take over")

                # Listen button
                listen_key = f"listen_{call_sid}"
                if st.button(
                    "🎧 Listen",
                    key=listen_key,
                    use_container_width=True,
                    type="secondary",
                ):
                    st.session_state[f"listening_{call_sid}"] = True
                    st.rerun()

                # Show audio player if listening
                if st.session_state.get(f"listening_{call_sid}"):
                    st.markdown("**🔊 Live Audio**")
                    # Get WebSocket URL for this call
                    ws_url = f"wss://dialer.ringai.us/media/listen/{call_sid}"

                    # Inject JavaScript audio player
                    import streamlit.components.v1 as components

                    audio_player_html = f'''
                    <div id="audio-status-{call_sid[:8]}" style="padding: 10px; background: #1a1a2e; border-radius: 8px; margin: 5px 0;">
                        <div style="color: #00ff88; font-size: 12px; margin-bottom: 5px;">● Listening to call...</div>
                        <div id="audio-level-{call_sid[:8]}" style="height: 4px; background: #333; border-radius: 2px; overflow: hidden;">
                            <div id="level-bar-{call_sid[:8]}" style="height: 100%; width: 0%; background: linear-gradient(90deg, #00ff88, #00ccff); transition: width 0.1s;"></div>
                        </div>
                        <button onclick="stopListening_{call_sid[:8]}()" style="margin-top: 8px; padding: 4px 12px; background: #ff4444; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 11px;">Stop</button>
                    </div>
                    <script>
                        (function() {{
                            const callSid = "{call_sid}";
                            const wsUrl = "{ws_url}";
                            let audioContext = null;
                            let ws = null;
                            
                            // Mulaw decode table
                            const MULAW_DECODE = new Int16Array(256);
                            for (let i = 0; i < 256; i++) {{
                                let m = ~i;
                                let sign = (m & 0x80) ? -1 : 1;
                                let exponent = (m >> 4) & 0x07;
                                let mantissa = m & 0x0F;
                                let sample = ((mantissa << 3) + 0x84) << exponent;
                                MULAW_DECODE[i] = sign * (sample - 0x84);
                            }}
                            
                            function decodeMulaw(base64) {{
                                const bytes = atob(base64);
                                const samples = new Float32Array(bytes.length);
                                for (let i = 0; i < bytes.length; i++) {{
                                    samples[i] = MULAW_DECODE[bytes.charCodeAt(i) & 0xFF] / 32768.0;
                                }}
                                return samples;
                            }}
                            
                            function initAudio() {{
                                if (!audioContext) {{
                                    audioContext = new (window.AudioContext || window.webkitAudioContext)({{sampleRate: 8000}});
                                }}
                                return audioContext;
                            }}
                            
                            function playAudio(samples) {{
                                const ctx = initAudio();
                                const buffer = ctx.createBuffer(1, samples.length, 8000);
                                buffer.getChannelData(0).set(samples);
                                const source = ctx.createBufferSource();
                                source.buffer = buffer;
                                source.connect(ctx.destination);
                                source.start();
                                
                                // Update level bar
                                const maxSample = Math.max(...samples.map(Math.abs));
                                const levelBar = document.getElementById("level-bar-{call_sid[:8]}");
                                if (levelBar) {{
                                    levelBar.style.width = (maxSample * 100) + "%";
                                }}
                            }}
                            
                            function connect() {{
                                ws = new WebSocket(wsUrl);
                                ws.onopen = () => console.log("Connected to call audio");
                                ws.onmessage = (event) => {{
                                    try {{
                                        const msg = JSON.parse(event.data);
                                        if (msg.type === "audio" && msg.payload) {{
                                            const samples = decodeMulaw(msg.payload);
                                            playAudio(samples);
                                        }}
                                    }} catch(e) {{ console.error(e); }}
                                }};
                                ws.onclose = () => {{
                                    const status = document.getElementById("audio-status-{call_sid[:8]}");
                                    if (status) status.querySelector("div").textContent = "○ Disconnected";
                                }};
                            }}
                            
                            window.stopListening_{call_sid[:8]} = function() {{
                                if (ws) ws.close();
                                if (audioContext) audioContext.close();
                                const status = document.getElementById("audio-status-{call_sid[:8]}");
                                if (status) status.remove();
                            }};
                            
                            connect();
                        }})();
                    </script>
                    '''
                    components.html(audio_player_html, height=80)

                # Hangup button
                if st.button(
                    "📴 Hang Up",
                    key=f"hangup_{call_sid}",
                    use_container_width=True,
                    type="secondary",
                ):
                    if hangup_call(call_sid):
                        st.success("Call ended")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error("Failed to hang up")

st.markdown("---")

# Refresh controls
refresh_col1, refresh_col2, refresh_col3 = st.columns([2, 1, 1])

with refresh_col1:
    st.caption("Sonus AI - Live Call Monitoring")

with refresh_col2:
    auto_refresh = st.checkbox("Auto-refresh (5s)", value=False, key="auto_refresh")

with refresh_col3:
    if st.button("🔄 Refresh", key="manual_refresh", use_container_width=True):
        st.rerun()

# Auto-refresh
if auto_refresh:
    import streamlit.components.v1 as components

    components.html(
        """
        <script>
            setTimeout(function() {
                window.parent.location.reload();
            }, 5000);
        </script>
        """,
        height=0,
    )
