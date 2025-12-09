"""
AI Agents Management - Sonus AI (Simplified)
Create, edit, and test AI voice agents.

Design principles:
- Single unified form (edit if agent selected, create if not)
- Minimal session state (only what's needed for UI flow)
- Direct database operations
- No voice training protocol complexity
"""

from dotenv import load_dotenv

load_dotenv()

import streamlit as st
import base64
import asyncio
import nest_asyncio
from pathlib import Path
import os

nest_asyncio.apply()

from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar
from utils.config import get_config

# Constants
API_BASE_URL = os.getenv("API_BASE_URL", "https://dialer.ringai.us")

TEST_VOICE_PHRASE = (
    "Hi there! This is a test of the voice you selected. "
    "I hope this sounds natural and pleasant to you. "
    "Let me know if you'd like to try a different voice."
)

# Edge TTS voices - the good ones for sales
EDGE_VOICES = {
    # Female voices - US English
    "en-US-AvaNeural": "Ava (Female) - Best for Sales",
    "en-US-AvaMultilingualNeural": "Ava Multilingual (Female) - Versatile",
    "en-US-EmmaNeural": "Emma (Female) - Warm & Friendly",
    "en-US-EmmaMultilingualNeural": "Emma Multilingual (Female) - Natural",
    "en-US-JennyNeural": "Jenny (Female) - Clear & Natural",
    "en-US-AriaNeural": "Aria (Female) - Expressive",
    "en-US-AnaNeural": "Ana (Female) - Young & Bright",
    "en-US-MichelleNeural": "Michelle (Female) - Professional",
    # Male voices - US English
    "en-US-AndrewNeural": "Andrew (Male) - Best for Sales",
    "en-US-BrianNeural": "Brian (Male) - Professional",
    "en-US-GuyNeural": "Guy (Male) - Confident",
    "en-US-ChristopherNeural": "Christopher (Male) - Authoritative",
    "en-US-EricNeural": "Eric (Male) - Deep",
    "en-US-RogerNeural": "Roger (Male) - Warm",
    "en-US-SteffanNeural": "Steffan (Male) - Casual",
    "en-US-AndrewMultilingualNeural": "Andrew Multilingual (Male) - Versatile",
    "en-US-BrianMultilingualNeural": "Brian Multilingual (Male) - Smooth",
}

# Deepgram Aura TTS voices - Low latency, high quality
DEEPGRAM_VOICES = {
    # Female voices
    "deepgram-Asteria": "Deepgram: Asteria (Female) - Warm & Professional - BEST",
    "deepgram-Luna": "Deepgram: Luna (Female) - Soft & Gentle",
    "deepgram-Stella": "Deepgram: Stella (Female) - Clear & Bright",
    "deepgram-Athena": "Deepgram: Athena (Female) - Confident & Strong",
    "deepgram-Hera": "Deepgram: Hera (Female) - Authoritative",
    # Male voices
    "deepgram-Orion": "Deepgram: Orion (Male) - Deep & Professional - BEST",
    "deepgram-Arcas": "Deepgram: Arcas (Male) - Warm & Friendly",
    "deepgram-Perseus": "Deepgram: Perseus (Male) - Clear & Articulate",
    "deepgram-Angus": "Deepgram: Angus (Male) - Casual & Relaxed",
    "deepgram-Orpheus": "Deepgram: Orpheus (Male) - Smooth & Calm",
}

# Combined voice options for UI
ALL_VOICES = {**EDGE_VOICES, **DEEPGRAM_VOICES}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


from typing import Optional


def generate_test_audio_deepgram(voice_model: str, text: str) -> Optional[bytes]:
    """Generate test audio using Deepgram TTS API."""
    import httpx

    # Get Deepgram API key from config
    config = get_config()
    api_key = config.DEEPGRAM_API_KEY

    if not api_key:
        st.error("Deepgram API key not configured")
        return None

    # Extract voice name (remove 'deepgram-' prefix)
    voice_name = voice_model[9:] if voice_model.startswith("deepgram-") else voice_model

    # Map voice name to Deepgram model
    voice_models = {
        "Asteria": "aura-asteria-en",
        "Luna": "aura-luna-en",
        "Stella": "aura-stella-en",
        "Athena": "aura-athena-en",
        "Hera": "aura-hera-en",
        "Orion": "aura-orion-en",
        "Arcas": "aura-arcas-en",
        "Perseus": "aura-perseus-en",
        "Angus": "aura-angus-en",
        "Orpheus": "aura-orpheus-en",
    }
    model = voice_models.get(voice_name, "aura-asteria-en")

    try:
        response = httpx.post(
            f"https://api.deepgram.com/v1/speak?model={model}",
            json={"text": text},
            headers={
                "Authorization": f"Token {api_key}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

        if response.status_code == 200:
            return response.content  # Returns MP3
        else:
            st.error(
                f"Deepgram TTS error: {response.status_code} - {response.text[:200]}"
            )
            return None
    except Exception as e:
        st.error(f"Deepgram TTS error: {e}")
    return None


def generate_test_audio(
    voice_model: str, text: str = TEST_VOICE_PHRASE
) -> Optional[bytes]:
    """Generate test audio using Edge TTS or Deepgram TTS API."""
    import httpx

    # Use Deepgram TTS for Deepgram voices
    if voice_model.startswith("deepgram-"):
        return generate_test_audio_deepgram(voice_model, text)

    # Edge TTS for other voices
    tts_url = f"{API_BASE_URL}/tts/v1/audio/speech"
    try:
        # Try local first
        local_check = httpx.get("http://localhost:5050/v1/models", timeout=2.0)
        if local_check.status_code == 200:
            tts_url = "http://localhost:5050/v1/audio/speech"
    except:
        pass

    try:
        response = httpx.post(
            tts_url,
            json={
                "model": "tts-1",
                "input": text,
                "voice": voice_model,
                "response_format": "mp3",
                "speed": 1.0,
            },
            timeout=30.0,
        )
        if response.status_code == 200:
            return response.content
    except Exception as e:
        st.error(f"TTS error: {e}")
    return None


def play_audio(audio_bytes: bytes, mime_type: str = "audio/mp3"):
    """Auto-play audio in browser."""
    b64 = base64.b64encode(audio_bytes).decode()
    st.markdown(
        f'<audio autoplay><source src="data:{mime_type};base64,{b64}" type="{mime_type}"></audio>',
        unsafe_allow_html=True,
    )


# ============================================================================
# PAGE SETUP
# ============================================================================

apply_ios_styling()
render_sidebar("Agents")

st.markdown('<h1 style="color: #007AFF;">AI Agents</h1>', unsafe_allow_html=True)

db = get_db()

# Minimal session state - just track which agent we're editing (None = create new)
if "selected_agent_id" not in st.session_state:
    st.session_state.selected_agent_id = None

# Show save confirmation message if set
if st.session_state.get("save_success_msg"):
    st.success(st.session_state.save_success_msg)
    st.session_state.save_success_msg = None

if st.session_state.get("save_error_msg"):
    st.error(st.session_state.save_error_msg)
    st.session_state.save_error_msg = None

# ============================================================================
# AGENT LIST & SELECTION
# ============================================================================

agents = db.get_all_agents()
agent_names = {a["id"]: a["name"] for a in agents}

st.markdown("### Your Agents")

if agents:
    col1, col2, col3, col4 = st.columns([3, 1, 1, 1])

    with col1:
        options = ["+ Create New Agent"] + [f"{a['name']}" for a in agents]
        selected = st.selectbox(
            "Select Agent",
            options,
            key="agent_selector",
            label_visibility="collapsed",
        )

        # Update selected_agent_id based on selection
        if selected == "+ Create New Agent":
            st.session_state.selected_agent_id = None
        else:
            agent = next((a for a in agents if a["name"] == selected), None)
            if agent:
                st.session_state.selected_agent_id = agent["id"]

    with col2:
        if st.session_state.selected_agent_id:
            if st.button("Clone", use_container_width=True):
                agent = db.get_agent(st.session_state.selected_agent_id)
                if agent:
                    new_name = f"{agent['name']} (Copy)"
                    # Handle duplicate names
                    existing = [a["name"] for a in agents]
                    counter = 1
                    while new_name in existing:
                        counter += 1
                        new_name = f"{agent['name']} (Copy {counter})"

                    new_id = db.create_agent(
                        name=new_name,
                        prompt=agent.get("prompt", ""),
                        voice_model=agent.get("voice_model", "en-US-AvaNeural"),
                        speed=agent.get("speed", 1.0),
                        pitch=agent.get("pitch", 1.0),
                        temperature=agent.get("temperature", 0.7),
                        interrupt_sensitivity=agent.get("interrupt_sensitivity", 0.5),
                        vm_message=agent.get("vm_message"),
                        llm_provider=agent.get("llm_provider", "groq"),
                    )
                    if new_id:
                        st.success(f"Cloned: {new_name}")
                        st.rerun()

    with col3:
        if st.session_state.selected_agent_id:
            if st.button("Delete", use_container_width=True, type="secondary"):
                st.session_state.confirm_delete = True

    with col4:
        if st.session_state.selected_agent_id:
            agent = db.get_agent(st.session_state.selected_agent_id)
            if agent:
                st.link_button(
                    "Web Call",
                    f"{API_BASE_URL}/media/voice-call/{agent['id']}",
                    use_container_width=True,
                )

    # Delete confirmation
    if (
        st.session_state.get("confirm_delete")
        and st.session_state.selected_agent_id is not None
    ):
        agent = db.get_agent(int(st.session_state.selected_agent_id))
        if agent:
            st.warning(f"Delete '{agent['name']}'? This cannot be undone.")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Yes, Delete", type="primary", use_container_width=True):
                    db.delete_agent(int(st.session_state.selected_agent_id))
                    st.session_state.selected_agent_id = None
                    st.session_state.confirm_delete = False
                    st.rerun()
            with c2:
                if st.button("Cancel", use_container_width=True):
                    st.session_state.confirm_delete = False
                    st.rerun()

else:
    st.info("No agents yet. Create your first one below.")

st.markdown("---")

# ============================================================================
# UNIFIED CREATE/EDIT FORM
# ============================================================================

# Load existing agent data if editing (only on first load, not after form submit)
agent_data = None
is_editing = st.session_state.selected_agent_id is not None

if is_editing:
    agent_data = db.get_agent(st.session_state.selected_agent_id)

form_title = f"Edit: {agent_data['name']}" if agent_data else "Create New Agent"
st.markdown(f"### {form_title}")

# Voice selection (outside form for test button interactivity)
st.markdown("#### Voice")
voice_col1, voice_col2 = st.columns([4, 1])

with voice_col1:
    # Use ALL_VOICES which includes both Edge and Gemini voices
    voice_options = list(ALL_VOICES.keys())
    voice_labels = list(ALL_VOICES.values())

    current_voice = (
        agent_data.get("voice_model", "en-US-AvaNeural")
        if agent_data
        else "en-US-AvaNeural"
    )
    current_idx = (
        voice_options.index(current_voice) if current_voice in voice_options else 0
    )

    selected_voice_label = st.selectbox(
        "Voice",
        voice_labels,
        index=current_idx,
        key="voice_select",
        label_visibility="collapsed",
    )
    selected_voice = voice_options[voice_labels.index(selected_voice_label)]

with voice_col2:
    if st.button("Test", use_container_width=True, type="primary"):
        with st.spinner("Generating..."):
            audio = generate_test_audio(selected_voice)
            if audio:
                play_audio(audio)
                st.success(f"Playing: {selected_voice_label}")

# Use unique keys for all form fields to ensure proper state management
agent_id_str = str(st.session_state.selected_agent_id) if is_editing else "new"

# Main form
with st.form("agent_form", clear_on_submit=False):
    # Name
    name = st.text_input(
        "Agent Name *",
        value=agent_data.get("name", "") if agent_data else "",
        placeholder="e.g., Sales Agent, Support Bot",
        key=f"name_{agent_id_str}",
    )

    # Prompt
    st.markdown("#### Prompt")
    st.caption("Variables: `{{first_name}}`, `{{business_name}}`, `{{current_time}}`")

    prompt = st.text_area(
        "System Prompt *",
        value=agent_data.get("prompt", "") if agent_data else "",
        height=250,
        placeholder="""You are a friendly sales assistant. Your goal is to...

Guidelines:
- Be professional and helpful
- Keep responses concise
- Listen to customer needs""",
        label_visibility="collapsed",
        key=f"prompt_{agent_id_str}",
    )

    # Voice settings
    st.markdown("#### Voice Settings")

    col1, col2 = st.columns(2)

    with col1:
        speed = st.slider(
            "Speed",
            0.5,
            2.0,
            value=float(agent_data.get("speed", 1.0)) if agent_data else 1.0,
            step=0.1,
            help="1.0 = normal speed",
            key=f"speed_{agent_id_str}",
        )

        pitch = st.slider(
            "Pitch",
            0.8,
            1.2,
            value=float(agent_data.get("pitch", 1.0)) if agent_data else 1.0,
            step=0.01,
            help="1.0 = normal pitch (fine adjustment: 0.01 steps)",
            key=f"pitch_{agent_id_str}",
        )

    with col2:
        temperature = st.slider(
            "Temperature",
            0.0,
            1.0,
            value=float(agent_data.get("temperature", 0.7)) if agent_data else 0.7,
            step=0.05,
            help="Lower = more focused, Higher = more creative",
            key=f"temp_{agent_id_str}",
        )

        # Interrupt sensitivity is now hardcoded - removed slider
        interrupt_sensitivity = 0.5  # Hardcoded default

    # LLM Provider
    st.markdown("#### LLM Provider")
    llm_options = {
        "groq": "Groq (Llama 4) - Fast & Free",
        "gemini": "Google Gemini 2.0 Flash - Smart & Fast",
    }
    current_llm = agent_data.get("llm_provider", "groq") if agent_data else "groq"
    llm_provider = st.selectbox(
        "LLM Provider",
        options=list(llm_options.keys()),
        format_func=lambda x: llm_options[x],
        index=list(llm_options.keys()).index(current_llm)
        if current_llm in llm_options
        else 0,
        key=f"llm_{agent_id_str}",
        help="Choose the AI model that powers conversations",
    )

    # Voicemail
    st.markdown("#### Voicemail Message")
    vm_message = st.text_area(
        "Voicemail",
        value=agent_data.get("vm_message", "") if agent_data else "",
        height=100,
        placeholder="Hi {{first_name}}, this is calling from {{business_name}}...",
        label_visibility="collapsed",
        help="Leave empty to skip voicemail",
        key=f"vm_{agent_id_str}",
    )

    # Submit
    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        submit_label = "Save Changes" if agent_data else "Create Agent"
        submitted = st.form_submit_button(
            submit_label, type="primary", use_container_width=True
        )

    with col2:
        if agent_data:
            cancel = st.form_submit_button("Cancel", use_container_width=True)
            if cancel:
                st.session_state.selected_agent_id = None
                st.rerun()

# Handle form submission (outside form block)
if submitted:
    # Validation
    if not name.strip():
        st.error("Agent name is required")
    elif not prompt.strip():
        st.error("Agent prompt is required")
    else:
        if is_editing and st.session_state.selected_agent_id is not None:
            # Update existing agent
            agent_id = int(st.session_state.selected_agent_id)

            # Debug: show what we're saving
            # st.info(f"Saving prompt ({len(prompt)} chars) to agent {agent_id}")

            success = db.update_agent(
                agent_id,
                name=name.strip(),
                prompt=prompt.strip(),
                voice_model=selected_voice,
                speed=speed,
                pitch=pitch,
                temperature=temperature,
                interrupt_sensitivity=interrupt_sensitivity,
                vm_message=vm_message.strip() if vm_message else None,
                llm_provider=llm_provider,
            )
            if success:
                st.session_state.save_success_msg = f"✓ Saved: {name}"
                # Force clear the cache to reload fresh data
                st.cache_data.clear()
                st.rerun()
            else:
                st.session_state.save_error_msg = (
                    "Failed to save. Name might already exist."
                )
                st.rerun()
        else:
            # Create new agent
            agent_id = db.create_agent(
                name=name.strip(),
                prompt=prompt.strip(),
                voice_model=selected_voice,
                speed=speed,
                pitch=pitch,
                temperature=temperature,
                interrupt_sensitivity=interrupt_sensitivity,
                vm_message=vm_message.strip() if vm_message else None,
                llm_provider=llm_provider,
            )
            if agent_id:
                st.session_state.save_success_msg = f"✓ Created: {name}"
                st.session_state.selected_agent_id = agent_id
                st.rerun()
            else:
                st.session_state.save_error_msg = (
                    "Failed to create. Name might already exist."
                )
                st.rerun()

# ============================================================================
# TEST CALL SECTION
# ============================================================================

if st.session_state.selected_agent_id:
    st.markdown("---")
    st.markdown("### Test This Agent")

    agent = db.get_agent(st.session_state.selected_agent_id)
    if agent:
        col1, col2, col3 = st.columns([2, 1, 1])

        with col1:
            test_phone = st.text_input(
                "Phone Number",
                placeholder="e.g., 3057768712",
                label_visibility="collapsed",
            )

        with col2:
            test_first_name = st.text_input(
                "First Name",
                placeholder="e.g., John",
                label_visibility="collapsed",
            )

        with col3:
            if st.button("Call", type="primary", use_container_width=True):
                if (
                    not test_phone
                    or len(test_phone.replace("-", "").replace(" ", "")) < 10
                ):
                    st.warning("Enter a valid phone number")
                else:
                    try:
                        from core.signalwire_manager import get_signalwire_manager

                        # Format phone
                        formatted = (
                            test_phone.replace("-", "")
                            .replace(" ", "")
                            .replace("(", "")
                            .replace(")", "")
                        )
                        if not formatted.startswith("+"):
                            formatted = (
                                "+1" + formatted
                                if not formatted.startswith("1")
                                else "+" + formatted
                            )

                        # Use first name if provided, otherwise "there"
                        lead_name = (
                            test_first_name.strip() if test_first_name else "there"
                        )

                        sw = get_signalwire_manager()
                        result = asyncio.get_event_loop().run_until_complete(
                            sw.originate(
                                endpoint=formatted,
                                variables={
                                    "agent_id": str(agent["id"]),
                                    "agent_name": agent["name"],
                                    "lead_name": lead_name,
                                    "test_call": "true",
                                },
                            )
                        )
                        st.success(f"Calling {formatted}...")
                    except Exception as e:
                        st.error(f"Call failed: {e}")

# Footer
st.markdown("---")
st.caption("Sonus AI - Agent Management")
