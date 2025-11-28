"""
AI Agents Management - RingAI
Create, edit, and test AI voice agents with customizable prompts and voice settings.
"""

import streamlit as st
import pandas as pd
import base64
import asyncio
from datetime import datetime
from pathlib import Path

from utils.storage import get_db
from utils.styling import apply_ios_styling, render_sidebar
from utils.prompts import get_variable_buttons, AVAILABLE_VARIABLES


# Test voice phrase
TEST_VOICE_PHRASE = "Hello, I'm your agent from RingAI. Do you like the sound of my voice?"

# Piper US English voices with descriptions
# Recommended: en_US-lessac-medium for warm, East-Coast confidence tone
PIPER_VOICES = {
    # Female voices (recommended for closing)
    "en_US-lessac-medium": "Lessac (Female, US) - RECOMMENDED",
    "en_US-lessac-high": "Lessac HQ (Female, US)",
    "en_US-amy-medium": "Amy (Female, US)",
    "en_US-kathleen-low": "Kathleen (Female, US)",
    "en_US-kristin-medium": "Kristin (Female, US)",
    "en_US-ljspeech-medium": "LJSpeech (Female, US)",
    "en_US-hfc_female-medium": "HFC Female (Female, US)",
    # Male voices
    "en_US-joe-medium": "Joe (Male, US)",
    "en_US-john-medium": "John (Male, US)",
    "en_US-danny-low": "Danny (Male, US)",
    "en_US-bryce-medium": "Bryce (Male, US)",
    "en_US-kusal-medium": "Kusal (Male, US)",
    "en_US-arctic-medium": "Arctic (Male, US)",
    "en_US-hfc_male-medium": "HFC Male (Male, US)",
    "en_US-libritts-high": "LibriTTS (Multi, US)",
}

# Optimal Piper settings for natural-sounding outbound calls
PIPER_OPTIMAL_SETTINGS = {
    "speed": 1.05,        # Slightly faster than default (1.0 too robotic)
    "noise_scale": 0.33,  # Reduced from 0.66 for cleaner phone audio
    "length_scale": 1.0,  # Keep default
    "sentence_silence": 0.18,  # Natural pause between sentences
}


def download_piper_voice(voice_name: str) -> Path:
    """Download a Piper voice model if not already present."""
    import requests

    voice_dir = Path.home() / ".local/share/piper/voices"
    voice_dir.mkdir(parents=True, exist_ok=True)

    model_path = voice_dir / f"{voice_name}.onnx"
    config_path = voice_dir / f"{voice_name}.onnx.json"

    if model_path.exists() and config_path.exists():
        return model_path

    # Get voice info from Piper voices.json to find correct download path
    base_url = "https://huggingface.co/rhasspy/piper-voices/resolve/main"

    try:
        # Fetch voices.json to get actual file paths
        voices_url = f"{base_url}/voices.json"
        r = requests.get(voices_url)
        r.raise_for_status()
        voices_data = r.json()

        voice_info = voices_data.get(voice_name, {})
        files = voice_info.get('files', {})

        if not files:
            st.error(f"Voice {voice_name} not found in Piper voices")
            return None

        # Find the .onnx and .onnx.json files
        onnx_path = None
        json_path = None
        for file_path in files.keys():
            if file_path.endswith('.onnx') and not file_path.endswith('.onnx.json'):
                onnx_path = file_path
            elif file_path.endswith('.onnx.json'):
                json_path = file_path

        if not onnx_path or not json_path:
            st.error(f"Could not find model files for {voice_name}")
            return None

        st.info(f"Downloading voice model: {voice_name}...")

        # Download model file
        model_url = f"{base_url}/{onnx_path}"
        r = requests.get(model_url, stream=True)
        r.raise_for_status()
        with open(model_path, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

        # Download config file
        config_url = f"{base_url}/{json_path}"
        r = requests.get(config_url)
        r.raise_for_status()
        with open(config_path, 'w') as f:
            f.write(r.text)

        st.success(f"Downloaded {voice_name}")
        return model_path

    except Exception as e:
        st.error(f"Failed to download voice: {e}")
        return None


def generate_test_audio(voice_model: str, text: str = TEST_VOICE_PHRASE, speed: float = None) -> bytes:
    """
    Generate test audio using Piper TTS with optimal settings.
    Returns audio bytes in WAV format.
    """
    try:
        import wave
        import io
        from piper import PiperVoice
        from piper.config import SynthesisConfig

        # Download voice if needed
        model_path = download_piper_voice(voice_model)
        if not model_path:
            return None

        # Load voice
        voice = PiperVoice.load(str(model_path))

        # Use optimal settings for natural outbound call audio
        syn_config = SynthesisConfig(
            noise_scale=PIPER_OPTIMAL_SETTINGS["noise_scale"],
            length_scale=1.0 / (speed or PIPER_OPTIMAL_SETTINGS["speed"]),  # Inverse for length
            noise_w_scale=0.8,
        )

        # Create WAV in memory
        audio_buffer = io.BytesIO()
        with wave.open(audio_buffer, 'wb') as wav_file:
            voice.synthesize_wav(text, wav_file, syn_config=syn_config)

        audio_buffer.seek(0)
        return audio_buffer.read()

    except Exception as e:
        st.warning(f"Piper TTS error: {e}")

        # Fallback to edge-tts with optimal settings
        try:
            import edge_tts
            import io

            # Map to edge-tts voices as fallback (en-US-AvaNeural recommended for closing)
            edge_voices = {
                "en_US-lessac-medium": "en-US-AvaNeural",  # Best match for Lessac
                "en_US-amy-medium": "en-US-JennyNeural",
                "en_US-joe-medium": "en-US-GuyNeural",
                "en_US-john-medium": "en-US-ChristopherNeural",
                "en_US-danny-low": "en-US-DavisNeural",
                "en_US-bryce-medium": "en-US-AndrewNeural",
            }
            edge_voice = edge_voices.get(voice_model, "en-US-AvaNeural")

            async def generate():
                # Rate +8%, Pitch +2Hz for optimal closing tone
                communicate = edge_tts.Communicate(text, edge_voice, rate="+8%", pitch="+2Hz")
                audio_buffer = io.BytesIO()
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        audio_buffer.write(chunk["data"])
                audio_buffer.seek(0)
                return audio_buffer.read()

            return asyncio.run(generate())
        except:
            pass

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
st.title("AI Agents")

# Initialize database
db = get_db()

# Session state for editing
if 'editing_agent_id' not in st.session_state:
    st.session_state.editing_agent_id = None
if 'show_create_form' not in st.session_state:
    st.session_state.show_create_form = False
if 'agent_prompt_draft' not in st.session_state:
    st.session_state.agent_prompt_draft = ""
if 'agent_vm_draft' not in st.session_state:
    st.session_state.agent_vm_draft = ""

# ==================== EDIT AGENT DIALOG ====================
@st.dialog("Edit Agent", width="large")
def edit_agent_dialog(agent_id):
    agent = db.get_agent(agent_id)
    if not agent:
        st.error("Agent not found")
        return

    st.markdown(f"**Editing: {agent['name']}**")

    col1, col2 = st.columns(2)

    with col1:
        edit_name = st.text_input("Agent Name *", value=agent['name'] or "")

        # Voice selection with test button
        voice_col1, voice_col2 = st.columns([3, 1])
        with voice_col1:
            edit_voice = st.selectbox(
                "Voice Model",
                options=list(PIPER_VOICES.keys()),
                format_func=lambda x: PIPER_VOICES.get(x, x),
                index=list(PIPER_VOICES.keys()).index(agent['voice_model']) if agent.get('voice_model') in PIPER_VOICES else 0,
                key="edit_voice_select"
            )
        with voice_col2:
            st.write("")  # Spacer
            if st.button("Test", key="test_edit_voice", use_container_width=True):
                with st.spinner("Generating..."):
                    audio_data = generate_test_audio(edit_voice)
                    if audio_data:
                        st.session_state.edit_dialog_audio = audio_data
                        st.session_state.edit_dialog_voice = edit_voice

        edit_speed = st.slider("Speed", 0.5, 2.0, float(agent.get('speed', 1.0)), 0.1)
        edit_temp = st.slider("Temperature", 0.0, 1.0, float(agent.get('temperature', 0.7)), 0.05)

    with col2:
        edit_pitch = st.slider("Pitch", 0.5, 2.0, float(agent.get('pitch', 1.0)), 0.1)
        edit_interrupt = st.slider("Interrupt Sensitivity", 0.0, 1.0, float(agent.get('interrupt_sensitivity', 0.5)), 0.05)

        # Show audio player if test audio was generated
        if 'edit_dialog_audio' in st.session_state and st.session_state.edit_dialog_audio:
            st.markdown(f"**Preview:**")
            st.audio(st.session_state.edit_dialog_audio, format="audio/mp3")

    edit_prompt = st.text_area("Agent Prompt *", value=agent.get('prompt', ''), height=200, key="dialog_prompt")
    edit_vm = st.text_area("Voicemail Message", value=agent.get('vm_message', '') or '', height=100, key="dialog_vm")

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
                    vm_message=edit_vm if edit_vm else None
                )
                st.session_state.editing_agent_id = None
                # Clear test audio
                if 'edit_dialog_audio' in st.session_state:
                    del st.session_state.edit_dialog_audio
                st.rerun()
            else:
                st.error("Name and Prompt are required")

    with btn_col2:
        if st.button("Cancel", use_container_width=True):
            st.session_state.editing_agent_id = None
            # Clear test audio
            if 'edit_dialog_audio' in st.session_state:
                del st.session_state.edit_dialog_audio
            st.rerun()


# Tabs
tab1, tab2 = st.tabs(["Agents List", "Create/Edit Agent"])

# ==================== TAB 1: AGENTS LIST ====================
with tab1:
    # Show edit dialog if editing
    if st.session_state.editing_agent_id:
        edit_agent_dialog(st.session_state.editing_agent_id)

    st.markdown("### Configured AI Agents")

    # Get all agents
    agents = db.get_all_agents()

    if agents:
        # Display statistics
        st.metric("Total Agents", len(agents))

        # Agent actions
        st.markdown("### Agent Actions")

        col1, col2, col3 = st.columns([2, 1, 1])

        with col1:
            # Select agent dropdown
            agent_names = [a['name'] for a in agents]
            selected_agent_name = st.selectbox(
                "Select Agent",
                ["-- Select --"] + agent_names,
                key="select_agent"
            )

        with col2:
            st.write("")  # Spacer
            st.write("")  # Spacer
            if st.button("Edit", use_container_width=True):
                if selected_agent_name != "-- Select --":
                    # Find agent by name
                    selected_agent = next((a for a in agents if a['name'] == selected_agent_name), None)
                    if selected_agent:
                        st.session_state.editing_agent_id = selected_agent['id']
                        st.rerun()
                else:
                    st.warning("Please select an agent to edit")

        with col3:
            st.write("")  # Spacer
            st.write("")  # Spacer
            if st.button("Delete", use_container_width=True):
                if selected_agent_name != "-- Select --":
                    selected_agent = next((a for a in agents if a['name'] == selected_agent_name), None)
                    if selected_agent:
                        if db.delete_agent(selected_agent['id']):
                            st.success(f"Deleted agent: {selected_agent_name}")
                            st.rerun()
                        else:
                            st.error("Failed to delete agent")
                else:
                    st.warning("Please select an agent to delete")

        # Test agent
        st.markdown("### Test Agent")

        test_col1, test_col2, test_col3 = st.columns([2, 2, 1])

        with test_col1:
            test_agent_name = st.selectbox(
                "Select Agent to Test",
                ["-- Select --"] + agent_names,
                key="test_agent"
            )

        with test_col2:
            test_phone = st.text_input(
                "Destination Phone Number",
                value=st.session_state.get('test_phone_number', ''),
                placeholder="e.g., 3057768712",
                key="test_phone_input"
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
                    selected_agent = next((a for a in agents if a['name'] == test_agent_name), None)
                    if selected_agent:
                        try:
                            # Import SignalWire manager
                            from core.signalwire_manager import get_signalwire_manager

                            # Format phone number to E.164
                            formatted_phone = test_phone.strip()
                            formatted_phone = formatted_phone.replace('-', '').replace(' ', '').replace('(', '').replace(')', '').replace('.', '')
                            if not formatted_phone.startswith('+'):
                                if formatted_phone.startswith('1') and len(formatted_phone) == 11:
                                    formatted_phone = '+' + formatted_phone  # Already has country code
                                else:
                                    formatted_phone = '+1' + formatted_phone  # Add country code

                            # Get SignalWire manager and originate call
                            sw_manager = get_signalwire_manager()

                            # Run async call in sync context
                            import asyncio
                            loop = asyncio.new_event_loop()
                            asyncio.set_event_loop(loop)

                            result = loop.run_until_complete(
                                sw_manager.originate(
                                    endpoint=formatted_phone,
                                    variables={
                                        'agent_id': selected_agent['id'],
                                        'agent_name': selected_agent['name'],
                                        'test_call': 'true'
                                    }
                                )
                            )
                            loop.close()

                            st.success(f"""
                            **Test Call Initiated!**

                            - Agent: {test_agent_name}
                            - Calling: {formatted_phone}
                            - Call SID: {result.get('call_sid', 'N/A')}

                            Answer your phone to test the agent.
                            """)
                        except Exception as e:
                            st.error(f"Failed to initiate call: {str(e)}")
                    else:
                        st.error("Agent not found")

    else:
        st.info("No agents configured yet. Create your first agent in the 'Create/Edit Agent' tab.")

# ==================== TAB 2: CREATE/EDIT AGENT ====================
with tab2:
    # Check if editing existing agent
    agent_data = None
    if st.session_state.editing_agent_id:
        agent_data = db.get_agent(st.session_state.editing_agent_id)
        st.markdown(f"### Edit Agent: {agent_data['name']}")

        # Load agent data into session state drafts (only once when starting edit)
        if f'loaded_agent_{st.session_state.editing_agent_id}' not in st.session_state:
            st.session_state.agent_prompt_draft = agent_data.get('prompt', '') or ''
            st.session_state.agent_vm_draft = agent_data.get('vm_message', '') or ''
            st.session_state[f'loaded_agent_{st.session_state.editing_agent_id}'] = True

        # Cancel edit button
        if st.button("Back to Create New Agent"):
            st.session_state.editing_agent_id = None
            st.session_state.agent_prompt_draft = ""
            st.session_state.agent_vm_draft = ""
            # Clear loaded flag
            for key in list(st.session_state.keys()):
                if key.startswith('loaded_agent_'):
                    del st.session_state[key]
            st.rerun()
    else:
        st.markdown("### Create New Agent")

    # ========== VOICE SELECTION (Outside Form) ==========
    st.markdown("#### Voice Selection")

    # Voice model selection (Piper US voices)
    voice_options = list(PIPER_VOICES.keys())
    voice_labels = list(PIPER_VOICES.values())

    voice_col1, voice_col2 = st.columns([3, 1])

    with voice_col1:
        # Store voice selection in session state so it persists
        if 'selected_voice' not in st.session_state:
            st.session_state.selected_voice = agent_data['voice_model'] if agent_data and agent_data.get('voice_model') in voice_options else voice_options[0]

        # Create display format with labels
        voice_display = {PIPER_VOICES[k]: k for k in voice_options}
        selected_label = st.selectbox(
            "Voice *",
            voice_labels,
            index=voice_options.index(st.session_state.selected_voice) if st.session_state.selected_voice in voice_options else 0,
            key="voice_model_select",
            help="Select the voice for text-to-speech. Models are downloaded on first use."
        )
        voice_model = voice_display[selected_label]
        st.session_state.selected_voice = voice_model

    with voice_col2:
        st.write("")  # Spacer for alignment
        if st.button("Test Voice", use_container_width=True, type="primary"):
            with st.spinner("Generating audio..."):
                audio_data = generate_test_audio(voice_model)
                if audio_data:
                    st.session_state.test_audio = audio_data
                    st.session_state.test_audio_voice = voice_model
                else:
                    st.warning("TTS not available. Install gTTS: `pip install gTTS`")

    # Show audio player if test audio was generated
    if 'test_audio' in st.session_state and st.session_state.test_audio:
        st.markdown(f"**Preview: {st.session_state.get('test_audio_voice', 'voice')}**")
        st.caption(f'"{TEST_VOICE_PHRASE}"')
        # Use st.audio for MP3 from gTTS
        st.audio(st.session_state.test_audio, format="audio/mp3")

    st.markdown("---")

    # ========== AGENT FORM ==========
    with st.form("agent_form", clear_on_submit=False):
        st.markdown("#### Basic Information")

        agent_name = st.text_input(
            "Agent Name *",
            value=agent_data['name'] if agent_data else "",
            placeholder="e.g., Sales Bot, Support Agent",
            help="Unique name for this agent"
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
            key="prompt_textarea"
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
                value=float(agent_data['speed']) if agent_data else 1.0,
                step=0.1,
                help="Control how fast the agent speaks (1.0 = normal)"
            )

            pitch = st.slider(
                "Voice Pitch",
                min_value=0.5,
                max_value=2.0,
                value=float(agent_data['pitch']) if agent_data else 1.0,
                step=0.1,
                help="Control the voice pitch (1.0 = normal)"
            )

        with settings_col2:
            temperature = st.slider(
                "LLM Temperature",
                min_value=0.0,
                max_value=1.0,
                value=float(agent_data['temperature']) if agent_data else 0.7,
                step=0.05,
                help="Control response creativity (lower = more focused, higher = more creative)"
            )

            interrupt_sensitivity = st.slider(
                "Interrupt Sensitivity",
                min_value=0.0,
                max_value=1.0,
                value=float(agent_data['interrupt_sensitivity']) if agent_data else 0.5,
                step=0.05,
                help="How easily the agent can be interrupted (lower = harder to interrupt)"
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
            key="vm_textarea"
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
                use_container_width=True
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
                        if key.startswith('loaded_agent_'):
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
                        vm_message=vm_message if vm_message else None
                    )
                    if success:
                        st.success(f"Updated agent: {agent_name}")
                        st.session_state.editing_agent_id = None
                        st.session_state.agent_prompt_draft = ""
                        st.session_state.agent_vm_draft = ""
                        # Clear loaded flags
                        for key in list(st.session_state.keys()):
                            if key.startswith('loaded_agent_'):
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
                        vm_message=vm_message if vm_message else None
                    )
                    if agent_id:
                        st.success(f"Created agent: {agent_name}")
                        st.session_state.agent_prompt_draft = ""
                        st.session_state.agent_vm_draft = ""
                        st.rerun()
                    else:
                        st.error("Failed to create agent. Name might already exist.")

# Footer
st.markdown("---")
st.caption("RingAI - AI Agent Management")
