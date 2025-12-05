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
        self.groq_client = None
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
            # Initialize TTS - Use Ava voice for best quality
            self.tts = EdgeTTSProvider(voice=voice_model, rate=speed, pitch=pitch)

            # Initialize LLM client with DEDICATED API KEY for web widget
            # This keeps the widget separate from main dialer usage
            from groq import AsyncGroq

            WIDGET_GROQ_API_KEY = (
                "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"
            )
            self.groq_client = AsyncGroq(api_key=WIDGET_GROQ_API_KEY)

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
        """Get response from LLM."""
        if not self.groq_client:
            return "Sorry, I'm not configured properly."

        self.conversation_history.append({"role": "user", "content": user_message})

        messages = [{"role": "system", "content": self.system_prompt}]
        # Keep last 10 turns
        messages.extend(self.conversation_history[-20:])

        try:
            response = await self.groq_client.chat.completions.create(
                messages=messages,
                model="llama-3.3-70b-versatile",
                temperature=self.temperature,
            )

            bot_response = response.choices[0].message.content
            self.conversation_history.append(
                {"role": "assistant", "content": bot_response}
            )
            return bot_response

        except Exception as e:
            logger.error(f"LLM error: {e}")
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

    async def start_conversation(self):
        """Start the conversation with the bot's greeting."""
        logger.info(f"Browser test {self.session_id} starting conversation")

        # Extract greeting from prompt or use default
        greeting = self._extract_greeting()

        if not greeting:
            greeting = f"Hello! I'm {self.agent_name}. How can I help you today?"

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
    """Reboot the API server."""
    import subprocess
    import os
    import sys

    logger.info("Server reboot requested - restarting...")

    # Get the current working directory and command
    cwd = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # Start a new server process before exiting
    subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "api.server:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8080",
        ],
        cwd=cwd,
        start_new_session=True,
        stdout=open("/tmp/api.log", "w"),
        stderr=subprocess.STDOUT,
    )

    # Schedule shutdown of current process
    import asyncio

    asyncio.get_event_loop().call_later(1, lambda: os._exit(0))

    return JSONResponse({"status": "ok", "message": "Server rebooting..."})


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
                logger.error(f"Error in browser test message loop: {e}")
                await session.send_error(str(e))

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
    Generate HTML for voice call mode - real conversation with microphone.
    Uses Web Speech API for speech recognition.
    Features a particle orb audio visualizer that ripples when speaking.
    Includes voice settings panel that saves to database.
    """
    # Get current agent settings
    current_voice = agent_data.get("voice_model", "en-US-AvaNeural")
    current_speed = agent_data.get("speed", 1.0)
    current_pitch = agent_data.get("pitch", 1.0)
    current_temp = agent_data.get("temperature", 0.7)

    return f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Voice Call - {agent_name}</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', sans-serif;
            background: linear-gradient(135deg, #0a0a0f 0%, #1a1a2e 50%, #0f0f1a 100%);
            color: #fff; min-height: 100vh;
            display: flex; align-items: center; justify-content: center; padding: 20px;
            overflow-x: hidden;
        }}
        .main-container {{
            display: flex;
            gap: 20px;
            align-items: flex-start;
            justify-content: center;
            flex-wrap: wrap;
        }}
        .container {{
            width: 100%; max-width: 450px;
            background: rgba(20, 20, 35, 0.95); backdrop-filter: blur(20px);
            border-radius: 30px; padding: 40px 30px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5), 0 0 100px rgba(102, 126, 234, 0.1);
            text-align: center;
            border: 1px solid rgba(255,255,255,0.05);
        }}
        .settings-panel {{
            width: 280px;
            background: rgba(20, 20, 35, 0.95); backdrop-filter: blur(20px);
            border-radius: 20px; padding: 25px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
            border: 1px solid rgba(255,255,255,0.05);
        }}
        .settings-panel h3 {{
            font-size: 16px; font-weight: 600; margin-bottom: 20px;
            color: rgba(255,255,255,0.9);
            display: flex; align-items: center; gap: 8px;
        }}
        .setting-group {{
            margin-bottom: 18px;
        }}
        .setting-group label {{
            display: block; font-size: 12px; color: rgba(255,255,255,0.6);
            margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;
        }}
        .setting-group select, .setting-group input[type="range"] {{
            width: 100%; padding: 10px 12px;
            background: rgba(0,0,0,0.3); border: 1px solid rgba(255,255,255,0.1);
            border-radius: 10px; color: #fff; font-size: 14px;
            outline: none; cursor: pointer;
        }}
        .setting-group select:focus {{
            border-color: rgba(102, 126, 234, 0.5);
        }}
        .setting-group select option {{
            background: #1a1a2e; color: #fff;
        }}
        .slider-container {{
            display: flex; align-items: center; gap: 10px;
        }}
        .slider-container input[type="range"] {{
            flex: 1; -webkit-appearance: none; height: 6px;
            background: rgba(255,255,255,0.1); border-radius: 3px; border: none; padding: 0;
        }}
        .slider-container input[type="range"]::-webkit-slider-thumb {{
            -webkit-appearance: none; width: 18px; height: 18px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 50%; cursor: pointer;
            box-shadow: 0 2px 6px rgba(0,0,0,0.3);
        }}
        .slider-value {{
            min-width: 40px; text-align: right; font-size: 14px;
            color: rgba(255,255,255,0.8); font-variant-numeric: tabular-nums;
        }}
        .save-btn {{
            width: 100%; padding: 12px; margin-top: 10px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border: none; border-radius: 12px; color: white;
            font-size: 14px; font-weight: 600; cursor: pointer;
            transition: all 0.3s; box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }}
        .save-btn:hover {{
            transform: translateY(-2px); box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
        }}
        .save-btn:disabled {{
            opacity: 0.5; cursor: not-allowed; transform: none;
        }}
        .save-status {{
            font-size: 12px; color: #34c759; margin-top: 8px; text-align: center;
            opacity: 0; transition: opacity 0.3s;
        }}
        .save-status.show {{ opacity: 1; }}
        
        /* Particle Orb Visualizer */
        .orb-container {{
            width: 280px; height: 280px;
            margin: 0 auto 25px;
            position: relative;
            display: flex; align-items: center; justify-content: center;
        }}
        #orbCanvas {{
            position: absolute;
            top: 0; left: 0;
            width: 100%; height: 100%;
        }}
        .orb-glow {{
            position: absolute;
            width: 160px; height: 160px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(220, 225, 235, 0.4) 0%, rgba(180, 190, 210, 0.2) 40%, transparent 70%);
            filter: blur(25px);
            transition: all 0.3s;
        }}
        .orb-glow.speaking {{
            width: 200px; height: 200px;
            background: radial-gradient(circle, rgba(255, 255, 255, 0.6) 0%, rgba(200, 210, 230, 0.4) 40%, transparent 70%);
            animation: glowPulse 0.5s ease-in-out infinite;
        }}
        .orb-glow.listening {{
            background: radial-gradient(circle, rgba(220, 230, 245, 0.4) 0%, rgba(180, 200, 220, 0.2) 40%, transparent 70%);
            animation: glowPulse 1.5s ease-in-out infinite;
        }}
        @keyframes glowPulse {{
            0%, 100% {{ opacity: 1; transform: scale(1); }}
            50% {{ opacity: 0.7; transform: scale(1.1); }}
        }}
        
        .agent-name {{ font-size: 24px; font-weight: 600; margin-bottom: 5px; }}
        .call-status {{ color: rgba(255,255,255,0.6); font-size: 14px; margin-bottom: 25px; }}
        .call-status.active {{ color: #34c759; }}
        .transcript-box {{
            background: rgba(0,0,0,0.4); border-radius: 16px; padding: 20px;
            min-height: 120px; max-height: 200px; overflow-y: auto;
            margin-bottom: 25px; text-align: left;
            border: 1px solid rgba(255,255,255,0.05);
        }}
        .transcript {{ margin-bottom: 12px; padding: 10px 14px; border-radius: 12px; font-size: 14px; }}
        .transcript.user {{ background: rgba(52, 199, 89, 0.2); margin-left: 20%; }}
        .transcript.bot {{ background: rgba(102, 126, 234, 0.2); margin-right: 20%; }}
        .transcript .label {{ font-size: 10px; color: rgba(255,255,255,0.5); margin-bottom: 4px; text-transform: uppercase; }}
        .live-transcript {{ 
            color: rgba(255,255,255,0.5); font-style: italic; padding: 10px;
            border: 1px dashed rgba(255,255,255,0.2); border-radius: 8px; margin-top: 10px;
        }}
        .call-btn {{
            width: 70px; height: 70px; border-radius: 50%; border: none;
            font-size: 28px; cursor: pointer; transition: all 0.3s;
            display: inline-flex; align-items: center; justify-content: center;
            margin: 0 12px;
        }}
        .call-btn.start {{
            background: linear-gradient(135deg, #34c759 0%, #248a3d 100%);
            box-shadow: 0 8px 25px rgba(52, 199, 89, 0.4);
        }}
        .call-btn.start:hover {{ transform: scale(1.1); box-shadow: 0 12px 35px rgba(52, 199, 89, 0.5); }}
        .call-btn.end {{
            background: linear-gradient(135deg, #ff3b30 0%, #d70015 100%);
            box-shadow: 0 8px 25px rgba(255, 59, 48, 0.4);
        }}
        .call-btn.end:hover {{ transform: scale(1.1); box-shadow: 0 12px 35px rgba(255, 59, 48, 0.5); }}
        .call-btn:disabled {{ opacity: 0.4; cursor: not-allowed; transform: none; box-shadow: none; }}
        .call-timer {{ font-size: 18px; color: rgba(255,255,255,0.8); margin-top: 20px; font-variant-numeric: tabular-nums; }}
        .mic-indicator {{
            display: inline-block; width: 12px; height: 12px; border-radius: 50%;
            background: #8e8e93; margin-right: 8px; vertical-align: middle;
        }}
        .mic-indicator.active {{ background: #ff9500; animation: pulse 1s infinite; }}
        @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.5; }} }}
        .error-msg {{ color: #ff3b30; font-size: 12px; margin-top: 10px; }}
        .controls {{ display: flex; justify-content: center; gap: 20px; }}
        
        @media (max-width: 800px) {{
            .main-container {{ flex-direction: column; align-items: center; }}
            .settings-panel {{ width: 100%; max-width: 450px; }}
        }}
    </style>
</head>
<body>
    <div class="main-container">
        <div class="container">
            <div class="orb-container">
                <div class="orb-glow" id="orbGlow"></div>
                <canvas id="orbCanvas" width="280" height="280"></canvas>
            </div>
            <div class="agent-name">{agent_name}</div>
            <div class="call-status" id="callStatus">Ready to call</div>
            
            <div class="transcript-box" id="transcriptBox">
                <div style="color: rgba(255,255,255,0.4); text-align: center;">
                    Click the green button to start the call
                </div>
            </div>
            
            <div class="controls">
                <button class="call-btn start" id="startBtn" title="Start Call">&#x1F4DE;</button>
                <button class="call-btn end" id="endBtn" title="End Call" disabled>&#x1F4F5;</button>
            </div>
            
            <div class="call-timer" id="callTimer" style="display: none;">00:00</div>
            <div class="error-msg" id="errorMsg"></div>
        </div>
        
        <div class="settings-panel">
            <h3>&#x2699;&#xFE0F; Voice Settings</h3>
            
            <div class="setting-group">
                <label>Voice</label>
                <select id="voiceSelect">
                    <option value="en-US-AvaNeural" {"selected" if current_voice == "en-US-AvaNeural" else ""}>Ava (Female) - BEST for Sales</option>
                    <option value="en-US-AndrewNeural" {"selected" if current_voice == "en-US-AndrewNeural" else ""}>Andrew (Male)</option>
                    <option value="en-US-EmmaNeural" {"selected" if current_voice == "en-US-EmmaNeural" else ""}>Emma (Female)</option>
                    <option value="en-US-BrianNeural" {"selected" if current_voice == "en-US-BrianNeural" else ""}>Brian (Male)</option>
                    <option value="en-US-JennyNeural" {"selected" if current_voice == "en-US-JennyNeural" else ""}>Jenny (Female)</option>
                    <option value="en-US-GuyNeural" {"selected" if current_voice == "en-US-GuyNeural" else ""}>Guy (Male)</option>
                    <option value="en-US-AriaNeural" {"selected" if current_voice == "en-US-AriaNeural" else ""}>Aria (Female)</option>
                    <option value="en-US-DavisNeural" {"selected" if current_voice == "en-US-DavisNeural" else ""}>Davis (Male)</option>
                    <option value="en-US-AmberNeural" {"selected" if current_voice == "en-US-AmberNeural" else ""}>Amber (Female)</option>
                    <option value="en-US-AshleyNeural" {"selected" if current_voice == "en-US-AshleyNeural" else ""}>Ashley (Female)</option>
                    <option value="en-US-CoraNeural" {"selected" if current_voice == "en-US-CoraNeural" else ""}>Cora (Female)</option>
                    <option value="en-US-ElizabethNeural" {"selected" if current_voice == "en-US-ElizabethNeural" else ""}>Elizabeth (Female)</option>
                    <option value="en-US-MichelleNeural" {"selected" if current_voice == "en-US-MichelleNeural" else ""}>Michelle (Female)</option>
                    <option value="en-US-MonicaNeural" {"selected" if current_voice == "en-US-MonicaNeural" else ""}>Monica (Female)</option>
                    <option value="en-US-SaraNeural" {"selected" if current_voice == "en-US-SaraNeural" else ""}>Sara (Female)</option>
                    <option value="en-US-AnaNeural" {"selected" if current_voice == "en-US-AnaNeural" else ""}>Ana (Female - Child)</option>
                    <option value="en-US-BrandonNeural" {"selected" if current_voice == "en-US-BrandonNeural" else ""}>Brandon (Male)</option>
                    <option value="en-US-ChristopherNeural" {"selected" if current_voice == "en-US-ChristopherNeural" else ""}>Christopher (Male)</option>
                    <option value="en-US-EricNeural" {"selected" if current_voice == "en-US-EricNeural" else ""}>Eric (Male)</option>
                    <option value="en-US-JacobNeural" {"selected" if current_voice == "en-US-JacobNeural" else ""}>Jacob (Male)</option>
                    <option value="en-US-JasonNeural" {"selected" if current_voice == "en-US-JasonNeural" else ""}>Jason (Male)</option>
                    <option value="en-US-TonyNeural" {"selected" if current_voice == "en-US-TonyNeural" else ""}>Tony (Male)</option>
                </select>
            </div>
            
            <div class="setting-group">
                <label>Speed</label>
                <div class="slider-container">
                    <input type="range" id="speedSlider" min="0.5" max="2.0" step="0.1" value="{current_speed}">
                    <span class="slider-value" id="speedValue">{current_speed}x</span>
                </div>
            </div>
            
            <div class="setting-group">
                <label>Pitch</label>
                <div class="slider-container">
                    <input type="range" id="pitchSlider" min="0.5" max="2.0" step="0.1" value="{current_pitch}">
                    <span class="slider-value" id="pitchValue">{current_pitch}x</span>
                </div>
            </div>
            
            <div class="setting-group">
                <label>Temperature</label>
                <div class="slider-container">
                    <input type="range" id="tempSlider" min="0.0" max="1.0" step="0.05" value="{current_temp}">
                    <span class="slider-value" id="tempValue">{current_temp}</span>
                </div>
            </div>
            
            <button class="save-btn" id="saveBtn">Save Settings</button>
            <div class="save-status" id="saveStatus">Settings saved!</div>
            
            <button class="save-btn" id="rebootBtn" style="margin-top: 15px; background: linear-gradient(135deg, #ff3b30 0%, #d70015 100%); box-shadow: 0 4px 15px rgba(255, 59, 48, 0.3);">Reboot Server</button>
        </div>
    </div>
    
    <audio id="audioElement" style="display: none;"></audio>
    
    <script>
        const WS_URL = "{ws_url}";
        const AGENT_ID = {agent_id};
        let ws = null;
        let isInCall = false;
        let recognition = null;
        let audioQueue = [];
        let isPlayingAudio = false;
        let callStartTime = null;
        let timerInterval = null;
        let isAgentSpeaking = false;
        
        // Particle Orb Visualizer
        const canvas = document.getElementById('orbCanvas');
        const ctx = canvas.getContext('2d');
        const orbGlow = document.getElementById('orbGlow');
        const centerX = canvas.width / 2;
        const centerY = canvas.height / 2;
        const baseRadius = 85;
        const numParticles = 1200;
        let particles = [];
        let animationId = null;
        let speakingIntensity = 0;
        let targetIntensity = 0;
        
        // Initialize particles on sphere surface
        function initParticles() {{
            particles = [];
            for (let i = 0; i < numParticles; i++) {{
                // Use fibonacci sphere for even distribution
                const phi = Math.acos(1 - 2 * (i + 0.5) / numParticles);
                const theta = Math.PI * (1 + Math.sqrt(5)) * i;
                
                particles.push({{
                    phi: phi,
                    theta: theta,
                    baseX: Math.sin(phi) * Math.cos(theta),
                    baseY: Math.sin(phi) * Math.sin(theta),
                    baseZ: Math.cos(phi),
                    offset: Math.random() * Math.PI * 2,
                    speed: 0.5 + Math.random() * 0.5,
                    size: 1 + Math.random() * 1.5
                }});
            }}
        }}
        
        // Render particles
        let time = 0;
        let rotationY = 0;
        
        function renderOrb() {{
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            time += 0.016;
            rotationY += 0.003;
            
            // Smooth intensity transition
            speakingIntensity += (targetIntensity - speakingIntensity) * 0.1;
            
            // Sort particles by z for depth
            const sortedParticles = particles.map((p, i) => {{
                // Rotate around Y axis
                const cosR = Math.cos(rotationY);
                const sinR = Math.sin(rotationY);
                const rotX = p.baseX * cosR - p.baseZ * sinR;
                const rotZ = p.baseX * sinR + p.baseZ * cosR;
                
                // Calculate ripple displacement
                const wavePhase = p.phi * 3 + time * p.speed * 2 + p.offset;
                const ripple = Math.sin(wavePhase) * speakingIntensity * 15;
                const breathe = Math.sin(time * 0.5 + p.offset) * 2;
                
                const radius = baseRadius + ripple + breathe;
                
                return {{
                    x: rotX * radius,
                    y: p.baseY * radius,
                    z: rotZ * radius,
                    size: p.size,
                    originalZ: rotZ
                }};
            }}).sort((a, b) => a.z - b.z);
            
            // Draw particles
            sortedParticles.forEach(p => {{
                const screenX = centerX + p.x;
                const screenY = centerY + p.y;
                
                // Depth-based size and opacity
                const depthFactor = (p.z + baseRadius + 20) / (baseRadius * 2 + 40);
                const size = p.size * (0.5 + depthFactor * 0.8);
                const alpha = 0.3 + depthFactor * 0.7;
                
                // Color based on state and position - VIBRANT SHINY SILVER
                let r, g, b;
                const shimmer = Math.sin(time * 3 + p.originalZ * 5) * 0.15 + 0.85;
                if (isAgentSpeaking) {{
                    // Bright white silver with shimmer when speaking
                    const colorPhase = (p.originalZ + 1) / 2;
                    const brightness = 200 + colorPhase * 55;
                    r = Math.floor(brightness * shimmer);
                    g = Math.floor((brightness - 10) * shimmer);
                    b = Math.floor(brightness * shimmer);
                }} else if (isInCall) {{
                    // Cool silver with slight blue tint when listening
                    const brightness = 180 + depthFactor * 60;
                    r = Math.floor((brightness - 15) * shimmer);
                    g = Math.floor((brightness - 5) * shimmer);
                    b = Math.floor(brightness * shimmer);
                }} else {{
                    // Elegant silver idle
                    const brightness = 160 + depthFactor * 80;
                    r = Math.floor(brightness * shimmer);
                    g = Math.floor((brightness + 5) * shimmer);
                    b = Math.floor((brightness + 15) * shimmer);
                }}
                
                ctx.beginPath();
                ctx.arc(screenX, screenY, size, 0, Math.PI * 2);
                ctx.fillStyle = `rgba(${{r}}, ${{g}}, ${{b}}, ${{alpha}})`;
                ctx.fill();
            }});
            
            animationId = requestAnimationFrame(renderOrb);
        }}
        
        function setOrbState(state) {{
            if (state === 'speaking') {{
                targetIntensity = 1;
                orbGlow.className = 'orb-glow speaking';
            }} else if (state === 'listening') {{
                targetIntensity = 0.2;
                orbGlow.className = 'orb-glow listening';
            }} else {{
                targetIntensity = 0;
                orbGlow.className = 'orb-glow';
            }}
        }}
        
        // Initialize and start animation
        initParticles();
        renderOrb();
        
        const callStatus = document.getElementById('callStatus');
        const transcriptBox = document.getElementById('transcriptBox');
        const startBtn = document.getElementById('startBtn');
        const endBtn = document.getElementById('endBtn');
        const callTimer = document.getElementById('callTimer');
        const errorMsg = document.getElementById('errorMsg');
        const audioElement = document.getElementById('audioElement');
        
        // Check for speech recognition support
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {{
            errorMsg.textContent = 'Speech recognition not supported. Please use Chrome.';
            startBtn.disabled = true;
        }}
        
        function updateStatus(status, isActive = false) {{
            callStatus.textContent = status;
            callStatus.className = 'call-status' + (isActive ? ' active' : '');
        }}
        
        function addTranscript(text, speaker, isLive = false) {{
            if (isLive) {{
                let liveEl = transcriptBox.querySelector('.live-transcript');
                if (!liveEl) {{
                    liveEl = document.createElement('div');
                    liveEl.className = 'live-transcript';
                    transcriptBox.appendChild(liveEl);
                }}
                liveEl.innerHTML = '<span class="mic-indicator active"></span>' + text;
            }} else {{
                // Remove live transcript
                const liveEl = transcriptBox.querySelector('.live-transcript');
                if (liveEl) liveEl.remove();
                
                // Remove placeholder
                const placeholder = transcriptBox.querySelector('div[style*="text-align: center"]');
                if (placeholder) placeholder.remove();
                
                const div = document.createElement('div');
                div.className = 'transcript ' + speaker;
                div.innerHTML = '<div class="label">' + (speaker === 'bot' ? '{agent_name}' : 'You') + '</div>' + text;
                transcriptBox.appendChild(div);
                transcriptBox.scrollTop = transcriptBox.scrollHeight;
            }}
        }}
        
        function formatTime(seconds) {{
            const mins = Math.floor(seconds / 60).toString().padStart(2, '0');
            const secs = (seconds % 60).toString().padStart(2, '0');
            return mins + ':' + secs;
        }}
        
        function startTimer() {{
            callStartTime = Date.now();
            callTimer.style.display = 'block';
            timerInterval = setInterval(() => {{
                const elapsed = Math.floor((Date.now() - callStartTime) / 1000);
                callTimer.textContent = formatTime(elapsed);
            }}, 1000);
        }}
        
        function stopTimer() {{
            if (timerInterval) clearInterval(timerInterval);
            callTimer.style.display = 'none';
        }}
        
        function playAudio(audioData) {{
            audioQueue.push(audioData);
            if (!isPlayingAudio) playNextAudio();
        }}
        
        function playNextAudio() {{
            if (audioQueue.length === 0) {{
                isPlayingAudio = false;
                isAgentSpeaking = false;
                setOrbState('listening');
                updateStatus('Listening...', true);
                // Resume speech recognition after agent finishes speaking
                if (isInCall && recognition) {{
                    try {{ recognition.start(); }} catch(e) {{}}
                }}
                return;
            }}
            isPlayingAudio = true;
            isAgentSpeaking = true;
            setOrbState('speaking');
            updateStatus('Speaking...', true);
            
            // Pause speech recognition while agent speaks
            if (recognition) {{
                try {{ recognition.stop(); }} catch(e) {{}}
            }}
            
            const audioData = audioQueue.shift();
            try {{
                const audioBlob = new Blob([Uint8Array.from(atob(audioData), c => c.charCodeAt(0))], {{ type: 'audio/mp3' }});
                audioElement.src = URL.createObjectURL(audioBlob);
                audioElement.play().catch(err => {{ console.error('Audio play error:', err); playNextAudio(); }});
            }} catch(e) {{
                console.error('Audio decode error:', e);
                playNextAudio();
            }}
        }}
        
        audioElement.onended = () => playNextAudio();
        
        function initSpeechRecognition() {{
            recognition = new SpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = 'en-US';
            
            recognition.onresult = (event) => {{
                if (isAgentSpeaking) return; // Ignore while agent is speaking
                
                let finalTranscript = '';
                let interimTranscript = '';
                
                for (let i = event.resultIndex; i < event.results.length; i++) {{
                    const transcript = event.results[i][0].transcript;
                    if (event.results[i].isFinal) {{
                        finalTranscript += transcript;
                    }} else {{
                        interimTranscript += transcript;
                    }}
                }}
                
                if (interimTranscript) {{
                    addTranscript(interimTranscript, 'user', true);
                }}
                
                if (finalTranscript) {{
                    addTranscript(finalTranscript, 'user', false);
                    // Send to server
                    if (ws && ws.readyState === WebSocket.OPEN) {{
                        ws.send(JSON.stringify({{ type: 'text', text: finalTranscript }}));
                    }}
                }}
            }};
            
            recognition.onerror = (event) => {{
                console.error('Speech recognition error:', event.error);
                if (event.error === 'not-allowed') {{
                    errorMsg.textContent = 'Microphone access denied. Please allow microphone access.';
                }}
            }};
            
            recognition.onend = () => {{
                // Restart if still in call and not agent speaking
                if (isInCall && !isAgentSpeaking) {{
                    try {{ recognition.start(); }} catch(e) {{}}
                }}
            }};
        }}
        
        function connect() {{
            ws = new WebSocket(WS_URL);
            
            ws.onopen = () => {{
                console.log('WebSocket connected');
                startBtn.disabled = false;
            }};
            
            ws.onmessage = (event) => {{
                const msg = JSON.parse(event.data);
                switch(msg.type) {{
                    case 'status':
                        if (msg.status === 'ready') startBtn.disabled = false;
                        break;
                    case 'audio':
                        playAudio(msg.data);
                        break;
                    case 'transcript':
                        if (msg.is_final && msg.speaker === 'bot') {{
                            addTranscript(msg.text, 'bot', false);
                        }}
                        break;
                    case 'error':
                        errorMsg.textContent = 'Error: ' + msg.message;
                        break;
                }}
            }};
            
            ws.onerror = () => {{
                errorMsg.textContent = 'Connection error';
                startBtn.disabled = true;
            }};
            
            ws.onclose = () => {{
                if (isInCall) endCall();
                setTimeout(connect, 3000);
            }};
        }}
        
        function startCall() {{
            if (!SpeechRecognition) return;
            
            isInCall = true;
            startBtn.disabled = true;
            endBtn.disabled = false;
            errorMsg.textContent = '';
            
            // Clear transcript box
            transcriptBox.innerHTML = '';
            
            // Start timer
            startTimer();
            
            // Initialize speech recognition
            initSpeechRecognition();
            
            // Tell server to start
            if (ws && ws.readyState === WebSocket.OPEN) {{
                ws.send(JSON.stringify({{ type: 'start' }}));
            }}
            
            // Start orb animation
            setOrbState('listening');
            updateStatus('Connecting...', true);
        }}
        
        function endCall() {{
            isInCall = false;
            isAgentSpeaking = false;
            startBtn.disabled = false;
            endBtn.disabled = true;
            
            // Stop recognition
            if (recognition) {{
                try {{ recognition.stop(); }} catch(e) {{}}
                recognition = null;
            }}
            
            // Stop audio
            audioElement.pause();
            audioQueue = [];
            isPlayingAudio = false;
            
            // Stop timer
            stopTimer();
            
            // Update UI
            setOrbState('idle');
            updateStatus('Call ended');
            
            // Tell server
            if (ws && ws.readyState === WebSocket.OPEN) {{
                ws.send(JSON.stringify({{ type: 'stop' }}));
            }}
        }}
        
        startBtn.onclick = startCall;
        endBtn.onclick = endCall;
        
        // Keep connection alive
        setInterval(() => {{
            if (ws && ws.readyState === WebSocket.OPEN) {{
                ws.send(JSON.stringify({{ type: 'ping' }}));
            }}
        }}, 30000);
        
        // ========== SETTINGS PANEL ==========
        const voiceSelect = document.getElementById('voiceSelect');
        const speedSlider = document.getElementById('speedSlider');
        const pitchSlider = document.getElementById('pitchSlider');
        const tempSlider = document.getElementById('tempSlider');
        const speedValue = document.getElementById('speedValue');
        const pitchValue = document.getElementById('pitchValue');
        const tempValue = document.getElementById('tempValue');
        const saveBtn = document.getElementById('saveBtn');
        const saveStatus = document.getElementById('saveStatus');
        
        // Update slider value displays
        speedSlider.oninput = () => {{ speedValue.textContent = speedSlider.value + 'x'; }};
        pitchSlider.oninput = () => {{ pitchValue.textContent = pitchSlider.value + 'x'; }};
        tempSlider.oninput = () => {{ tempValue.textContent = parseFloat(tempSlider.value).toFixed(2); }};
        
        // Save settings to server
        saveBtn.onclick = async () => {{
            saveBtn.disabled = true;
            saveBtn.textContent = 'Saving...';
            
            try {{
                const response = await fetch('/media/agent-settings/' + AGENT_ID, {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{
                        voice_model: voiceSelect.value,
                        speed: parseFloat(speedSlider.value),
                        pitch: parseFloat(pitchSlider.value),
                        temperature: parseFloat(tempSlider.value)
                    }})
                }});
                
                if (response.ok) {{
                    saveStatus.textContent = 'Settings saved! Reloading...';
                    saveStatus.style.color = '#34c759';
                    saveStatus.classList.add('show');
                    // Reload page after short delay to apply new voice
                    setTimeout(() => {{ window.location.reload(); }}, 1000);
                    return;
                }} else {{
                    saveStatus.textContent = 'Failed to save';
                    saveStatus.style.color = '#ff3b30';
                }}
            }} catch (e) {{
                saveStatus.textContent = 'Error: ' + e.message;
                saveStatus.style.color = '#ff3b30';
            }}
            
            saveStatus.classList.add('show');
            saveBtn.disabled = false;
            saveBtn.textContent = 'Save Settings';
            
            setTimeout(() => {{ saveStatus.classList.remove('show'); }}, 3000);
        }};
        
        // Reboot server button
        const rebootBtn = document.getElementById('rebootBtn');
        rebootBtn.onclick = async () => {{
            if (!confirm('Reboot the server? The page will reload in a few seconds.')) return;
            
            rebootBtn.disabled = true;
            rebootBtn.textContent = 'Rebooting...';
            saveStatus.textContent = 'Server rebooting...';
            saveStatus.style.color = '#ff9500';
            saveStatus.classList.add('show');
            
            try {{
                await fetch('/media/reboot-server', {{ method: 'POST' }});
            }} catch (e) {{
                // Expected - server will die
            }}
            
            // Wait for server to restart, then reload
            setTimeout(() => {{
                saveStatus.textContent = 'Reconnecting...';
                const checkServer = setInterval(async () => {{
                    try {{
                        const resp = await fetch('/media/agent-settings/' + AGENT_ID);
                        if (resp.ok) {{
                            clearInterval(checkServer);
                            window.location.reload();
                        }}
                    }} catch (e) {{}}
                }}, 1000);
            }}, 2000);
        }};
        
        connect();
    </script>
</body>
</html>
'''
