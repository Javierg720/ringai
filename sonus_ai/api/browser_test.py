"""
Browser Audio Test - WebRTC-like audio testing for agents
Allows testing agents directly from browser without phone calls.
"""

import asyncio
import base64
import json
import logging
import re
import time
from typing import Optional, Dict, Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.websockets import WebSocketState
from pydantic import BaseModel

from core.tts.edge_tts_provider import EdgeTTSProvider
from core.tts.deepgram_tts_provider import DeepgramTTSProvider
from utils.storage import get_db
from utils.config import get_config

logger = logging.getLogger(__name__)

router = APIRouter()

# Active browser test sessions
active_sessions: Dict[str, "BrowserTestSession"] = {}


class BrowserTestSession:
    """Handles a browser-based audio test session with an agent."""

    def __init__(self, websocket: WebSocket, agent_id: int, session_id: str):
        self.websocket = websocket
        self.agent_id = agent_id
        self.session_id = session_id
        self.is_active = True
        self.start_time = time.time()
        self.agent_name = "Agent"

        # Components
        self.tts: Optional[EdgeTTSProvider] = None
        self.llm_client = None  # Can be Groq or Gemini
        self.llm_provider = "groq"  # "groq" or "gemini"
        self.system_prompt = ""
        self.conversation_history = []
        self.temperature = 0.7

    async def initialize(self) -> bool:
        """Initialize the session for this agent."""
        db = get_db()
        agent = db.get_agent(self.agent_id)

        if not agent:
            await self.send_error("Agent not found")
            return False

        self.agent_name = agent.get("name", "Agent")

        # Get config
        config = get_config()

        # Build agent settings from database
        voice_model = agent.get("voice_model", "en-US-AvaNeural")
        speed = agent.get("speed", 1.0)
        pitch = agent.get("pitch", 1.0)
        self.temperature = agent.get("temperature", 0.7)
        self.llm_provider = agent.get("llm_provider", "groq")

        # Get and process system prompt
        self.system_prompt = agent.get("prompt", "You are a helpful assistant.")
        # Replace common variables for testing
        self.system_prompt = self.system_prompt.replace("{{first_name}}", "Friend")
        self.system_prompt = self.system_prompt.replace("{{lead_name}}", "Friend")
        self.system_prompt = self.system_prompt.replace(
            "{{business_name}}", "Test Business"
        )
        self.system_prompt = self.system_prompt.replace("{{company}}", "Test Company")
        self.system_prompt = self.system_prompt.replace(
            "{{agent_name}}", self.agent_name
        )

        logger.info(
            f"Creating browser test for agent '{self.agent_name}' - voice={voice_model}, speed={speed}, pitch={pitch}"
        )

        try:
            # Initialize TTS - Use Deepgram for deepgram-* voices, Edge TTS for others
            if voice_model.startswith("deepgram-"):
                # Extract Deepgram voice name (remove 'deepgram-' prefix)
                deepgram_voice = voice_model[9:]
                cfg = get_config()
                if cfg.DEEPGRAM_API_KEY:
                    self.tts = DeepgramTTSProvider(
                        api_key=cfg.DEEPGRAM_API_KEY,
                        voice=deepgram_voice,
                        rate=speed,
                    )
                    logger.info(f"Using Deepgram TTS with voice: {deepgram_voice}")
                else:
                    logger.warning(
                        "Deepgram voice requested but no API key, falling back to Edge TTS"
                    )
                    self.tts = EdgeTTSProvider(
                        voice="en-US-AvaNeural", rate=speed, pitch=pitch
                    )
            else:
                self.tts = EdgeTTSProvider(voice=voice_model, rate=speed, pitch=pitch)

            # Initialize LLM client based on provider
            cfg = get_config()

            if self.llm_provider == "gemini" and cfg.GEMINI_API_KEY:
                # Use Google Gemini
                import google.generativeai as genai

                genai.configure(api_key=cfg.GEMINI_API_KEY)
                self.llm_client = genai.GenerativeModel("gemini-2.0-flash")
                logger.info(f"Using Gemini LLM for browser test")
            else:
                # Default to Groq
                from groq import AsyncGroq

                api_key = cfg.WIDGET_GROQ_API_KEY or cfg.GROQ_API_KEY
                if not api_key:
                    raise ValueError(
                        "No GROQ API key configured. Set WIDGET_GROQ_API_KEY or GROQ_API_KEY in environment."
                    )
                self.llm_client = AsyncGroq(api_key=api_key)
                self.llm_provider = "groq"  # Ensure it's set to groq if fallback
                logger.info(f"Using Groq LLM for browser test")

            logger.info(
                f"Browser test session {self.session_id} initialized for agent '{self.agent_name}'"
            )
            return True

        except Exception as e:
            logger.error(f"Failed to initialize browser test: {e}")
            await self.send_error(f"Failed to initialize agent: {str(e)}")
            return False

    async def send_error(self, message: str):
        """Send error message to browser."""
        try:
            await self.websocket.send_json({"type": "error", "message": message})
        except Exception:
            pass

    async def send_status(self, status: str, message: str = ""):
        """Send status update to browser."""
        try:
            await self.websocket.send_json(
                {"type": "status", "status": status, "message": message}
            )
        except Exception:
            pass

    async def send_transcript(self, text: str, speaker: str, is_final: bool = True):
        """Send transcript to browser."""
        try:
            await self.websocket.send_json(
                {
                    "type": "transcript",
                    "text": text,
                    "speaker": speaker,
                    "is_final": is_final,
                }
            )
        except Exception:
            pass

    async def send_audio(self, audio_data: bytes):
        """Send audio data to browser."""
        if not self.is_active:
            return

        try:
            await self.websocket.send_json(
                {
                    "type": "audio",
                    "data": base64.b64encode(audio_data).decode("utf-8"),
                    "format": "mp3",
                }
            )
        except Exception as e:
            logger.error(f"Error sending audio to browser: {e}")

    async def get_llm_response(self, user_message: str) -> str:
        """Get response from LLM (Groq or Gemini)."""
        if not self.llm_client:
            return "Sorry, I'm not configured properly."

        # Normal conversation
        self.conversation_history.append({"role": "user", "content": user_message})

        try:
            if self.llm_provider == "gemini":
                # Gemini uses a different API format
                # Build conversation prompt
                conversation_text = f"System Instructions: {self.system_prompt}\n\n"
                for msg in self.conversation_history[-20:]:
                    role = "User" if msg["role"] == "user" else "Assistant"
                    conversation_text += f"{role}: {msg['content']}\n"
                conversation_text += "Assistant:"

                response = await self.llm_client.generate_content_async(
                    conversation_text,
                    generation_config={
                        "temperature": self.temperature,
                        "max_output_tokens": 150,
                    },
                )
                bot_response = response.text
            else:
                # Groq API
                messages = [{"role": "system", "content": self.system_prompt}]
                messages.extend(self.conversation_history[-20:])

                response = await self.llm_client.chat.completions.create(
                    messages=messages,
                    model="meta-llama/llama-4-scout-17b-16e-instruct",
                    temperature=self.temperature,
                )
                bot_response = response.choices[0].message.content

            self.conversation_history.append(
                {"role": "assistant", "content": bot_response}
            )
            return bot_response or "Sorry, I didn't get a response."

        except Exception as e:
            logger.error(f"LLM error ({self.llm_provider}): {e}")
            return "Sorry, I had trouble processing that."

    async def speak(self, text: str):
        """Synthesize and send audio to browser."""
        if not self.tts:
            return

        try:
            await self.send_status("speaking", f"{self.agent_name} is speaking...")

            # Split into sentences for streaming
            sentences = re.split(r"(?<=[.!?])\s+", text)

            for sentence in sentences:
                if not sentence.strip() or not self.is_active:
                    continue

                # Get MP3 audio from Edge TTS
                audio_data = await self.tts.synthesize_mp3(sentence)

                if audio_data:
                    await self.send_audio(audio_data)
                    # Small delay between sentences
                    await asyncio.sleep(0.1)

            await self.send_status("listening", "Listening...")

        except Exception as e:
            logger.error(f"TTS error: {e}")
            await self.send_status("listening", "Listening...")

    async def handle_user_text(self, text: str):
        """Process text input from user."""
        if not self.is_active:
            logger.warning(
                f"Browser test {self.session_id} - session not active, ignoring input"
            )
            return

        logger.info(f"Browser test {self.session_id} user input: {text}")

        # Send user transcript to browser
        await self.send_transcript(text, "user", True)
        await self.send_status("processing", "Thinking...")

        try:
            # Get LLM response
            logger.info(f"Browser test {self.session_id} calling LLM...")
            response = await self.get_llm_response(text)
            logger.info(
                f"Browser test {self.session_id} LLM returned: {response[:100] if response else 'None'}..."
            )

            if response:
                # Send bot transcript
                await self.send_transcript(response, "bot", True)

                # Generate and send TTS audio
                logger.info(f"Browser test {self.session_id} generating TTS...")
                await self.speak(response)
                logger.info(f"Browser test {self.session_id} TTS complete")
            else:
                logger.error(f"Browser test {self.session_id} - no LLM response")
                await self.send_transcript(
                    "Sorry, I didn't get a response.", "bot", True
                )
        except Exception as e:
            logger.error(f"Browser test {self.session_id} handle_user_text error: {e}")
            await self.send_error(f"Error: {str(e)}")

    async def _reload_agent(self):
        """Reload agent from database to get latest prompt changes."""
        db = get_db()
        agent = db.get_agent(self.agent_id)

        if not agent:
            logger.warning(
                f"Browser test {self.session_id} - agent {self.agent_id} not found during reload"
            )
            return

        self.agent_name = agent.get("name", "Agent")

        # Reload and process system prompt
        self.system_prompt = agent.get("prompt", "You are a helpful assistant.")
        self.system_prompt = self.system_prompt.replace("{{first_name}}", "Friend")
        self.system_prompt = self.system_prompt.replace("{{lead_name}}", "Friend")
        self.system_prompt = self.system_prompt.replace(
            "{{business_name}}", "Test Business"
        )
        self.system_prompt = self.system_prompt.replace("{{company}}", "Test Company")
        self.system_prompt = self.system_prompt.replace(
            "{{agent_name}}", self.agent_name
        )

        # Clear conversation history for fresh start
        self.conversation_history = []

        logger.info(
            f"Browser test {self.session_id} - reloaded agent '{self.agent_name}' with prompt length {len(self.system_prompt)}"
        )

    async def start_conversation(self):
        """Start the conversation with the bot's greeting."""
        logger.info(f"Browser test {self.session_id} starting conversation")

        # Reload agent from database to get latest prompt changes
        await self._reload_agent()

        # Extract greeting from prompt or use default
        greeting = self._extract_greeting()

        if not greeting:
            # Use a natural phone greeting - like picking up a call
            greeting = "Hello?"

        logger.info(f"Browser test {self.session_id} greeting: {greeting[:100]}...")

        # Add greeting to conversation history so LLM knows what it said
        self.conversation_history.append({"role": "assistant", "content": greeting})

        await self.send_transcript(greeting, "bot", True)
        await self.speak(greeting)
        logger.info(f"Browser test {self.session_id} greeting sent and spoken")

    def _extract_greeting(self) -> Optional[str]:
        """Extract greeting from the system prompt."""
        if not self.system_prompt:
            return None

        # Try to find GREETING, OPENER, or INTRO section
        patterns = [
            # [[EXACT INTRO – ...]]:\n"text"
            r'\[\[EXACT INTRO[^\]]*\]\][:\s]*["\'](.+?)["\'](?:\s*\[\[|$)',
            # [[INTRO...]]: "text"
            r'\[\[INTRO[^\]]*\]\][:\s]*["\'](.+?)["\'](?:\s*\[\[|$)',
            # GREETING: "text" or GREETING: text
            r'GREETING[:\s]*["\']?(.+?)["\']?\s*(?:\n\[|\n\n|$)',
            # OPENER: text
            r'OPENER[:\s]*["\']?(.+?)["\']?\s*(?:\n\[|\n\n|$)',
            # [GREETING]: text
            r"\[GREETING\][:\s]*(.+?)(?:\n\[|\n\n|$)",
            # [OPENER]: text
            r"\[OPENER\][:\s]*(.+?)(?:\n\[|\n\n|$)",
            # GREETING (only say once): text
            r"GREETING \(only say once\):\s*(.+?)(?:\n\n|AFTER OPENER|$)",
        ]

        for pattern in patterns:
            match = re.search(pattern, self.system_prompt, re.IGNORECASE | re.DOTALL)
            if match:
                greeting = match.group(1).strip()
                # Remove instruction brackets like [[wait for them to answer]]
                greeting = re.sub(r"\[\[.*?\]\]", "", greeting)
                # Clean up the greeting
                greeting = greeting.replace("{{first_name}}", "Friend")
                greeting = greeting.replace("{{lead_name}}", "Friend")
                greeting = greeting.replace("{{business_name}}", "your business")
                greeting = re.sub(r"\s+", " ", greeting)  # Normalize whitespace
                greeting = greeting.strip()
                # Take first 500 chars max
                if len(greeting) > 500:
                    greeting = greeting[:500] + "..."
                return greeting

        return None

    async def cleanup(self):
        """Clean up session resources."""
        self.is_active = False
        self.tts = None
        self.groq_client = None

        if self.session_id in active_sessions:
            del active_sessions[self.session_id]

        logger.info(f"Browser test session {self.session_id} cleaned up")


@router.get("/browser-test-page/{agent_id}", response_class=HTMLResponse)
async def browser_test_page(agent_id: int):
    """
    Serve the HTML page for browser-based agent testing (text chat mode).
    """
    db = get_db()
    agent = db.get_agent(agent_id)

    if not agent:
        return HTMLResponse(
            content="<html><body><h1>Agent not found</h1></body></html>",
            status_code=404,
        )

    agent_name = agent.get("name", "Agent")
    config = get_config()

    # Build WebSocket URL from webhook base URL
    ws_base = config.WEBHOOK_BASE_URL.replace("https://", "wss://").replace(
        "http://", "ws://"
    )

    html = get_browser_test_html(agent_id, agent_name, ws_base)
    return HTMLResponse(content=html)


@router.get("/voice-call/{agent_id}", response_class=HTMLResponse)
async def voice_call_page(agent_id: int):
    """
    Serve the HTML page for voice call mode - real conversation with microphone.
    """
    db = get_db()
    agent = db.get_agent(agent_id)

    if not agent:
        return HTMLResponse(
            content="<html><body><h1>Agent not found</h1></body></html>",
            status_code=404,
        )

    agent_name = agent.get("name", "Agent")
    config = get_config()

    # Build WebSocket URL from webhook base URL
    ws_base = config.WEBHOOK_BASE_URL.replace("https://", "wss://").replace(
        "http://", "ws://"
    )

    ws_url = f"{ws_base}/media/browser-test/{agent_id}"
    html = get_voice_call_html(agent_id, agent_name, ws_url, agent)
    return HTMLResponse(content=html)


class AgentSettingsUpdate(BaseModel):
    voice_model: Optional[str] = None
    speed: Optional[float] = None
    pitch: Optional[float] = None
    temperature: Optional[float] = None


@router.get("/agent-settings/{agent_id}")
async def get_agent_settings(agent_id: int):
    """Get agent voice settings."""
    db = get_db()
    agent = db.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    return JSONResponse(
        {
            "id": agent.get("id"),
            "name": agent.get("name"),
            "voice_model": agent.get("voice_model", "en-US-AvaNeural"),
            "speed": agent.get("speed", 1.0),
            "pitch": agent.get("pitch", 1.0),
            "temperature": agent.get("temperature", 0.7),
        }
    )


@router.post("/agent-settings/{agent_id}")
async def update_agent_settings(agent_id: int, settings: AgentSettingsUpdate):
    """Update agent voice settings."""
    db = get_db()
    agent = db.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Build update dict with only provided values
    updates = {}
    if settings.voice_model is not None:
        updates["voice_model"] = settings.voice_model
    if settings.speed is not None:
        updates["speed"] = settings.speed
    if settings.pitch is not None:
        updates["pitch"] = settings.pitch
    if settings.temperature is not None:
        updates["temperature"] = settings.temperature

    if updates:
        db.update_agent(agent_id, **updates)
        logger.info(f"Updated agent {agent_id} settings: {updates}")

    return JSONResponse({"status": "ok", "updated": updates})


@router.post("/reboot-server")
async def reboot_server():
    """Restart the dialer service via systemd."""
    import subprocess
    import asyncio

    async def do_restart():
        await asyncio.sleep(0.5)  # Give time for response to send
        subprocess.run(["sudo", "systemctl", "restart", "dialer"], check=False)

    asyncio.create_task(do_restart())
    return JSONResponse({"status": "ok", "message": "Server restarting..."})


@router.get("/listen-page/{call_sid}", response_class=HTMLResponse)
async def listen_page(call_sid: str):
    """
    Serve the HTML page for listening to a live call.
    This page runs outside the Streamlit iframe sandbox.
    """
    config = get_config()
    ws_base = config.WEBHOOK_BASE_URL.replace("https://", "wss://").replace(
        "http://", "ws://"
    )
    ws_url = f"{ws_base}/media/listen/{call_sid}"

    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Live Call - {call_sid[:8]}...</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0e1117;
            color: white;
            margin: 0;
            padding: 20px;
            min-height: 100vh;
        }}
        .container {{
            max-width: 500px;
            margin: 0 auto;
            text-align: center;
        }}
        h1 {{
            color: #00ff88;
            font-size: 24px;
            margin-bottom: 10px;
        }}
        .call-id {{
            color: #888;
            font-size: 12px;
            margin-bottom: 30px;
            word-break: break-all;
        }}
        .status {{
            background: #1a1a2e;
            border-radius: 12px;
            padding: 20px;
            margin: 20px 0;
        }}
        .status-text {{
            font-size: 18px;
            margin-bottom: 15px;
        }}
        .level-bar {{
            height: 8px;
            background: #333;
            border-radius: 4px;
            overflow: hidden;
            margin: 15px 0;
        }}
        .level-fill {{
            height: 100%;
            width: 0%;
            background: linear-gradient(90deg, #00ff88, #00ccff);
            transition: width 0.1s;
        }}
        button {{
            padding: 15px 30px;
            font-size: 18px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            margin: 10px;
        }}
        .start-btn {{
            background: #00ff88;
            color: #000;
        }}
        .stop-btn {{
            background: #ff4444;
            color: white;
        }}
        .hidden {{ display: none; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🎧 Live Call Audio</h1>
        <div class="call-id">Call: {call_sid}</div>
        
        <div id="start-section">
            <p style="color: #888; margin-bottom: 20px;">Click to start listening to this call</p>
            <button class="start-btn" onclick="startListening()">▶ Start Listening</button>
        </div>
        
        <div id="listening-section" class="hidden">
            <div class="status">
                <div class="status-text" id="status">● Connecting...</div>
                <div class="level-bar">
                    <div class="level-fill" id="level-bar"></div>
                </div>
            </div>
            <button class="stop-btn" onclick="stopListening()">⏹ Stop</button>
        </div>
    </div>

    <script>
        const wsUrl = "{ws_url}";
        let ws = null;
        let audioContext = null;
        let nextPlayTime = 0;
        
        // Mulaw decode table
        const MULAW_DECODE = new Int16Array(256);
        for (let i = 0; i < 256; i++) {{
            let m = i ^ 0xFF;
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
        
        function resample(samples8k, targetRate) {{
            const ratio = targetRate / 8000;
            const newLength = Math.floor(samples8k.length * ratio);
            const resampled = new Float32Array(newLength);
            for (let i = 0; i < newLength; i++) {{
                const srcIndex = i / ratio;
                const floor = Math.floor(srcIndex);
                const ceil = Math.min(floor + 1, samples8k.length - 1);
                const t = srcIndex - floor;
                resampled[i] = samples8k[floor] * (1 - t) + samples8k[ceil] * t;
            }}
            return resampled;
        }}
        
        async function playAudio(samples8k) {{
            if (!audioContext || audioContext.state === 'closed') return;
            
            if (audioContext.state === 'suspended') {{
                await audioContext.resume();
            }}
            
            const resampled = resample(samples8k, audioContext.sampleRate);
            const buffer = audioContext.createBuffer(1, resampled.length, audioContext.sampleRate);
            buffer.getChannelData(0).set(resampled);
            
            const source = audioContext.createBufferSource();
            source.buffer = buffer;
            source.connect(audioContext.destination);
            
            const currentTime = audioContext.currentTime;
            if (nextPlayTime < currentTime) {{
                nextPlayTime = currentTime + 0.02;
            }}
            source.start(nextPlayTime);
            nextPlayTime += buffer.duration;
            
            // Update level bar
            const maxSample = Math.max(...samples8k.map(Math.abs));
            document.getElementById('level-bar').style.width = (Math.min(maxSample * 300, 100)) + '%';
        }}
        
        function updateStatus(text) {{
            document.getElementById('status').textContent = text;
        }}
        
        function startListening() {{
            // Create AudioContext on user gesture
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
            console.log('AudioContext created:', audioContext.state, audioContext.sampleRate);
            
            // Show listening UI
            document.getElementById('start-section').classList.add('hidden');
            document.getElementById('listening-section').classList.remove('hidden');
            
            // Connect WebSocket
            ws = new WebSocket(wsUrl);
            
            ws.onopen = () => {{
                console.log('WebSocket connected');
                updateStatus('● Connected - waiting for audio...');
            }};
            
            let msgCount = 0;
            ws.onmessage = async (event) => {{
                try {{
                    const msg = JSON.parse(event.data);
                    if (msg.type === 'audio' && msg.payload) {{
                        msgCount++;
                        const samples = decodeMulaw(msg.payload);
                        if (msgCount <= 3) {{
                            console.log('Audio msg #' + msgCount + ': ' + samples.length + ' samples, first few:', samples.slice(0, 5));
                            console.log('AudioContext state:', audioContext.state, 'sampleRate:', audioContext.sampleRate);
                        }}
                        await playAudio(samples);
                        updateStatus('● Listening... (' + msg.source + ') [' + msgCount + ' packets]');
                    }} else if (msg.type === 'error') {{
                        console.error('Server error:', msg.message);
                        updateStatus('● Error: ' + msg.message);
                    }} else if (msg.type === 'keepalive') {{
                        // Ignore
                    }} else {{
                        console.log('Unknown message type:', msg.type);
                    }}
                }} catch(e) {{
                    console.error('Audio error:', e);
                }}
            }};
            
            ws.onerror = (e) => {{
                console.error('WebSocket error:', e);
                updateStatus('● Connection error');
            }};
            
            ws.onclose = () => {{
                updateStatus('○ Disconnected');
            }};
        }}
        
        function stopListening() {{
            if (ws) ws.close();
            if (audioContext) audioContext.close();
            
            document.getElementById('start-section').classList.remove('hidden');
            document.getElementById('listening-section').classList.add('hidden');
        }}
    </script>
</body>
</html>'''
    return HTMLResponse(content=html)


@router.websocket("/browser-test/{agent_id}")
async def browser_test_endpoint(websocket: WebSocket, agent_id: int):
    """
    WebSocket endpoint for browser-based agent testing.

    Protocol:
    - Client sends: {"type": "start"} to begin
    - Client sends: {"type": "text", "text": "..."} for text input
    - Client sends: {"type": "stop"} to end
    - Server sends: {"type": "audio", "data": "<base64>", "format": "mp3"}
    - Server sends: {"type": "transcript", "text": "...", "speaker": "bot|user"}
    - Server sends: {"type": "status", "status": "...", "message": "..."}
    """
    await websocket.accept()

    session_id = f"browser-{agent_id}-{int(time.time() * 1000)}"
    session = BrowserTestSession(websocket, agent_id, session_id)
    active_sessions[session_id] = session

    logger.info(f"Browser test WebSocket connected: {session_id}")

    try:
        # Send initial status
        await session.send_status("connecting", "Initializing agent...")

        # Initialize the session
        if not await session.initialize():
            await websocket.close()
            return

        await session.send_status(
            "ready", f"Ready to talk to {session.agent_name}. Click Start to begin."
        )

        # Main message loop
        while session.is_active:
            try:
                # Check WebSocket state before receiving
                if websocket.client_state != WebSocketState.CONNECTED:
                    logger.info(
                        f"Browser test {session_id} - WebSocket disconnected, exiting loop"
                    )
                    break

                data = await websocket.receive_text()
                logger.info(f"Browser test {session_id} received: {data[:200]}")
                message = json.loads(data)
                msg_type = message.get("type")
                logger.info(f"Browser test {session_id} message type: {msg_type}")

                if msg_type == "start":
                    logger.info(f"Browser test {session_id} - START command received")
                    await session.start_conversation()

                elif msg_type == "text":
                    text = message.get("text", "").strip()
                    logger.info(f"Browser test {session_id} - TEXT command: {text}")
                    if text:
                        await session.handle_user_text(text)

                elif msg_type == "stop":
                    logger.info(f"Browser test {session_id} - STOP command received")
                    await session.send_status("ended", "Conversation ended.")
                    break

                elif msg_type == "undo":
                    # Remove last exchange from conversation history
                    logger.info(f"Browser test {session_id} - UNDO command received")
                    if len(session.conversation_history) >= 2:
                        session.conversation_history.pop()  # Remove bot response
                        session.conversation_history.pop()  # Remove user message
                        logger.info(
                            f"Browser test {session_id} - Removed last exchange, history now has {len(session.conversation_history)} messages"
                        )
                    elif len(session.conversation_history) == 1:
                        session.conversation_history.pop()
                        logger.info(
                            f"Browser test {session_id} - Removed last message, history now empty"
                        )

                elif msg_type == "reset":
                    # Clear conversation history completely
                    logger.info(f"Browser test {session_id} - RESET command received")
                    session.conversation_history = []
                    logger.info(
                        f"Browser test {session_id} - Conversation history cleared"
                    )

                elif msg_type == "ping":
                    await websocket.send_json({"type": "pong"})

            except WebSocketDisconnect:
                logger.info(f"Browser test WebSocket disconnected: {session_id}")
                break
            except json.JSONDecodeError:
                await session.send_error("Invalid JSON message")
            except Exception as e:
                error_msg = str(e)
                logger.error(f"Error in browser test message loop: {error_msg}")
                # Break on connection errors to avoid spam
                if "WebSocket" in error_msg or "not connected" in error_msg.lower():
                    logger.info(
                        f"Browser test {session_id} - Breaking due to WebSocket error"
                    )
                    break
                await session.send_error(error_msg)

    except Exception as e:
        logger.error(f"Browser test session error: {e}")
    finally:
        await session.cleanup()
        try:
            if websocket.client_state == WebSocketState.CONNECTED:
                await websocket.close()
        except Exception:
            pass


def get_browser_test_html(agent_id: int, agent_name: str, ws_base_url: str) -> str:
    """
    Generate HTML for browser-based text chat testing.

    Args:
        agent_id: Agent ID
        agent_name: Agent name for display
        ws_base_url: WebSocket base URL
    """
    ws_url = f"{ws_base_url}/media/browser-test/{agent_id}"

    # Text chat mode
    return f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Talk to {agent_name}</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', sans-serif;
            background: linear-gradient(135deg, #1c1c1e 0%, #2c2c2e 100%);
            color: #fff; min-height: 100vh;
            display: flex; align-items: center; justify-content: center; padding: 20px;
        }}
        .container {{
            width: 100%; max-width: 500px;
            background: rgba(44, 44, 46, 0.8); backdrop-filter: blur(20px);
            border-radius: 20px; padding: 30px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
        }}
        .header {{ text-align: center; margin-bottom: 30px; }}
        .header h1 {{ font-size: 24px; font-weight: 600; margin-bottom: 8px; }}
        .header .subtitle {{ color: rgba(255, 255, 255, 0.6); font-size: 14px; }}
        .status-bar {{
            display: flex; align-items: center; justify-content: center; gap: 10px;
            margin-bottom: 20px; padding: 12px; background: rgba(0, 0, 0, 0.2); border-radius: 12px;
        }}
        .status-dot {{
            width: 10px; height: 10px; border-radius: 50%; background: #8e8e93; transition: all 0.3s;
        }}
        .status-dot.ready {{ background: #34c759; box-shadow: 0 0 10px rgba(52, 199, 89, 0.5); }}
        .status-dot.speaking {{ background: #007aff; animation: pulse 1.5s infinite; }}
        .status-dot.listening {{ background: #ff9500; animation: pulse 1.5s infinite; }}
        .status-dot.processing {{ background: #af52de; animation: pulse 1s infinite; }}
        .status-dot.error {{ background: #ff3b30; }}
        .status-dot.connecting {{ background: #ff9500; animation: pulse 1s infinite; }}
        @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.5; }} }}
        .status-text {{ font-size: 14px; color: rgba(255, 255, 255, 0.8); }}
        .chat-container {{
            height: 300px; overflow-y: auto; margin-bottom: 20px; padding: 15px;
            background: rgba(0, 0, 0, 0.2); border-radius: 12px;
        }}
        .message {{
            margin-bottom: 15px; padding: 12px 16px; border-radius: 16px;
            max-width: 85%; font-size: 14px; line-height: 1.4;
        }}
        .message.bot {{ background: rgba(0, 122, 255, 0.2); border: 1px solid rgba(0, 122, 255, 0.3); margin-right: auto; }}
        .message.user {{ background: rgba(52, 199, 89, 0.2); border: 1px solid rgba(52, 199, 89, 0.3); margin-left: auto; }}
        .message .speaker {{ font-size: 11px; color: rgba(255, 255, 255, 0.5); margin-bottom: 4px; text-transform: uppercase; }}
        .input-container {{ display: flex; gap: 10px; margin-bottom: 15px; }}
        .text-input {{
            flex: 1; padding: 14px 18px; border: none; border-radius: 12px;
            background: rgba(0, 0, 0, 0.3); color: #fff; font-size: 14px; outline: none;
        }}
        .text-input:focus {{ box-shadow: 0 0 0 2px rgba(0, 122, 255, 0.5); }}
        .text-input::placeholder {{ color: rgba(255, 255, 255, 0.4); }}
        .text-input:disabled {{ opacity: 0.5; }}
        .send-btn {{
            padding: 14px 24px; border: none; border-radius: 12px;
            background: linear-gradient(135deg, #007aff 0%, #0055cc 100%);
            color: white; font-size: 14px; font-weight: 600; cursor: pointer;
        }}
        .send-btn:disabled {{ background: rgba(142, 142, 147, 0.3); cursor: not-allowed; }}
        .controls {{ display: flex; gap: 10px; justify-content: center; }}
        .control-btn {{
            padding: 14px 28px; border: none; border-radius: 12px;
            font-size: 14px; font-weight: 600; cursor: pointer;
        }}
        .start-btn {{ background: linear-gradient(135deg, #34c759 0%, #248a3d 100%); color: white; }}
        .stop-btn {{ background: linear-gradient(135deg, #ff3b30 0%, #d70015 100%); color: white; }}
        .undo-btn {{ background: linear-gradient(135deg, #ff9500 0%, #cc7700 100%); color: white; }}
        .reset-btn {{ background: linear-gradient(135deg, #8e8e93 0%, #636366 100%); color: white; }}
        .control-btn:disabled {{ background: rgba(142, 142, 147, 0.3); color: rgba(255, 255, 255, 0.5); cursor: not-allowed; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Talk to {agent_name}</h1>
            <p class="subtitle">Test your agent with text chat</p>
        </div>
        <div class="status-bar">
            <div class="status-dot connecting" id="statusDot"></div>
            <span class="status-text" id="statusText">Connecting...</span>
        </div>
        <div class="chat-container" id="chatContainer">
            <div style="text-align: center; color: rgba(255,255,255,0.4); padding: 20px;">Click "Start Conversation" to begin</div>
        </div>
        <div class="input-container">
            <input type="text" class="text-input" id="textInput" placeholder="Type a message..." disabled>
            <button class="send-btn" id="sendBtn" disabled>Send</button>
        </div>
        <div class="controls">
            <button class="control-btn start-btn" id="startBtn" disabled>Start</button>
            <button class="control-btn undo-btn" id="undoBtn" disabled>Undo</button>
            <button class="control-btn reset-btn" id="resetBtn" disabled>Reset</button>
            <button class="control-btn stop-btn" id="stopBtn" disabled>End</button>
        </div>
    </div>
    <audio id="audioElement" style="display: none;"></audio>
    <script>
        const WS_URL = "{ws_url}";
        let ws = null, isStarted = false, audioQueue = [], isPlayingAudio = false;
        const statusDot = document.getElementById('statusDot');
        const statusText = document.getElementById('statusText');
        const chatContainer = document.getElementById('chatContainer');
        const textInput = document.getElementById('textInput');
        const sendBtn = document.getElementById('sendBtn');
        const startBtn = document.getElementById('startBtn');
        const stopBtn = document.getElementById('stopBtn');
        const undoBtn = document.getElementById('undoBtn');
        const resetBtn = document.getElementById('resetBtn');
        const audioElement = document.getElementById('audioElement');

        function updateStatus(status, text) {{
            statusDot.className = 'status-dot ' + status;
            statusText.textContent = text;
        }}

        function addMessage(text, speaker) {{
            const placeholder = chatContainer.querySelector('div[style*="text-align: center"]');
            if (placeholder) placeholder.remove();
            const msgDiv = document.createElement('div');
            msgDiv.className = 'message ' + speaker;
            msgDiv.innerHTML = '<div class="speaker">' + (speaker === 'bot' ? '{agent_name}' : 'You') + '</div>' + text;
            chatContainer.appendChild(msgDiv);
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }}

        function playAudio(audioData) {{
            audioQueue.push(audioData);
            if (!isPlayingAudio) playNextAudio();
        }}

        function playNextAudio() {{
            if (audioQueue.length === 0) {{ isPlayingAudio = false; return; }}
            isPlayingAudio = true;
            const audioData = audioQueue.shift();
            try {{
                const audioBlob = new Blob([Uint8Array.from(atob(audioData), c => c.charCodeAt(0))], {{ type: 'audio/mp3' }});
                audioElement.src = URL.createObjectURL(audioBlob);
                audioElement.play().catch(err => {{ console.error('Audio play error:', err); playNextAudio(); }});
            }} catch(e) {{ console.error('Audio decode error:', e); playNextAudio(); }}
        }}

        audioElement.onended = () => playNextAudio();

        function connect() {{
            updateStatus('connecting', 'Connecting...');
            ws = new WebSocket(WS_URL);
            ws.onopen = () => console.log('WebSocket connected');
            ws.onmessage = (event) => {{
                const msg = JSON.parse(event.data);
                switch(msg.type) {{
                    case 'status':
                        updateStatus(msg.status, msg.message);
                        if (msg.status === 'ready') startBtn.disabled = false;
                        else if (msg.status === 'ended') {{
                            startBtn.disabled = false; stopBtn.disabled = true;
                            undoBtn.disabled = true; resetBtn.disabled = true;
                            textInput.disabled = true; sendBtn.disabled = true; isStarted = false;
                        }}
                        break;
                    case 'audio': playAudio(msg.data); break;
                    case 'transcript': if (msg.is_final) addMessage(msg.text, msg.speaker); break;
                    case 'error': updateStatus('error', 'Error: ' + msg.message); break;
                }}
            }};
            ws.onerror = () => updateStatus('error', 'Connection error');
            ws.onclose = () => {{
                updateStatus('error', 'Disconnected');
                startBtn.disabled = true; stopBtn.disabled = true;
                textInput.disabled = true; sendBtn.disabled = true; isStarted = false;
                setTimeout(connect, 3000);
            }};
        }}

        startBtn.onclick = () => {{
            if (ws && ws.readyState === WebSocket.OPEN) {{
                ws.send(JSON.stringify({{ type: 'start' }}));
                startBtn.disabled = true; stopBtn.disabled = false;
                undoBtn.disabled = false; resetBtn.disabled = false;
                textInput.disabled = false; sendBtn.disabled = false; isStarted = true;
                chatContainer.innerHTML = '';
            }}
        }};

        stopBtn.onclick = () => {{ if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({{ type: 'stop' }})); }};

        undoBtn.onclick = () => {{
            if (ws && ws.readyState === WebSocket.OPEN && isStarted) {{
                // Remove last 2 messages (user + bot response) from UI
                const messages = chatContainer.querySelectorAll('.message');
                if (messages.length >= 2) {{
                    messages[messages.length - 1].remove();
                    messages[messages.length - 2].remove();
                }} else if (messages.length === 1) {{
                    messages[0].remove();
                }}
                // Tell server to undo
                ws.send(JSON.stringify({{ type: 'undo' }}));
                // Stop any playing audio
                audioElement.pause();
                audioQueue = [];
                isPlayingAudio = false;
                updateStatus('listening', 'Last exchange removed. Continue chatting...');
            }}
        }};

        resetBtn.onclick = () => {{
            if (ws && ws.readyState === WebSocket.OPEN) {{
                // Clear UI
                chatContainer.innerHTML = '<div style="text-align: center; color: rgba(255,255,255,0.4); padding: 20px;">Conversation reset. Click Start to begin again.</div>';
                // Tell server to reset
                ws.send(JSON.stringify({{ type: 'reset' }}));
                // Stop any playing audio
                audioElement.pause();
                audioQueue = [];
                isPlayingAudio = false;
                // Reset state
                startBtn.disabled = false; stopBtn.disabled = true;
                undoBtn.disabled = true; resetBtn.disabled = true;
                textInput.disabled = true; sendBtn.disabled = true; isStarted = false;
                updateStatus('ready', 'Conversation reset. Click Start to begin.');
            }}
        }};

        sendBtn.onclick = () => {{
            const text = textInput.value.trim();
            if (text && ws && ws.readyState === WebSocket.OPEN && isStarted) {{
                ws.send(JSON.stringify({{ type: 'text', text: text }}));
                textInput.value = ''; textInput.focus();
            }}
        }};

        textInput.onkeypress = (e) => {{ if (e.key === 'Enter' && !sendBtn.disabled) sendBtn.click(); }};
        setInterval(() => {{ if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({{ type: 'ping' }})); }}, 30000);
        connect();
    </script>
</body>
</html>
'''


def get_voice_call_html(
    agent_id: int, agent_name: str, ws_url: str, agent_data: Dict[str, Any]
) -> str:
    """
    Generate HTML for voice call mode - Sonus AI style with bar visualizer.
    Uses Web Speech API for speech recognition.
    Features a colorful bar visualizer that responds to audio.
    """
    # Get current agent settings (not used in new UI but kept for compatibility)
    current_voice = agent_data.get("voice_model", "en-US-AvaNeural")
    current_speed = agent_data.get("speed", 1.0)
    current_pitch = agent_data.get("pitch", 1.0)
    current_temp = agent_data.get("temperature", 0.7)

    return f'''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Talk to {agent_name} - Sonus AI</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        
        :root {{
            --gradient-start: #00E5FF;
            --gradient-mid: #7C4DFF;
            --gradient-end: #FF4081;
            --bg-dark: #0a0a0f;
            --bg-card: #12121a;
            --text-primary: #ffffff;
            --text-secondary: rgba(255, 255, 255, 0.7);
            --text-muted: rgba(255, 255, 255, 0.5);
        }}
        
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-dark);
            color: var(--text-primary);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 2rem;
            overflow-x: hidden;
        }}
        
        /* Gradient Background */
        .gradient-bg {{
            position: fixed;
            top: 0; left: 0;
            width: 100%; height: 100%;
            z-index: -1;
            overflow: hidden;
        }}
        
        .gradient-bg::before {{
            content: '';
            position: absolute;
            top: -50%; left: -50%;
            width: 200%; height: 200%;
            background: radial-gradient(circle at 30% 30%, rgba(0, 229, 255, 0.08) 0%, transparent 50%),
                        radial-gradient(circle at 70% 70%, rgba(124, 77, 255, 0.08) 0%, transparent 50%),
                        radial-gradient(circle at 50% 50%, rgba(255, 64, 129, 0.05) 0%, transparent 50%);
            animation: gradientMove 20s ease-in-out infinite;
        }}
        
        @keyframes gradientMove {{
            0%, 100% {{ transform: translate(0, 0) rotate(0deg); }}
            33% {{ transform: translate(30px, -30px) rotate(120deg); }}
            66% {{ transform: translate(-20px, 20px) rotate(240deg); }}
        }}
        
        .container {{
            text-align: center;
            max-width: 700px;
            width: 100%;
        }}
        
        .agent-badge {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 0.5rem 1rem;
            background: rgba(124, 77, 255, 0.15);
            border: 1px solid rgba(124, 77, 255, 0.3);
            border-radius: 50px;
            font-size: 0.85rem;
            color: #a78bfa;
            margin-bottom: 1.5rem;
        }}
        
        .agent-badge .dot {{
            width: 8px; height: 8px;
            background: #22c55e;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }}
        
        @keyframes pulse {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0.5; }}
        }}
        
        h1 {{
            font-size: clamp(2rem, 5vw, 3rem);
            font-weight: 700;
            margin-bottom: 0.5rem;
        }}
        
        h1 .gradient-text {{
            background: linear-gradient(135deg, var(--gradient-start), var(--gradient-mid), var(--gradient-end));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}
        
        .subtitle {{
            color: var(--text-secondary);
            font-size: 1.1rem;
            margin-bottom: 2rem;
        }}
        
        /* Try Me Button - Idle State */
        .try-me-section {{
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        
        .try-me-section.hidden {{ display: none; }}
        
        .try-me-container {{
            position: relative;
            margin-bottom: 2rem;
        }}
        
        .ripple {{
            position: absolute;
            width: 200px; height: 200px;
            border-radius: 50%;
            border: 1px solid rgba(124, 77, 255, 0.3);
            animation: rippleEffect 3s infinite;
            top: 50%; left: 50%;
            transform: translate(-50%, -50%);
        }}
        
        .ripple:nth-child(2) {{ animation-delay: 1s; }}
        .ripple:nth-child(3) {{ animation-delay: 2s; }}
        
        @keyframes rippleEffect {{
            0% {{ transform: translate(-50%, -50%) scale(1); opacity: 0.5; }}
            100% {{ transform: translate(-50%, -50%) scale(2); opacity: 0; }}
        }}
        
        .try-me-btn {{
            position: relative;
            width: 180px; height: 180px;
            border-radius: 50%;
            background: linear-gradient(135deg, rgba(0, 229, 255, 0.1), rgba(124, 77, 255, 0.1));
            border: 2px solid rgba(124, 77, 255, 0.3);
            cursor: pointer;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 8px;
            transition: all 0.3s ease;
            z-index: 1;
        }}
        
        .try-me-btn::before {{
            content: '';
            position: absolute;
            inset: -2px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--gradient-start), var(--gradient-mid), var(--gradient-end));
            z-index: -1;
            opacity: 0;
            transition: opacity 0.3s;
        }}
        
        .try-me-btn:hover::before {{ opacity: 1; }}
        
        .try-me-btn:hover {{
            transform: scale(1.05);
            box-shadow: 0 0 60px rgba(124, 77, 255, 0.4);
        }}
        
        .try-me-btn svg {{
            width: 50px; height: 50px;
            fill: white;
        }}
        
        .try-me-btn .text {{
            font-size: 1.1rem;
            font-weight: 600;
            color: white;
        }}
        
        .try-me-btn .subtext {{
            font-size: 0.75rem;
            color: var(--text-muted);
        }}
        
        /* Voice Interface - Active State */
        .voice-interface {{
            display: none;
            flex-direction: column;
            align-items: center;
            width: 100%;
        }}
        
        .voice-interface.active {{
            display: flex;
            animation: fadeIn 0.3s ease;
        }}
        
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(20px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        
        /* Visualizer */
        .visualizer-wrapper {{
            width: 100%;
            padding: 2rem 0;
        }}
        
        .visualizer-wrapper svg {{
            width: 100%;
            max-width: 500px;
            height: 150px;
            display: block;
            margin: 0 auto;
        }}
        
        .bar, .bar-overlay {{
            transform-origin: 50% 50%;
            transition: transform 0.05s linear;
            transform: scaleY(0.1);
        }}
        
        .call-status {{
            font-size: 1rem;
            color: var(--text-secondary);
            margin: 1rem 0;
            min-height: 24px;
        }}
        
        .call-status.speaking {{ color: #7C4DFF; }}
        .call-status.listening {{ color: #22c55e; }}
        
        /* Transcript */
        .transcript-area {{
            width: 100%;
            max-width: 500px;
            max-height: 200px;
            overflow-y: auto;
            background: rgba(0, 0, 0, 0.3);
            border-radius: 12px;
            padding: 1rem;
            margin: 1rem 0;
            text-align: left;
        }}
        
        .transcript-msg {{
            padding: 0.75rem;
            margin-bottom: 0.5rem;
            border-radius: 8px;
            font-size: 0.9rem;
        }}
        
        .transcript-msg.bot {{
            background: rgba(124, 77, 255, 0.2);
            margin-right: 20%;
        }}
        
        .transcript-msg.user {{
            background: rgba(0, 229, 255, 0.2);
            margin-left: 20%;
        }}
        
        .transcript-label {{
            font-size: 0.7rem;
            color: var(--text-muted);
            text-transform: uppercase;
            margin-bottom: 4px;
        }}
        
        /* End Call Button */
        .end-call-btn {{
            width: 70px; height: 70px;
            border-radius: 50%;
            border: none;
            background: linear-gradient(135deg, #ff3b30, #d70015);
            box-shadow: 0 8px 25px rgba(255, 59, 48, 0.4);
            cursor: pointer;
            font-size: 28px;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: all 0.3s;
            margin-top: 1rem;
        }}
        
        .end-call-btn:hover {{
            transform: scale(1.1);
            box-shadow: 0 12px 35px rgba(255, 59, 48, 0.5);
        }}
        
        .error-msg {{
            color: #ff3b30;
            font-size: 0.9rem;
            margin-top: 1rem;
        }}
        
        /* Call Timer */
        .call-timer {{
            font-size: 1.2rem;
            color: var(--text-secondary);
            font-variant-numeric: tabular-nums;
            margin-top: 0.5rem;
        }}
        
        @media (max-width: 600px) {{
            .container {{ padding: 0 1rem; }}
            .try-me-btn {{ width: 150px; height: 150px; }}
            .try-me-btn svg {{ width: 40px; height: 40px; }}
        }}
    </style>
</head>
<body>
    <div class="gradient-bg"></div>
    
    <div class="container">
        <div class="agent-badge">
            <span class="dot"></span>
            Agent Ready
        </div>
        
        <h1>Talk to <span class="gradient-text">{agent_name}</span></h1>
        <p class="subtitle">Click the button to start a voice conversation</p>
        
        <!-- Idle State: Try Me Button -->
        <div class="try-me-section" id="tryMeSection">
            <div class="try-me-container">
                <div class="ripple"></div>
                <div class="ripple"></div>
                <div class="ripple"></div>
                <button class="try-me-btn" id="tryMeBtn">
                    <svg viewBox="0 0 24 24">
                        <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5.91-3c-.49 0-.9.36-.98.85C16.52 14.2 14.47 16 12 16s-4.52-1.8-4.93-4.15c-.08-.49-.49-.85-.98-.85-.61 0-1.09.54-1 1.14.49 3 2.89 5.35 5.91 5.78V20c0 .55.45 1 1 1s1-.45 1-1v-2.08c3.02-.43 5.42-2.78 5.91-5.78.1-.6-.39-1.14-1-1.14z"/>
                    </svg>
                    <span class="text">Try Me</span>
                    <span class="subtext">Click to talk</span>
                </button>
            </div>
        </div>
        
        <!-- Active State: Voice Interface -->
        <div class="voice-interface" id="voiceInterface">
            <div class="visualizer-wrapper">
                <svg viewBox="0 0 160 100" fill="none">
                    <g id="visualizer-container">
                        <!-- Main bars: Cyan (#00E5FF) -> Purple (#7C4DFF) -> Pink (#FF4081) -->
                        <rect id="bar-0" class="bar" x="3" y="0" width="8" height="100" rx="4" fill="#00E5FF" />
                        <rect id="bar-1" class="bar" x="15" y="0" width="8" height="100" rx="4" fill="#00D4F5" />
                        <rect id="bar-2" class="bar" x="27" y="0" width="8" height="100" rx="4" fill="#20B8E8" />
                        <rect id="bar-3" class="bar" x="39" y="0" width="8" height="100" rx="4" fill="#3E9CDC" />
                        <rect id="bar-4" class="bar" x="51" y="0" width="8" height="100" rx="4" fill="#5C80D0" />
                        <rect id="bar-5" class="bar" x="63" y="0" width="8" height="100" rx="4" fill="#6C5FCC" />
                        <rect id="bar-6" class="bar" x="75" y="0" width="8" height="100" rx="4" fill="#7C4DFF" />
                        <rect id="bar-7" class="bar" x="87" y="0" width="8" height="100" rx="4" fill="#9545E8" />
                        <rect id="bar-8" class="bar" x="99" y="0" width="8" height="100" rx="4" fill="#B540C8" />
                        <rect id="bar-9" class="bar" x="111" y="0" width="8" height="100" rx="4" fill="#D540A8" />
                        <rect id="bar-10" class="bar" x="123" y="0" width="8" height="100" rx="4" fill="#E84090" />
                        <rect id="bar-11" class="bar" x="135" y="0" width="8" height="100" rx="4" fill="#F54088" />
                        <rect id="bar-12" class="bar" x="147" y="0" width="8" height="100" rx="4" fill="#FF4081" />
                        <!-- Overlay bars for depth (darker versions) -->
                        <rect id="bar-0-o" class="bar-overlay" x="3" y="0" width="8" height="100" rx="4" fill="#00A0B3" />
                        <rect id="bar-1-o" class="bar-overlay" x="15" y="0" width="8" height="100" rx="4" fill="#0095AB" />
                        <rect id="bar-2-o" class="bar-overlay" x="27" y="0" width="8" height="100" rx="4" fill="#1580A0" />
                        <rect id="bar-3-o" class="bar-overlay" x="39" y="0" width="8" height="100" rx="4" fill="#2A6B98" />
                        <rect id="bar-4-o" class="bar-overlay" x="51" y="0" width="8" height="100" rx="4" fill="#405890" />
                        <rect id="bar-5-o" class="bar-overlay" x="63" y="0" width="8" height="100" rx="4" fill="#4A4090" />
                        <rect id="bar-6-o" class="bar-overlay" x="75" y="0" width="8" height="100" rx="4" fill="#5535B3" />
                        <rect id="bar-7-o" class="bar-overlay" x="87" y="0" width="8" height="100" rx="4" fill="#6830A0" />
                        <rect id="bar-8-o" class="bar-overlay" x="99" y="0" width="8" height="100" rx="4" fill="#802888" />
                        <rect id="bar-9-o" class="bar-overlay" x="111" y="0" width="8" height="100" rx="4" fill="#982875" />
                        <rect id="bar-10-o" class="bar-overlay" x="123" y="0" width="8" height="100" rx="4" fill="#A82865" />
                        <rect id="bar-11-o" class="bar-overlay" x="135" y="0" width="8" height="100" rx="4" fill="#B5285D" />
                        <rect id="bar-12-o" class="bar-overlay" x="147" y="0" width="8" height="100" rx="4" fill="#B32858" />
                    </g>
                </svg>
            </div>
            
            <div class="call-status" id="callStatus">Connecting...</div>
            <div class="call-timer" id="callTimer">00:00</div>
            
            <div class="transcript-area" id="transcript"></div>
            
            <button class="end-call-btn" id="endCallBtn">📵</button>
            
            <div class="error-msg" id="errorMsg"></div>
        </div>
    </div>
    
    <audio id="audioElement" style="display: none;"></audio>
    
    <script>
        const WS_URL = "{ws_url}";
        const AGENT_NAME = "{agent_name}";
        const NUM_BARS = 13;
        const CENTER_INDEX = 6;
        
        // Elements
        const tryMeBtn = document.getElementById('tryMeBtn');
        const tryMeSection = document.getElementById('tryMeSection');
        const voiceInterface = document.getElementById('voiceInterface');
        const callStatus = document.getElementById('callStatus');
        const callTimer = document.getElementById('callTimer');
        const transcript = document.getElementById('transcript');
        const endCallBtn = document.getElementById('endCallBtn');
        const errorMsg = document.getElementById('errorMsg');
        const audio = document.getElementById('audioElement');
        
        // State
        let ws = null;
        let isInCall = false;
        let recognition = null;
        let audioQueue = [];
        let isPlaying = false;
        let isSpeaking = false;
        let callStartTime = null;
        let timerInterval = null;
        
        // Visualizer
        const barElements = [];
        const overlayElements = [];
        let audioContext = null;
        let analyser = null;
        let visualizerRunning = false;
        let rippleStateStartTime = Date.now();
        let currentPeakDistance = 0;
        
        // Setup bar elements
        for (let i = 0; i < NUM_BARS; i++) {{
            barElements.push(document.getElementById('bar-' + i));
            overlayElements.push(document.getElementById('bar-' + i + '-o'));
        }}
        
        // Visualizer functions
        function generateDampening(peakDist) {{
            const dampening = [];
            const PEAK_TAPER = [1.5, 0.95, 0.9, 0.8, 0.7, 0.5, 0.3];
            const maxPeak = PEAK_TAPER[peakDist];
            for (let dist = 0; dist <= CENTER_INDEX; dist++) {{
                let value;
                if (dist === peakDist) value = maxPeak;
                else if (Math.abs(dist - peakDist) === 1) value = maxPeak * 0.6;
                else if (Math.abs(dist - peakDist) === 2) value = maxPeak * 0.4;
                else value = maxPeak * 0.2;
                dampening[dist] = Math.max(0.1, value);
            }}
            return dampening;
        }}
        
        function renderVisualizer() {{
            if (!visualizerRunning) return;
            requestAnimationFrame(renderVisualizer);
            
            const now = Date.now();
            if (now - rippleStateStartTime > 150) {{
                currentPeakDistance = (currentPeakDistance + 1) % 7;
                rippleStateStartTime = now;
            }}
            
            const dampening = generateDampening(currentPeakDistance);
            let avgVolume = 0;
            
            if (analyser) {{
                const dataArray = new Uint8Array(analyser.frequencyBinCount);
                analyser.getByteFrequencyData(dataArray);
                avgVolume = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
            }}
            
            const baseScale = Math.max(0.1, (avgVolume / 255) * 2.5 + 0.1);
            
            for (let i = 0; i < NUM_BARS; i++) {{
                const dist = Math.abs(i - CENTER_INDEX);
                const scale = Math.min(1.0, baseScale * dampening[dist]);
                const overlayScale = Math.max(0.12, scale * 0.5);
                
                if (barElements[i]) {{
                    barElements[i].style.transform = 'scaleY(' + scale + ')';
                    overlayElements[i].style.transform = 'scaleY(' + overlayScale + ')';
                }}
            }}
        }}
        
        function connectAudioToVisualizer() {{
            if (!audioContext) {{
                audioContext = new (window.AudioContext || window.webkitAudioContext)();
                analyser = audioContext.createAnalyser();
                analyser.fftSize = 256;
                analyser.smoothingTimeConstant = 0.8;
            }}
            
            if (!audio._visualizerConnected) {{
                try {{
                    const source = audioContext.createMediaElementSource(audio);
                    source.connect(analyser);
                    analyser.connect(audioContext.destination);
                    audio._visualizerConnected = true;
                }} catch (e) {{ console.log('Audio connection:', e.message); }}
            }}
            
            if (audioContext.state === 'suspended') audioContext.resume();
        }}
        
        // Timer
        function formatTime(seconds) {{
            const mins = Math.floor(seconds / 60).toString().padStart(2, '0');
            const secs = (seconds % 60).toString().padStart(2, '0');
            return mins + ':' + secs;
        }}
        
        function startTimer() {{
            callStartTime = Date.now();
            timerInterval = setInterval(() => {{
                const elapsed = Math.floor((Date.now() - callStartTime) / 1000);
                callTimer.textContent = formatTime(elapsed);
            }}, 1000);
        }}
        
        function stopTimer() {{
            if (timerInterval) clearInterval(timerInterval);
            callTimer.textContent = '00:00';
        }}
        
        // WebSocket
        function connect() {{
            ws = new WebSocket(WS_URL);
            
            ws.onopen = () => {{
                console.log('WebSocket connected');
                ws.send(JSON.stringify({{ type: 'start' }}));
            }};
            
            ws.onmessage = (e) => {{
                const msg = JSON.parse(e.data);
                if (msg.type === 'audio') playAudio(msg.data);
                else if (msg.type === 'transcript' && msg.is_final) addMsg(msg.text, msg.speaker);
                else if (msg.type === 'status') {{
                    if (msg.status === 'speaking') {{
                        callStatus.textContent = AGENT_NAME + ' is speaking...';
                        callStatus.className = 'call-status speaking';
                    }} else if (msg.status === 'listening') {{
                        callStatus.textContent = 'Listening...';
                        callStatus.className = 'call-status listening';
                    }}
                }}
            }};
            
            ws.onerror = () => {{
                errorMsg.textContent = 'Connection error';
            }};
            
            ws.onclose = () => {{
                if (isInCall) setTimeout(connect, 2000);
            }};
        }}
        
        function addMsg(text, who) {{
            const div = document.createElement('div');
            div.className = 'transcript-msg ' + who;
            div.innerHTML = '<div class="transcript-label">' + (who === 'bot' ? AGENT_NAME : 'You') + '</div>' + text;
            transcript.appendChild(div);
            transcript.scrollTop = transcript.scrollHeight;
        }}
        
        function playAudio(data) {{
            audioQueue.push(data);
            if (!isPlaying) nextAudio();
        }}
        
        function nextAudio() {{
            if (!audioQueue.length) {{
                isPlaying = false;
                isSpeaking = false;
                callStatus.textContent = 'Listening...';
                callStatus.className = 'call-status listening';
                if (isInCall && recognition) try {{ recognition.start(); }} catch(e) {{}}
                return;
            }}
            
            isPlaying = true;
            isSpeaking = true;
            callStatus.textContent = AGENT_NAME + ' is speaking...';
            callStatus.className = 'call-status speaking';
            
            const data = audioQueue.shift();
            try {{
                audio.src = URL.createObjectURL(new Blob([Uint8Array.from(atob(data), c => c.charCodeAt(0))], {{ type: 'audio/mp3' }}));
                audio.play().catch(() => nextAudio());
            }} catch(e) {{ nextAudio(); }}
        }}
        
        audio.onended = nextAudio;
        
        // Speech Recognition
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        
        function initSR() {{
            if (!SR) {{
                errorMsg.textContent = 'Speech recognition not supported. Please use Chrome.';
                return;
            }}
            
            recognition = new SR();
            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = 'en-US';
            
            recognition.onresult = (e) => {{
                let hasInterim = false;
                let final = '';
                
                for (let i = e.resultIndex; i < e.results.length; i++) {{
                    if (e.results[i].isFinal) final += e.results[i][0].transcript;
                    else hasInterim = true;
                }}
                
                // Interrupt if user speaks while bot is talking
                if (hasInterim && isSpeaking) {{
                    if (ws && ws.readyState === 1) ws.send(JSON.stringify({{ type: 'interrupt' }}));
                    audio.pause();
                    audio.currentTime = 0;
                    audioQueue = [];
                    isPlaying = false;
                    isSpeaking = false;
                    callStatus.textContent = 'Listening...';
                    callStatus.className = 'call-status listening';
                }}
                
                if (final && ws && ws.readyState === 1) {{
                    addMsg(final, 'user');
                    ws.send(JSON.stringify({{ type: 'text', text: final }}));
                }}
            }};
            
            recognition.onend = () => {{
                if (isInCall) try {{ recognition.start(); }} catch(e) {{}}
            }};
            
            recognition.onerror = (e) => {{
                console.error('Speech recognition error:', e.error);
                if (e.error === 'not-allowed') errorMsg.textContent = 'Microphone access denied. Click the mic icon in address bar.';
                else if (e.error === 'no-speech') errorMsg.textContent = 'No speech detected. Try speaking louder.';
                else if (e.error === 'audio-capture') errorMsg.textContent = 'No microphone found.';
                else if (e.error === 'network') errorMsg.textContent = 'Network error in speech recognition.';
                else errorMsg.textContent = 'Speech error: ' + e.error;
            }};
            
            recognition.onstart = () => {{
                console.log('Speech recognition started');
                callStatus.textContent = 'Listening...';
                callStatus.className = 'call-status listening';
            }};
        }}
        
        function startCall() {{
            isInCall = true;
            transcript.innerHTML = '';
            errorMsg.textContent = '';
            
            initSR();
            
            // Start speech recognition
            if (recognition) {{
                try {{
                    recognition.start();
                    console.log('Starting speech recognition...');
                }} catch(e) {{
                    console.error('Failed to start recognition:', e);
                }}
            }}
            
            connectAudioToVisualizer();
            
            visualizerRunning = true;
            renderVisualizer();
            
            startTimer();
            connect();
            
            callStatus.textContent = 'Connecting...';
        }}
        
        function endCall() {{
            isInCall = false;
            isSpeaking = false;
            visualizerRunning = false;
            
            if (recognition) try {{ recognition.stop(); }} catch(e) {{}}
            recognition = null;
            
            audio.pause();
            audioQueue = [];
            isPlaying = false;
            
            stopTimer();
            
            if (ws && ws.readyState === 1) {{
                ws.send(JSON.stringify({{ type: 'stop' }}));
                ws.close();
            }}
            ws = null;
            
            // Reset bars
            for (let i = 0; i < NUM_BARS; i++) {{
                if (barElements[i]) {{
                    barElements[i].style.transform = 'scaleY(0.1)';
                    overlayElements[i].style.transform = 'scaleY(0.1)';
                }}
            }}
            
            // Switch back to idle
            voiceInterface.classList.remove('active');
            tryMeSection.classList.remove('hidden');
        }}
        
        // Event handlers
        tryMeBtn.onclick = () => {{
            tryMeSection.classList.add('hidden');
            voiceInterface.classList.add('active');
            startCall();
        }};
        
        endCallBtn.onclick = endCall;
        
        // Keep alive
        setInterval(() => {{
            if (ws && ws.readyState === 1) ws.send(JSON.stringify({{ type: 'ping' }}));
        }}, 30000);
    </script>
</body>
</html>
'''
