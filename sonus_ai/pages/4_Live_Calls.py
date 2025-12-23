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
    import asyncio

    calls = []
    try:
        from core.signalwire_manager import get_signalwire_manager

        manager = get_signalwire_manager()
        # list_active_calls is async, need to run it properly
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        call_sids = loop.run_until_complete(manager.list_active_calls())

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

# Filter to only show connected calls (in-progress), not ringing/queued
calls = [
    c
    for c in calls_dict.values()
    if c.get("status") in ("in-progress", "in_progress")
    and c.get("status") not in ("ringing", "queued", "initiated")
]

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

                # Inline Listen button with audio player
                import streamlit.components.v1 as components

                # Use a clean ID for JavaScript (no dashes)
                clean_id = call_sid[:8].replace("-", "")
                ws_url = f"wss://dialer.ringai.us/media/listen/{call_sid}"

                audio_player_html = f'''
                <div style="display:flex;align-items:center;gap:8px;padding:8px;background:#1e1e2e;border-radius:6px;">
                    <button id="btn_{clean_id}" onclick="toggle_{clean_id}()" style="padding:6px 14px;background:#3b82f6;color:#fff;border:none;border-radius:4px;cursor:pointer;font-size:13px;">🎧 Listen</button>
                    <span id="st_{clean_id}" style="color:#888;font-size:11px;"></span>
                    <div style="flex:1;height:5px;background:#333;border-radius:3px;overflow:hidden;min-width:60px;">
                        <div id="bar_{clean_id}" style="height:100%;width:0%;background:linear-gradient(90deg,#00ff88,#00ccff);transition:width 0.1s;"></div>
                    </div>
                </div>
                <script>
                (function(){{
                    var id="{clean_id}",wsUrl="{ws_url}",ws,ctx,gain,nxt=0,on=false;
                    var M=new Int16Array(256);
                    for(var i=0;i<256;i++){{var m=i^255,s=(m&128)?-1:1,e=(m>>4)&7,t=m&15;M[i]=s*(((t<<3)+132)<<e)-s*132;}}
                    function dec(b){{var d=atob(b),o=new Float32Array(d.length);for(var i=0;i<d.length;i++)o[i]=M[d.charCodeAt(i)&255]/32768;return o;}}
                    function rs(s,r){{var R=r/8000,L=Math.round(s.length*R),o=new Float32Array(L);for(var i=0;i<L;i++){{var p=i/R,f=p|0;o[i]=s[f]*(1-p+f)+(s[f+1]||s[f])*(p-f);}}return o;}}
                    function play(smp){{if(!ctx)return;var r=rs(smp,ctx.sampleRate),b=ctx.createBuffer(1,r.length,ctx.sampleRate);b.getChannelData(0).set(r);var src=ctx.createBufferSource();src.buffer=b;src.connect(gain);var now=ctx.currentTime;if(nxt<now)nxt=now;src.start(nxt);nxt+=b.duration;var mx=0;for(var x of smp)if(Math.abs(x)>mx)mx=Math.abs(x);document.getElementById("bar_"+id).style.width=Math.min(mx*150,100)+"%";}}
                    window["toggle_"+id]=async function(){{
                        if(on){{if(ws)ws.close();if(ctx)ctx.close();ws=ctx=null;on=false;document.getElementById("btn_"+id).textContent="🎧 Listen";document.getElementById("btn_"+id).style.background="#3b82f6";document.getElementById("st_"+id).textContent="";document.getElementById("bar_"+id).style.width="0%";return;}}
                        ctx=new(window.AudioContext||window.webkitAudioContext)();gain=ctx.createGain();gain.gain.value=5;gain.connect(ctx.destination);
                        ws=new WebSocket(wsUrl);var n=0,snd=0;
                        ws.onopen=function(){{on=true;document.getElementById("btn_"+id).textContent="⏹ Stop";document.getElementById("btn_"+id).style.background="#ef4444";document.getElementById("st_"+id).textContent="Connected";}};
                        ws.onmessage=async function(e){{var m=JSON.parse(e.data);if(m.type==="audio"&&m.payload){{n++;var smp=dec(m.payload);if(smp.some(function(x){{return Math.abs(x)>0.01;}}))snd++;if(ctx.state==="suspended")await ctx.resume();play(smp);document.getElementById("st_"+id).textContent=m.source+" "+n+"/"+snd;}}}};
                        ws.onclose=function(){{on=false;document.getElementById("btn_"+id).textContent="🎧 Listen";document.getElementById("btn_"+id).style.background="#3b82f6";}};
                    }};
                }})();
                </script>
                '''
                components.html(audio_player_html, height=45)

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
