"""
AI Agents Management - Sonus AI
Create, edit, and test AI voice agents with customizable prompts and voice settings.
"""

# Load environment variables first
from dotenv import load_dotenv

load_dotenv()

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import base64
import asyncio
import nest_asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Dict

# Allow nested event loops (Streamlit compatibility)
nest_asyncio.apply()

import os
from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar
from utils.prompts import get_variable_buttons, AVAILABLE_VARIABLES
from utils.config import get_config

# API URL - use environment variable or default
API_BASE_URL = os.getenv("API_BASE_URL", "https://dialer.ringai.us")


# Test voice phrase - Jordan Belfort style pitch
TEST_VOICE_PHRASE = (
    "Hi Steven… it's Jordan Belfort over at Stratton Oakmont in New York. "
    "Listen — I know you're not looking to move on anything right now… "
    "but I'm sitting on a major situation here with a company called Aerotyne International. "
    "It is a cutting-edge… high-tech firm… out of the Midwest… "
    "awaiting imminent patent approval on the next generation of radar detectors… "
    "that have both the Air Force… and Boeing… just drooling. "
    "Right now… the stock trades over-the-counter at a dollar fifty a share… "
    "and by the way Steven — our analysts indicate it could go a hell of a lot higher than that."
)

# Edge TTS US English voices - High quality neural voices
# These are the voices available in the openai-edge-tts container
EDGE_VOICES = {
    # === TOP RECOMMENDED (Best for Sales Calls) ===
    "en-US-AvaNeural": "Ava (Female) - BEST for Sales",
    "en-US-AndrewNeural": "Andrew (Male) - BEST for Sales",
    "en-US-EmmaNeural": "Emma (Female) - Warm & Friendly",
    "en-US-BrianNeural": "Brian (Male) - Professional",
    "en-US-JennyNeural": "Jenny (Female) - Clear & Natural",
    "en-US-GuyNeural": "Guy (Male) - Confident",
    # === STANDARD NEURAL ===
    "en-US-AriaNeural": "Aria (Female)",
    "en-US-AnaNeural": "Ana (Female) - Young",
    "en-US-ChristopherNeural": "Christopher (Male)",
    "en-US-EricNeural": "Eric (Male) - Deep",
    "en-US-MichelleNeural": "Michelle (Female)",
    "en-US-RogerNeural": "Roger (Male) - Warm",
    "en-US-SteffanNeural": "Steffan (Male) - Young",
    # === MULTILINGUAL (Accent-flexible) ===
    "en-US-AvaMultilingualNeural": "Ava Multilingual (Female)",
    "en-US-AndrewMultilingualNeural": "Andrew Multilingual (Male)",
    "en-US-EmmaMultilingualNeural": "Emma Multilingual (Female)",
    "en-US-BrianMultilingualNeural": "Brian Multilingual (Male)",
}

# Keep PIPER_VOICES as alias for backward compatibility
PIPER_VOICES = EDGE_VOICES

# Optimal Piper settings for natural-sounding outbound calls
PIPER_OPTIMAL_SETTINGS = {
    "speed": 1.05,  # Slightly faster than default (1.0 too robotic)
    "noise_scale": 0.33,  # Reduced from 0.66 for cleaner phone audio
    "length_scale": 1.0,  # Keep default
    "sentence_silence": 0.18,  # Natural pause between sentences
}


def is_edge_voice(voice_name: str) -> bool:
    """Check if the voice is an Edge TTS voice (vs Piper)."""
    return voice_name.startswith("en-US-") or voice_name.startswith("en-GB-")


def generate_test_audio(
    voice_model: str,
    text: str = TEST_VOICE_PHRASE,
    speed: float = None,
    pitch: float = None,
) -> bytes:
    """
    Generate test audio using OpenAI-compatible Edge TTS API.
    Returns audio bytes in MP3 format.
    """
    # Use local OpenAI Edge TTS API
    if is_edge_voice(voice_model):
        try:
            import httpx

            # Use localhost TTS if available, otherwise use external URL
            tts_url = "http://localhost:5050/v1/audio/speech"
            try:
                local_check = httpx.get("http://localhost:5050/v1/models", timeout=2.0)
                if local_check.status_code != 200:
                    tts_url = f"{API_BASE_URL}/tts/v1/audio/speech"
            except:
                tts_url = f"{API_BASE_URL}/tts/v1/audio/speech"

            # Use SSML for pitch control if pitch != 1.0
            input_text = text
            if pitch and pitch != 1.0:
                pitch_percent = int((pitch - 1.0) * 100)
                pitch_str = f"+{pitch_percent}%" if pitch_percent >= 0 else f"{pitch_percent}%"
                input_text = f"<speak><prosody pitch='{pitch_str}'>{text}</prosody></speak>"
            
            response = httpx.post(
                tts_url,
                json={
                    "model": "tts-1",
                    "input": input_text,
                    "voice": voice_model,
                    "response_format": "mp3",
                    "speed": speed or 1.0,
                },
                timeout=30.0,
            )

            if response.status_code == 200:
                return response.content
            else:
                st.error(f"TTS API error: {response.status_code}")
                return None
        except Exception as e:
            st.error(f"Edge TTS error: {e}")
            return None

    # Fallback to Piper TTS for legacy Piper voices (en_US-* format)
    try:
        import wave
        import io
        from piper import PiperVoice
        from piper.config import SynthesisConfig

        # Check local models directory first
        models_dir = Path(__file__).parent.parent / "models"
        model_path = models_dir / f"{voice_model}.onnx"

        if not model_path.exists():
            # Try home directory
            voice_dir = Path.home() / ".local/share/piper/voices"
            model_path = voice_dir / f"{voice_model}.onnx"

        if not model_path.exists():
            st.error(f"Piper voice model not found: {voice_model}")
            return None

        # Load voice
        voice = PiperVoice.load(str(model_path))

        # Use optimal settings for natural outbound call audio
        syn_config = SynthesisConfig(
            noise_scale=PIPER_OPTIMAL_SETTINGS["noise_scale"],
            length_scale=1.0
            / (speed or PIPER_OPTIMAL_SETTINGS["speed"]),  # Inverse for length
            noise_w_scale=0.8,
        )

        # Create WAV in memory
        audio_buffer = io.BytesIO()
        with wave.open(audio_buffer, "wb") as wav_file:
            voice.synthesize_wav(text, wav_file, syn_config=syn_config)

        audio_buffer.seek(0)
        return audio_buffer.read()

    except Exception as e:
        st.warning(f"Piper TTS error: {e}")
        return None


def get_audio_html(audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
    """Generate HTML audio player from bytes."""
    b64_audio = base64.b64encode(audio_bytes).decode()
    return f'''
    <audio controls style="width: 100%; height: 40px;">
        <source src="data:{mime_type};base64,{b64_audio}" type="{mime_type}">
        Your browser does not support the audio element.
    </audio>
    '''


# Apply iOS 18.2 dark mode styling
apply_ios_styling()
render_sidebar("Agents")

# Page configuration
st.markdown('<h1 style="color: #007AFF;">AI Agents</h1>', unsafe_allow_html=True)

# Initialize database
db = get_db()

# Track if Edit button was just clicked (to allow the rerun to show the dialog)
if "edit_button_clicked" not in st.session_state:
    st.session_state.edit_button_clicked = False

# Reset editing_agent_id on page load UNLESS Edit button was just clicked
if not st.session_state.edit_button_clicked:
    st.session_state.editing_agent_id = None
else:
    # Reset the flag after allowing the dialog to show
    st.session_state.edit_button_clicked = False

if "show_create_form" not in st.session_state:
    st.session_state.show_create_form = False
if "agent_prompt_draft" not in st.session_state:
    st.session_state.agent_prompt_draft = ""
if "agent_vm_draft" not in st.session_state:
    st.session_state.agent_vm_draft = ""


# ==================== EDIT AGENT DIALOG ====================
def render_edit_agent_tab(agent_id):
    """Render the edit agent tab content."""
    agent = db.get_agent(agent_id)
    if not agent:
        st.error("Agent not found")
        return

    st.markdown(f"**Editing: {agent['name']}**")

    col1, col2 = st.columns(2)

    with col1:
        edit_name = st.text_input("Agent Name *", value=agent["name"] or "")

        # Voice selection with test button
        voice_col1, voice_col2 = st.columns([3, 1])
        with voice_col1:
            edit_voice = st.selectbox(
                "Voice Model",
                options=list(PIPER_VOICES.keys()),
                format_func=lambda x: PIPER_VOICES.get(x, x),
                index=list(PIPER_VOICES.keys()).index(agent["voice_model"])
                if agent.get("voice_model") in PIPER_VOICES
                else 0,
                key="edit_voice_select",
            )
        with voice_col2:
            st.write("")  # Spacer

        edit_speed = st.slider(
            "Speed",
            0.5,
            2.0,
            float(agent.get("speed", 1.0)),
            0.1,
            key="edit_speed_slider",
        )
        edit_temp = st.slider(
            "Temperature", 0.0, 1.0, float(agent.get("temperature", 0.7)), 0.05
        )

    with col2:
        edit_pitch = st.slider(
            "Pitch",
            0.5,
            2.0,
            float(agent.get("pitch", 1.0)),
            0.1,
            key="edit_pitch_slider",
        )
        edit_interrupt = st.slider(
            "Interrupt Sensitivity",
            0.0,
            1.0,
            float(agent.get("interrupt_sensitivity", 0.5)),
            0.05,
        )

    # Test Voice button
    test_col1, test_col2, test_col3 = st.columns([1, 2, 1])
    with test_col2:
        if st.button(
            "Test Voice",
            key="test_edit_voice",
            use_container_width=True,
            type="primary",
        ):
            with st.spinner(f"Generating (Speed: {edit_speed}x, Pitch: {edit_pitch})..."):
                audio_data = generate_test_audio(
                    edit_voice, TEST_VOICE_PHRASE, edit_speed, edit_pitch
                )
                if audio_data:
                    st.session_state.edit_dialog_audio = audio_data
                    st.session_state.edit_dialog_voice = edit_voice
                    
        # Show audio player if we have audio
        if st.session_state.get("edit_dialog_audio"):
            import base64
            b64_audio = base64.b64encode(st.session_state.edit_dialog_audio).decode()
            st.markdown(
                f"""<audio autoplay>
                    <source src="data:audio/mp3;base64,{b64_audio}" type="audio/mp3">
                </audio>""",
                unsafe_allow_html=True,
            )
            st.success(f"Playing: {st.session_state.get('edit_dialog_voice', edit_voice)}")

    edit_prompt = st.text_area(
        "Agent Prompt *", value=agent.get("prompt", ""), height=200, key="dialog_prompt"
    )
    edit_vm = st.text_area(
        "Voicemail Message",
        value=agent.get("vm_message", "") or "",
        height=100,
        key="dialog_vm",
    )

    btn_col1, btn_col2 = st.columns(2)

    with btn_col1:
        if st.button("Save Changes", type="primary", use_container_width=True):
            if edit_name and edit_prompt:
                db.update_agent(
                    agent_id,
                    name=edit_name,
                    prompt=edit_prompt,
                    voice_model=edit_voice,
                    speed=edit_speed,
                    pitch=edit_pitch,
                    temperature=edit_temp,
                    interrupt_sensitivity=edit_interrupt,
                    vm_message=edit_vm if edit_vm else None,
                )
                st.session_state.editing_agent_id = None
                # Clear test audio
                if "edit_dialog_audio" in st.session_state:
                    del st.session_state.edit_dialog_audio
                st.rerun()
            else:
                st.error("Name and Prompt are required")

    with btn_col2:
        if st.button("Cancel", use_container_width=True):
            st.session_state.editing_agent_id = None
            # Clear test audio
            if "edit_dialog_audio" in st.session_state:
                del st.session_state.edit_dialog_audio
            st.rerun()


# Tabs - Edit tab only shows when an agent is selected for editing
if st.session_state.get("editing_agent_id"):
    tab1, tab2, tab3, tab4 = st.tabs(["Agents", "Edit Agent", "Create", "Training"])
else:
    tab1, tab3, tab4 = st.tabs(["Agents", "Create", "Training"])
    tab2 = None

# ==================== TAB 1: AGENTS LIST ====================
with tab1:
    st.markdown("### Configured AI Agents")

    # Get all agents
    agents = db.get_all_agents()

    if agents:
        # Display statistics
        st.metric("Total Agents", len(agents))

        # Agent actions
        st.markdown("### Agent Actions")

        col1, col2, col3, col4 = st.columns([2, 1, 1, 1])

        with col1:
            # Select agent dropdown
            agent_names = [a["name"] for a in agents]
            selected_agent_name = st.selectbox(
                "Select Agent", ["-- Select --"] + agent_names, key="select_agent"
            )

        with col2:
            st.write("")  # Spacer
            st.write("")  # Spacer
            # Check if we're in rename mode
            if st.session_state.get("rename_agent_mode"):
                new_name = st.text_input("New name:", key="rename_input", label_visibility="collapsed")
                rename_col1, rename_col2 = st.columns(2)
                with rename_col1:
                    if st.button("✓", key="rename_save", type="primary", use_container_width=True):
                        if new_name and new_name.strip():
                            agent_id = st.session_state.get("rename_agent_id")
                            if agent_id and db.update_agent(agent_id, name=new_name.strip()):
                                st.success(f"Renamed to: {new_name}")
                                st.session_state["rename_agent_mode"] = False
                                st.session_state["rename_agent_id"] = None
                                st.rerun()
                            else:
                                st.error("Failed to rename")
                        else:
                            st.error("Enter a name")
                with rename_col2:
                    if st.button("✕", key="rename_cancel", use_container_width=True):
                        st.session_state["rename_agent_mode"] = False
                        st.session_state["rename_agent_id"] = None
                        st.rerun()
            else:
                if st.button("Rename", use_container_width=True, key="rename_agent_btn"):
                    if selected_agent_name != "-- Select --":
                        selected_agent = next(
                            (a for a in agents if a["name"] == selected_agent_name), None
                        )
                        if selected_agent:
                            st.session_state["rename_agent_mode"] = True
                            st.session_state["rename_agent_id"] = selected_agent["id"]
                            st.rerun()
                    else:
                        st.warning("Please select an agent to rename")

        with col4:
            st.write("")  # Spacer
            st.write("")  # Spacer
            # Check if we're in delete confirmation mode
            if st.session_state.get("confirm_delete_agent"):
                agent_to_delete = st.session_state.get("agent_to_delete_name", "")
                st.markdown(f"**Delete '{agent_to_delete}'?**")
                confirm_col1, confirm_col2 = st.columns(2)
                with confirm_col1:
                    if st.button(
                        "Yes",
                        key="confirm_delete_yes",
                        type="primary",
                        use_container_width=True,
                    ):
                        agent_id = st.session_state.get("agent_to_delete_id")
                        if agent_id and db.delete_agent(agent_id):
                            st.success(f"Deleted agent: {agent_to_delete}")
                            st.session_state["confirm_delete_agent"] = False
                            st.session_state["agent_to_delete_id"] = None
                            st.session_state["agent_to_delete_name"] = None
                            st.rerun()
                        else:
                            st.error("Failed to delete agent")
                with confirm_col2:
                    if st.button(
                        "Cancel", key="confirm_delete_cancel", use_container_width=True
                    ):
                        st.session_state["confirm_delete_agent"] = False
                        st.session_state["agent_to_delete_id"] = None
                        st.session_state["agent_to_delete_name"] = None
                        st.rerun()
            else:
                if st.button(
                    "Delete", use_container_width=True, key="delete_agent_btn"
                ):
                    if selected_agent_name != "-- Select --":
                        selected_agent = next(
                            (a for a in agents if a["name"] == selected_agent_name),
                            None,
                        )
                        if selected_agent:
                            st.session_state["confirm_delete_agent"] = True
                            st.session_state["agent_to_delete_id"] = selected_agent[
                                "id"
                            ]
                            st.session_state["agent_to_delete_name"] = (
                                selected_agent_name
                            )
                            st.rerun()
                    else:
                        st.warning("Please select an agent to delete")

        with col3:
            st.write("")  # Spacer
            st.write("")  # Spacer
            if st.button("Clone", use_container_width=True, key="clone_agent_btn"):
                if selected_agent_name != "-- Select --":
                    selected_agent = next(
                        (a for a in agents if a["name"] == selected_agent_name), None
                    )
                    if selected_agent:
                        # Create a copy with "(Copy)" suffix
                        new_name = f"{selected_agent['name']} (Copy)"
                        # Check if name already exists and add number if needed
                        existing_names = [a["name"] for a in agents]
                        counter = 1
                        while new_name in existing_names:
                            counter += 1
                            new_name = f"{selected_agent['name']} (Copy {counter})"

                        # Clone the agent with all settings
                        cloned_id = db.create_agent(
                            name=new_name,
                            prompt=selected_agent.get("prompt", ""),
                            voice_model=selected_agent.get(
                                "voice_model", "en-US-AvaNeural"
                            ),
                            speed=selected_agent.get("speed", 1.0),
                            pitch=selected_agent.get("pitch", 1.0),
                            temperature=selected_agent.get("temperature", 0.7),
                            interrupt_sensitivity=selected_agent.get(
                                "interrupt_sensitivity", 0.5
                            ),
                            vm_message=selected_agent.get("vm_message"),
                        )
                        if cloned_id:
                            st.success(f"Cloned agent: {new_name}")
                            st.rerun()
                        else:
                            st.error("Failed to clone agent")
                else:
                    st.warning("Please select an agent to clone")

        # Test agent
        st.markdown("### Test Agent")

        test_col1, test_col2, test_col3, test_col4 = st.columns([2, 2, 1, 1])

        with test_col1:
            test_agent_name = st.selectbox(
                "Select Agent to Test", ["-- Select --"] + agent_names, key="test_agent"
            )

        with test_col2:
            test_phone = st.text_input(
                "Destination Phone Number",
                value=st.session_state.get("test_phone_number", ""),
                placeholder="e.g., 3057768712",
                key="test_phone_input",
            )
            # Save to session state
            st.session_state.test_phone_number = test_phone

        with test_col3:
            st.write("")  # Spacer
            st.write("")  # Spacer
            if st.button("Test Call", type="primary", use_container_width=True):
                if test_agent_name == "-- Select --":
                    st.warning("Please select an agent to test")
                elif not test_phone or len(test_phone) < 10:
                    st.warning("Please enter a valid phone number")
                else:
                    # Get the selected agent
                    selected_agent = next(
                        (a for a in agents if a["name"] == test_agent_name), None
                    )
                    if selected_agent:
                        try:
                            # Import SignalWire manager
                            from core.signalwire_manager import get_signalwire_manager

                            # Format phone number to E.164
                            formatted_phone = test_phone.strip()
                            formatted_phone = (
                                formatted_phone.replace("-", "")
                                .replace(" ", "")
                                .replace("(", "")
                                .replace(")", "")
                                .replace(".", "")
                            )
                            if not formatted_phone.startswith("+"):
                                if (
                                    formatted_phone.startswith("1")
                                    and len(formatted_phone) == 11
                                ):
                                    formatted_phone = (
                                        "+" + formatted_phone
                                    )  # Already has country code
                                else:
                                    formatted_phone = (
                                        "+1" + formatted_phone
                                    )  # Add country code

                            # Get SignalWire manager and originate call
                            sw_manager = get_signalwire_manager()

                            # Run async call with nest_asyncio (already applied at module level)
                            result = asyncio.get_event_loop().run_until_complete(
                                sw_manager.originate(
                                    endpoint=formatted_phone,
                                    variables={
                                        "agent_id": str(selected_agent["id"]),
                                        "agent_name": selected_agent["name"],
                                        "test_call": "true",
                                    },
                                )
                            )

                            st.success(f"""
                            **Test Call Initiated!**

                            - Agent: {test_agent_name}
                            - Calling: {formatted_phone}
                            - Call SID: {result.get("call_sid", "N/A")}

                            Answer your phone to test the agent.
                            """)
                        except Exception as e:
                            st.error(f"Failed to initiate call: {str(e)}")
                    else:
                        st.error("Agent not found")

        with test_col4:
            st.write("")  # Spacer
            st.write("")  # Spacer
            selected_agent_for_browser = (
                next((a for a in agents if a["name"] == test_agent_name), None)
                if test_agent_name != "-- Select --"
                else None
            )

            if selected_agent_for_browser:
                voice_url = f"{API_BASE_URL}/media/voice-call/{selected_agent_for_browser['id']}"
                st.link_button(
                    "Talk in Browser",
                    voice_url,
                    use_container_width=True,
                    help="Test agent with voice call in browser",
                )
            else:
                st.button(
                    "Talk in Browser",
                    use_container_width=True,
                    disabled=True,
                    help="Select an agent first",
                )

    else:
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
                <div style="font-size: 2.5rem; margin-bottom: 1rem;">🤖</div>
                <div style="font-size: 1.25rem; margin-bottom: 0.5rem; color: #007AFF;">No Agents Yet</div>
                <div style="font-size: 0.9rem;">Create your first AI agent to start making calls</div>
            </div>
        """,
            unsafe_allow_html=True,
        )
        st.markdown("")
        if st.button("➕ Create Agent", key="empty_state_create_agent", type="primary"):
            # Switch to Create tab (tab index 1)
            st.info("Switch to the 'Create' tab above to create your first agent.")

# ==================== TAB 2: EDIT AGENT ====================
if tab2 is not None:
    with tab2:
        if st.session_state.get("editing_agent_id"):
            render_edit_agent_tab(st.session_state.editing_agent_id)
        else:
            st.info("Select an agent from the Agents tab and click Edit to modify it here.")

# ==================== TAB 3: CREATE AGENT ====================
with tab3:
    st.markdown("### Create New Agent")
    
    # Initialize session state for form
    if "agent_prompt_draft" not in st.session_state:
        st.session_state.agent_prompt_draft = ""
    if "agent_vm_draft" not in st.session_state:
        st.session_state.agent_vm_draft = ""
    
    agent_data = None  # Always None for create tab

    # ========== VOICE SELECTION (Outside Form) ==========
    st.markdown(
        '<h4 style="color: #007AFF;">Voice Selection</h4>', unsafe_allow_html=True
    )

    # Voice model selection (Piper US voices)
    voice_options = list(PIPER_VOICES.keys())
    voice_labels = list(PIPER_VOICES.values())

    voice_col1, voice_col2 = st.columns([3, 1])

    with voice_col1:
        # Store voice selection in session state so it persists
        if "selected_voice" not in st.session_state:
            st.session_state.selected_voice = (
                agent_data["voice_model"]
                if agent_data and agent_data.get("voice_model") in voice_options
                else voice_options[0]
            )

        # Create display format with labels
        voice_display = {PIPER_VOICES[k]: k for k in voice_options}
        selected_label = st.selectbox(
            "Voice *",
            voice_labels,
            index=voice_options.index(st.session_state.selected_voice)
            if st.session_state.selected_voice in voice_options
            else 0,
            key="voice_model_select",
            help="Select the voice for text-to-speech. Models are downloaded on first use.",
        )
        voice_model = voice_display[selected_label]
        st.session_state.selected_voice = voice_model

    with voice_col2:
        st.write("")  # Spacer for alignment
        # Test voice - auto-play when clicked
        if st.button(
            "Test Voice", use_container_width=True, type="primary", key="test_voice_btn"
        ):
            with st.spinner("Generating..."):
                audio_data = generate_test_audio(
                    voice_model, TEST_VOICE_PHRASE, 1.0, 1.0
                )
                if audio_data:
                    # Auto-play using HTML audio with autoplay
                    import base64

                    b64_audio = base64.b64encode(audio_data).decode()
                    st.markdown(
                        f"""<audio autoplay>
                            <source src="data:audio/mp3;base64,{b64_audio}" type="audio/mp3">
                        </audio>""",
                        unsafe_allow_html=True,
                    )
                    st.success(f"Playing: {voice_model}")
                else:
                    st.error("Failed to generate audio")

    st.markdown("---")

    # ========== AGENT FORM ==========
    with st.form("agent_form", clear_on_submit=False):
        st.markdown("#### Basic Information")

        agent_name = st.text_input(
            "Agent Name *",
            value=agent_data["name"] if agent_data else "",
            placeholder="e.g., Sales Bot, Support Agent",
            help="Unique name for this agent",
        )

        st.markdown("#### Agent Prompt")

        # Variable helper - show as info text instead of buttons (buttons can't be in forms)
        st.info("""
        **Available Variables** (copy and paste into your prompt):
        `{{first_name}}` - Lead's first name | `{{business_name}}` - Business name | `{{current_time}}` - Current time
        """)

        # Prompt text area - use session state for persistence
        prompt_text = st.text_area(
            "Full Agent Prompt *",
            value=st.session_state.agent_prompt_draft,
            placeholder="""You are a friendly sales assistant calling on behalf of {{business_name}}.

Your goal is to engage {{first_name}} and schedule a follow-up appointment.

Guidelines:
- Be friendly and professional
- Listen carefully to customer responses
- Handle objections gracefully
- Keep the call under 3 minutes

Remember: You're calling {{first_name}} from {{business_name}}.
The current time is {{current_time}}.""",
            height=300,
            help="Write the full system prompt for this agent. Use {{variables}} for dynamic content.",
            key="prompt_textarea",
        )
        # Update session state with current value
        st.session_state.agent_prompt_draft = prompt_text

        st.markdown("#### Voice Settings")

        settings_col1, settings_col2 = st.columns(2)

        with settings_col1:
            speed = st.slider(
                "Speech Speed",
                min_value=0.5,
                max_value=2.0,
                value=float(agent_data["speed"]) if agent_data else 1.0,
                step=0.1,
                help="Control how fast the agent speaks (1.0 = normal)",
            )

            pitch = st.slider(
                "Voice Pitch",
                min_value=0.5,
                max_value=2.0,
                value=float(agent_data["pitch"]) if agent_data else 1.0,
                step=0.1,
                help="Control the voice pitch (1.0 = normal)",
            )

        with settings_col2:
            temperature = st.slider(
                "LLM Temperature",
                min_value=0.0,
                max_value=1.0,
                value=float(agent_data["temperature"]) if agent_data else 0.7,
                step=0.05,
                help="Control response creativity (lower = more focused, higher = more creative)",
            )

            interrupt_sensitivity = st.slider(
                "Interrupt Sensitivity",
                min_value=0.0,
                max_value=1.0,
                value=float(agent_data["interrupt_sensitivity"]) if agent_data else 0.5,
                step=0.05,
                help="How easily the agent can be interrupted (lower = harder to interrupt)",
            )

        # Talk to Agent button (inside form) - only show when editing existing agent
        play_col1, play_col2, play_col3 = st.columns([1, 2, 1])
        with play_col2:
            if st.session_state.editing_agent_id:
                voice_call_url = f"{API_BASE_URL}/media/voice-call/{st.session_state.editing_agent_id}"
                st.link_button(
                    "Talk to Agent",
                    voice_call_url,
                    use_container_width=True,
                    help="Have a voice conversation with this agent in your browser",
                )
            else:
                st.form_submit_button(
                    "Talk to Agent",
                    use_container_width=True,
                    disabled=True,
                    help="Save the agent first to talk to them",
                )

        st.markdown("#### Voicemail Message")

        # Voicemail text area - use session state for persistence
        vm_message = st.text_area(
            "Custom Voicemail Message",
            value=st.session_state.agent_vm_draft,
            placeholder="""Hi {{lead_name}}, this is calling from {{campaign_name}}.

I wanted to reach out about an important opportunity. Please give us a call back at your earliest convenience.

Thank you!""",
            height=150,
            help="Message to leave if the call goes to voicemail. Leave empty to skip voicemail.",
            key="vm_textarea",
        )
        # Update session state with current value
        st.session_state.agent_vm_draft = vm_message

        # Submit buttons
        st.markdown("---")

        submit_col1, submit_col2 = st.columns(2)

        with submit_col1:
            submitted = st.form_submit_button(
                "Save Agent" if agent_data else "Create Agent",
                type="primary",
                use_container_width=True,
            )

        with submit_col2:
            if agent_data:
                cancel = st.form_submit_button("Cancel", use_container_width=True)
                if cancel:
                    st.session_state.editing_agent_id = None
                    st.session_state.agent_prompt_draft = ""
                    st.session_state.agent_vm_draft = ""
                    # Clear loaded flags
                    for key in list(st.session_state.keys()):
                        if key.startswith("loaded_agent_"):
                            del st.session_state[key]
                    st.rerun()

        if submitted:
            # Validate inputs
            if not agent_name:
                st.error("Agent name is required")
            elif not prompt_text:
                st.error("Agent prompt is required")
            else:
                # Save agent
                if agent_data:
                    # Update existing agent
                    success = db.update_agent(
                        st.session_state.editing_agent_id,
                        name=agent_name,
                        prompt=prompt_text,
                        voice_model=voice_model,
                        speed=speed,
                        pitch=pitch,
                        temperature=temperature,
                        interrupt_sensitivity=interrupt_sensitivity,
                        vm_message=vm_message if vm_message else None,
                    )
                    if success:
                        st.success(f"Updated agent: {agent_name}")
                        st.session_state.editing_agent_id = None
                        st.session_state.agent_prompt_draft = ""
                        st.session_state.agent_vm_draft = ""
                        # Clear loaded flags
                        for key in list(st.session_state.keys()):
                            if key.startswith("loaded_agent_"):
                                del st.session_state[key]
                        st.rerun()
                    else:
                        st.error("Failed to update agent")
                else:
                    # Create new agent
                    agent_id = db.create_agent(
                        name=agent_name,
                        prompt=prompt_text,
                        voice_model=voice_model,
                        speed=speed,
                        pitch=pitch,
                        temperature=temperature,
                        interrupt_sensitivity=interrupt_sensitivity,
                        vm_message=vm_message if vm_message else None,
                    )
                    if agent_id:
                        st.success(f"Created agent: {agent_name}")
                        st.session_state.agent_prompt_draft = ""
                        st.session_state.agent_vm_draft = ""
                        st.rerun()
                    else:
                        st.error("Failed to create agent. Name might already exist.")

    # Handle voice preview playback (after form submission)
    if st.session_state.get("play_voice_preview"):
        st.session_state.play_voice_preview = False
        preview_voice = st.session_state.get("preview_voice", "en-US-AvaNeural")
        preview_speed = st.session_state.get("preview_speed", 1.0)
        preview_pitch = st.session_state.get("preview_pitch", 1.0)

        with st.spinner(
            f"Generating preview (Speed: {preview_speed}x, Pitch: {preview_pitch})..."
        ):
            audio_data = generate_test_audio(
                preview_voice, TEST_VOICE_PHRASE, preview_speed, preview_pitch
            )
            if audio_data:
                st.session_state.test_audio = audio_data
                st.session_state.test_audio_voice = preview_voice
                st.session_state.test_audio_speed = preview_speed
                st.session_state.test_audio_pitch = preview_pitch
                st.rerun()
            else:
                st.error("Failed to generate audio preview")

# ==================== TAB 4: TRAINING ====================
with tab4:
    st.markdown("### Agent Training")
    st.caption(
        "Test your agents with an interactive chat interface. Edit the prompt in real-time and test changes."
    )

    # Get all agents
    agents = db.get_all_agents()

    if agents:
        # Agent selection row
        train_col1, train_col2, train_col3 = st.columns([2, 1, 1])

        with train_col1:
            agent_names = [a["name"] for a in agents]
            selected_train_agent = st.selectbox(
                "Select Agent to Train",
                ["-- Select --"] + agent_names,
                key="train_agent_select",
            )

        # Initialize training prompt in session state
        if "training_prompt_text" not in st.session_state:
            st.session_state.training_prompt_text = ""
        if "training_agent_loaded" not in st.session_state:
            st.session_state.training_agent_loaded = None

        # Main training interface when agent selected
        if selected_train_agent != "-- Select --":
            selected_agent = next(
                (a for a in agents if a["name"] == selected_train_agent), None
            )
            if selected_agent:
                # Load prompt into session state when agent changes
                if st.session_state.training_agent_loaded != selected_agent["id"]:
                    st.session_state.training_prompt_text = selected_agent.get(
                        "prompt", ""
                    )
                    st.session_state.training_agent_loaded = selected_agent["id"]
                    # Also load voice settings
                    st.session_state.training_voice = selected_agent.get("voice_model", "en-US-AvaNeural")
                    st.session_state.training_speed = selected_agent.get("speed", 1.0)
                    st.session_state.training_pitch = selected_agent.get("pitch", 1.0)

                st.markdown("---")
                
                # Voice Settings Section
                st.markdown("#### Voice Settings")
                
                voice_col1, voice_col2, voice_col3, voice_col4 = st.columns([2, 1, 1, 1])
                
                with voice_col1:
                    # Voice selection dropdown
                    voice_options = list(PIPER_VOICES.keys())
                    current_voice = st.session_state.get("training_voice", selected_agent.get("voice_model", "en-US-AvaNeural"))
                    current_index = voice_options.index(current_voice) if current_voice in voice_options else 0
                    
                    training_voice = st.selectbox(
                        "Voice",
                        options=voice_options,
                        format_func=lambda x: PIPER_VOICES.get(x, x),
                        index=current_index,
                        key="training_voice_select",
                    )
                    st.session_state.training_voice = training_voice
                
                with voice_col2:
                    training_speed = st.slider(
                        "Speed",
                        0.5, 2.0,
                        float(st.session_state.get("training_speed", selected_agent.get("speed", 1.0))),
                        0.1,
                        key="training_speed_slider",
                    )
                    st.session_state.training_speed = training_speed
                
                with voice_col3:
                    training_pitch = st.slider(
                        "Pitch",
                        0.5, 2.0,
                        float(st.session_state.get("training_pitch", selected_agent.get("pitch", 1.0))),
                        0.1,
                        key="training_pitch_slider",
                    )
                    st.session_state.training_pitch = training_pitch
                
                with voice_col4:
                    st.write("")  # Spacer
                    if st.button("Test Voice", key="training_test_voice", use_container_width=True, type="primary"):
                        with st.spinner("Generating..."):
                            audio_data = generate_test_audio(
                                training_voice, TEST_VOICE_PHRASE, training_speed, training_pitch
                            )
                            if audio_data:
                                st.session_state.training_audio = audio_data
                
                # Play audio if available
                if st.session_state.get("training_audio"):
                    import base64
                    b64_audio = base64.b64encode(st.session_state.training_audio).decode()
                    st.markdown(
                        f"""<audio autoplay>
                            <source src="data:audio/mp3;base64,{b64_audio}" type="audio/mp3">
                        </audio>""",
                        unsafe_allow_html=True,
                    )
                
                # Save voice settings button
                if st.button("Save Voice Settings", key="save_training_voice"):
                    db.update_agent(
                        selected_agent["id"],
                        voice_model=training_voice,
                        speed=training_speed,
                        pitch=training_pitch,
                    )
                    st.success("Voice settings saved!")

                st.markdown("---")

                # Two columns: Script Editor and Chat
                editor_col, chat_col = st.columns([1, 1])

                with editor_col:
                    st.markdown("#### Script Editor")

                    # Editable prompt
                    edited_prompt = st.text_area(
                        "Agent Prompt",
                        value=st.session_state.training_prompt_text,
                        height=450,
                        key="training_prompt_editor",
                        label_visibility="collapsed",
                    )
                    st.session_state.training_prompt_text = edited_prompt

                    # Save buttons
                    btn_col1, btn_col2 = st.columns(2)
                    with btn_col1:
                        if st.button(
                            "Save to Agent", type="primary", use_container_width=True
                        ):
                            db.update_agent(selected_agent["id"], prompt=edited_prompt)
                            st.success("Prompt saved!")

                    with btn_col2:
                        if st.button("Reset", use_container_width=True):
                            st.session_state.training_prompt_text = selected_agent.get(
                                "prompt", ""
                            )
                            st.rerun()

                    # Show if prompt has unsaved changes
                    if edited_prompt != selected_agent.get("prompt", ""):
                        st.warning("You have unsaved changes")

                with chat_col:
                    st.markdown("#### Chat with Agent")

                    # Embed the browser test page in an iframe
                    # Use a key based on a counter to force reload
                    if "chat_reload_key" not in st.session_state:
                        st.session_state.chat_reload_key = 0

                    chat_url = f"{API_BASE_URL}/media/browser-test-page/{selected_agent['id']}?v={st.session_state.chat_reload_key}"
                    components.iframe(chat_url, height=520, scrolling=True)

                    if st.button(
                        "Reload Chat",
                        use_container_width=True,
                        help="Reload to test saved prompt changes",
                    ):
                        st.session_state.chat_reload_key += 1
                        st.rerun()

    else:
        st.info("No agents configured yet. Create an agent in the 'Create' tab first.")

# Footer
st.markdown("---")
st.caption("Sonus AI - AI Agent Management")
