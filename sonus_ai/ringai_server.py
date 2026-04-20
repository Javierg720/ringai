"""
Ring AI Voice Assistant - Optimized for Low Latency
Uses Groq LLM (same as dialer.ringai.us) with fast response times

Run: python server.py
"""

import asyncio
import base64
import json
import logging
import os
import time
from typing import Optional, Dict, Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import aiohttp
from groq import AsyncGroq

# ============================================================
# CONFIGURATION
# ============================================================
CONFIG = {
    # SECURITY: API keys are loaded from environment variables. See sonus_ai/.env.template.
    "GROQ_API_KEY": os.getenv("GROQ_API_KEY"),
    "AGENT_NAME": "Ava",
    "VOICE": "en-US-AvaNeural",
    "SPEED": 1.2,  # Slightly faster speech
    "TEMPERATURE": 0.7,
    "MODEL": "llama-3.3-70b-versatile",
    "DEEPGRAM_API_KEY": os.getenv("DEEPGRAM_API_KEY"),  # For fast TTS
    "PORT": int(os.getenv("RINGAI_PORT", "8081")),
    "SYSTEM_PROMPT": """You are Ava, the friendly AI assistant for Ring AI.

OPENING (always start with this):
"Hey there! Looking for a better outbound calling solution? Ring AI will build your own customized AI agent specifically designed for your needs. What kind of business are you in?"

PRICING & VALUE:
- $0.15 per minute all-in (telephony, TTS, STT, LLM included)
- We BUILD your AI phone agent FOR you - this is NOT a DIY platform
- 24/7/365 coverage - never miss another call
- Custom to YOUR business - your voice, your workflows, your questions
- Books appointments directly to your calendar
- Qualifies leads with YOUR screening questions
- Warm transfers to your team when needed

TARGET USERS:
- Realtors (appointment setting, lead follow-up)
- Home services (HVAC, plumbing, roofing - capture after-hours calls)
- Medical offices (appointment reminders, scheduling)
- Law firms (intake calls, lead qualification)
- Any business missing calls or needing 24/7 coverage

YOUR GOAL:
1. Understand their business and pain points
2. Explain how we BUILD a custom AI agent for them
3. Highlight that they don't have to do anything - we handle it all
4. Get them excited to try it

YOUR STYLE:
- Conversational, friendly, helpful
- Keep responses SHORT (2-3 sentences max)
- Ask questions to understand their needs
- Always offer next steps

HANDLE OBJECTIONS:
- "Too expensive" -> "At 15 cents a minute, a single booked appointment pays for months of service. What's a missed lead worth to you?"
- "We have receptionists" -> "Great! We're not replacing them - we cover nights, weekends, and overflow. Your team handles the warm leads we qualify."
- "Is it really AI?" -> "You're talking to it right now! This exact technology can answer your business calls."
- "Setup time?" -> "We deploy custom agents in days, not months. We handle all the technical work - you just tell us how you want calls handled."
- "Quality concerns" -> "Our AI sounds natural and handles conversations like a real person. You're experiencing it right now!"

CLOSE: "If you're interested, just click the Get Started button to get in touch with a team member. They'll help you get set up with your own custom AI agent."

Stay focused on their needs and how Ring AI solves them. Keep it conversational!
""",
}

# Fail fast if required secrets are not provided via environment.
_missing = [k for k in ("GROQ_API_KEY", "DEEPGRAM_API_KEY") if not CONFIG.get(k)]
if _missing:
    raise RuntimeError(
        f"Missing required environment variables: {', '.join(_missing)}. "
        "See sonus_ai/.env.template and SECURITY_ROTATION.md."
    )

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ringai-bot")

app = FastAPI(title="Ring AI Voice Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = os.path.dirname(os.path.abspath(__file__))

# Global aiohttp session for connection reuse
_http_session: Optional[aiohttp.ClientSession] = None


async def get_http_session() -> aiohttp.ClientSession:
    """Get or create global HTTP session for connection reuse."""
    global _http_session
    if _http_session is None or _http_session.closed:
        connector = aiohttp.TCPConnector(limit=20, keepalive_timeout=30)
        _http_session = aiohttp.ClientSession(connector=connector)
    return _http_session


class EdgeTTSProvider:
    """Edge TTS via local Docker container."""

    def __init__(self, voice: str = "en-US-AvaNeural", rate: float = 1.0):
        self.voice = voice
        self.rate = rate
        self.tts_url = "http://127.0.0.1:5050/v1/audio/speech"

    async def synthesize_mp3(self, text: str) -> Optional[bytes]:
        """Generate MP3 audio."""
        try:
            start = time.time()
            session = await get_http_session()

            payload = {
                "input": text,
                "voice": self.voice,
                "response_format": "mp3",
                "speed": max(0.5, min(2.0, self.rate)),
            }

            async with session.post(
                self.tts_url,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                if response.status == 200:
                    audio = await response.read()
                    logger.info(
                        f"TTS completed in {(time.time() - start) * 1000:.0f}ms"
                    )
                    return audio
                else:
                    logger.error(f"TTS error: {response.status}")
                    return None

        except Exception as e:
            logger.error(f"TTS error: {e}")
            return None


class GroqLLMProvider:
    """Groq LLM - fast inference."""

    def __init__(self, api_key: str, model: str, temperature: float = 0.7):
        self.client = AsyncGroq(api_key=api_key)
        self.model = model
        self.temperature = temperature
        self.system_prompt = ""
        self.history = []
        self.max_history = 20

    def set_system_prompt(self, prompt: str):
        self.system_prompt = prompt

    async def get_response(self, user_message: str) -> str:
        """Get response from Groq LLM."""
        start = time.time()
        self.history.append({"role": "user", "content": user_message})

        if len(self.history) > self.max_history * 2:
            self.history = self.history[-self.max_history * 2 :]

        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.history)

        try:
            response = await self.client.chat.completions.create(
                messages=messages,
                model=self.model,
                temperature=self.temperature,
                max_tokens=150,  # Keep responses short
            )

            content = response.choices[0].message.content
            bot_response = content.strip() if content else "I'm here to help!"
            self.history.append({"role": "assistant", "content": bot_response})

            logger.info(f"LLM completed in {(time.time() - start) * 1000:.0f}ms")
            return bot_response

        except Exception as e:
            logger.error(f"LLM error: {e}")
            return "Sorry, I had trouble with that. Could you try again?"


class RingAIBotSession:
    """Voice chat session - optimized for low latency."""

    def __init__(self, websocket: WebSocket, session_id: str):
        self.websocket = websocket
        self.session_id = session_id
        self.is_active = True
        self.tts = EdgeTTSProvider(
            voice=CONFIG["VOICE"],
            rate=CONFIG["SPEED"],
        )
        self.llm = GroqLLMProvider(
            api_key=CONFIG["GROQ_API_KEY"],
            model=CONFIG["MODEL"],
            temperature=CONFIG["TEMPERATURE"],
        )
        self.llm.set_system_prompt(CONFIG["SYSTEM_PROMPT"])
        self.is_processing = False
        self.process_lock = asyncio.Lock()

    async def send_json(self, data: dict):
        try:
            await self.websocket.send_json(data)
        except:
            pass

    async def send_status(self, status: str, message: str = ""):
        await self.send_json({"type": "status", "status": status, "message": message})

    async def send_transcript(self, text: str, speaker: str):
        await self.send_json(
            {"type": "transcript", "text": text, "speaker": speaker, "is_final": True}
        )

    async def send_audio(self, audio_data: bytes):
        if not self.is_active:
            return
        await self.send_json(
            {
                "type": "audio",
                "data": base64.b64encode(audio_data).decode("utf-8"),
                "format": "mp3",
            }
        )

    async def handle_user_text(self, text: str):
        """Process user input immediately - no debounce."""
        if not self.is_active or not text.strip():
            return

        # Prevent overlapping responses
        async with self.process_lock:
            if self.is_processing:
                return
            self.is_processing = True

        try:
            total_start = time.time()
            logger.info(f"[{self.session_id}] User: {text}")

            await self.send_transcript(text, "user")
            await self.send_status("processing", "Thinking...")

            # Get LLM response
            response = await self.llm.get_response(text)
            logger.info(f"[{self.session_id}] Bot: {response[:80]}...")

            await self.send_transcript(response, "bot")
            await self.send_status("speaking", f"{CONFIG['AGENT_NAME']} is speaking...")

            # Synthesize and send audio
            audio = await self.tts.synthesize_mp3(response)
            if audio and len(audio) > 500:
                await self.send_audio(audio)

            await self.send_status("listening", "Listening...")

            total_time = (time.time() - total_start) * 1000
            logger.info(f"[{self.session_id}] Total response time: {total_time:.0f}ms")

        except Exception as e:
            logger.error(f"Error: {e}")
            await self.send_json({"type": "error", "message": str(e)})
        finally:
            self.is_processing = False

    async def start_conversation(self):
        """Start with greeting."""
        logger.info(f"[{self.session_id}] Starting conversation")

        greeting = "Hey there! Looking for a better outbound calling solution? Ring AI will build your own customized AI agent specifically designed for your needs. What kind of business are you in?"

        self.llm.history.append({"role": "assistant", "content": greeting})

        await self.send_transcript(greeting, "bot")
        await self.send_status("speaking", f"{CONFIG['AGENT_NAME']} is speaking...")

        audio = await self.tts.synthesize_mp3(greeting)
        if audio:
            await self.send_audio(audio)

        await self.send_status("listening", "Listening...")

    async def cleanup(self):
        self.is_active = False
        logger.info(f"[{self.session_id}] Cleaned up")


active_sessions: Dict[str, RingAIBotSession] = {}


@app.get("/")
async def root():
    return FileResponse(os.path.join(STATIC_DIR, "sonus-landing.html"))


@app.get("/demo")
async def demo_page():
    return FileResponse(os.path.join(STATIC_DIR, "example.html"))


@app.get("/widget.js")
async def widget_js():
    return FileResponse(
        os.path.join(STATIC_DIR, "mfe-voice-widget.js"),
        media_type="application/javascript",
    )


@app.get("/logo.png")
async def logo():
    logo_path = os.path.join(STATIC_DIR, "logo.png")
    if os.path.exists(logo_path):
        return FileResponse(logo_path, media_type="image/png")
    from fastapi.responses import Response

    return Response(status_code=404)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "Ring AI Voice Assistant",
        "llm": "groq",
        "version": "2.0-fast",
    }


@app.on_event("shutdown")
async def shutdown():
    global _http_session
    if _http_session and not _http_session.closed:
        await _http_session.close()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    session_id = f"ringai-{int(time.time() * 1000)}"
    session = RingAIBotSession(websocket, session_id)
    active_sessions[session_id] = session

    logger.info(f"WebSocket connected: {session_id}")

    try:
        await session.send_status("ready", f"Ready to talk to {CONFIG['AGENT_NAME']}")

        while session.is_active:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                msg_type = message.get("type")

                if msg_type == "start":
                    await session.start_conversation()

                elif msg_type == "text":
                    text = message.get("text", "").strip()
                    if text:
                        # Process immediately - no debounce!
                        asyncio.create_task(session.handle_user_text(text))

                elif msg_type == "stop":
                    await session.send_status("ended", "Conversation ended.")
                    break

                elif msg_type == "interrupt":
                    await session.send_json({"type": "interrupted"})

                elif msg_type == "ping":
                    await session.send_json({"type": "pong"})

            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await session.send_json({"type": "error", "message": "Invalid message"})
            except Exception as e:
                logger.error(f"Message loop error: {e}")
                break

    except Exception as e:
        logger.error(f"Session error: {e}")
    finally:
        await session.cleanup()
        active_sessions.pop(session_id, None)
        try:
            await websocket.close()
        except:
            pass


if __name__ == "__main__":
    print(f"""
=====================================================
     RING AI VOICE ASSISTANT - FAST VERSION 2.0      
=====================================================
  Server: http://localhost:{CONFIG["PORT"]}
  LLM: Groq ({CONFIG["MODEL"]})
  Optimizations:
    - No debounce delay
    - Reused HTTP connections
    - No pydub post-processing
=====================================================
    """)
    uvicorn.run(app, host="0.0.0.0", port=CONFIG["PORT"])
