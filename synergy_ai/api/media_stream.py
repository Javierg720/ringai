"""
WebSocket handler for SignalWire media stream.

Bridges SignalWire audio to the Bot class by handling:
- WebSocket connections for real-time audio streaming
- Audio format conversion (mulaw <-> linear16 PCM)
- Bot lifecycle management per call
"""

import asyncio
import audioop
import base64
import json
import logging
import os
from typing import Dict, Optional

import numpy as np
from scipy.signal import resample_poly

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.websockets import WebSocketState

from core.bot import Bot, create_bot
from utils.config import get_config

# Configure logging
logger = logging.getLogger(__name__)

# Router for media stream endpoints
router = APIRouter()

# Active calls dictionary: call_sid -> Bot instance
active_calls: Dict[str, Bot] = {}


class MediaStreamHandler:
    """Handles a single SignalWire media stream connection."""

    def __init__(self, websocket: WebSocket, call_sid: str, agent_id: str = None, lead_name: str = None, call_type: str = "human", to_number: str = None):
        self.websocket = websocket
        self.call_sid = call_sid
        self.agent_id = agent_id
        self.lead_name = lead_name
        self.call_type = call_type  # "human" or "voicemail" - controls if SMS can be sent
        self.to_number = to_number  # Destination phone number for SMS
        self.bot: Optional[Bot] = None
        self.stream_sid: Optional[str] = None
        self.is_active = False
        self.keepalive_task: Optional[asyncio.Task] = None

    async def send_keepalive(self):
        """Send empty media packet every 3s to prevent SignalWire timeout."""
        while self.is_active:
            await asyncio.sleep(3)
            try:
                if self.websocket.client_state == WebSocketState.CONNECTED and self.stream_sid:
                    await self.websocket.send_text(json.dumps({
                        "event": "media",
                        "streamSid": self.stream_sid,
                        "media": {"payload": ""}
                    }))
            except Exception:
                break

    async def handle_start_event(self, message: dict):
        """
        Handle 'start' event from SignalWire.

        Initializes the stream and creates a Bot instance with agent's prompt.
        """
        start_data = message.get("start", {})
        self.stream_sid = start_data.get("streamSid")
        media_format = start_data.get("mediaFormat", {})

        logger.info(
            f"Stream started for call {self.call_sid}: "
            f"streamSid={self.stream_sid}, "
            f"encoding={media_format.get('encoding')}, "
            f"sampleRate={media_format.get('sampleRate')}, "
            f"channels={media_format.get('channels')}, "
            f"agent_id={self.agent_id}"
        )

        # Load agent's prompt if agent_id is provided
        system_prompt = None
        if self.agent_id:
            try:
                from utils.storage import get_db
                db = get_db()
                agent = db.get_agent(self.agent_id)
                if agent and agent.get('prompt'):
                    system_prompt = agent['prompt']
                    # Replace variables in prompt
                    if self.lead_name:
                        system_prompt = system_prompt.replace('{{first_name}}', self.lead_name)
                        system_prompt = system_prompt.replace('{{lead_name}}', self.lead_name)
                    logger.info(f"Loaded prompt from agent {agent.get('name', self.agent_id)}")
                else:
                    logger.warning(f"Agent {self.agent_id} not found or has no prompt")
            except Exception as e:
                logger.error(f"Failed to load agent {self.agent_id}: {e}")

        # Create Bot instance for this call
        try:
            config = get_config()
            self.bot = await create_bot(
                bot_id=self.call_sid,
                groq_api_key=config.GROQ_API_KEY,
                deepgram_api_key=config.DEEPGRAM_API_KEY,
                piper_model_path=config.PIPER_MODEL_PATH,
                system_prompt=system_prompt,  # Pass the agent's prompt
            )
            # Set the audio output callback after creation
            self.bot.on_audio_output = self._sync_audio_output
            # Set call_type so bot knows if it can send SMS (only on human calls)
            self.bot.call_type = self.call_type
            # Set caller phone number for SMS
            self.bot.caller_phone_number = self.to_number
            active_calls[self.call_sid] = self.bot
            self.is_active = True
            logger.info(f"Bot created for call {self.call_sid} with custom prompt: {bool(system_prompt)}, call_type={self.call_type}")

            # Start keep-alive task to prevent SignalWire timeout
            self.keepalive_task = asyncio.create_task(self.send_keepalive())

            # Start the bot (STT + initial greeting)
            await self.bot.on_call_connected()
            logger.info(f"Bot connected and started for call {self.call_sid}")
        except Exception as e:
            logger.error(f"Failed to create bot for call {self.call_sid}: {e}")
            raise

    async def handle_media_event(self, message: dict):
        """
        Handle 'media' event from SignalWire.

        Converts mulaw 8kHz audio to linear16 16kHz PCM for optimal STT quality.
        """
        if not self.bot or not self.is_active:
            logger.warning(f"Received media but bot not ready for call {self.call_sid}")
            return

        media_data = message.get("media", {})
        payload = media_data.get("payload")

        if not payload:
            return  # Empty payloads are normal, don't log warning

        try:
            # Decode base64 mulaw audio
            mulaw_bytes = base64.b64decode(payload)

            # Convert mulaw 8kHz to linear16 8kHz
            linear_audio = audioop.ulaw2lin(mulaw_bytes, 2)  # 2 = 16-bit width

            # Resample 8kHz → 16kHz for better Deepgram STT quality
            # This eliminates static caused by feeding low sample rate to Nova-2
            audio_np = np.frombuffer(linear_audio, dtype=np.int16)
            resampled = resample_poly(audio_np, 2, 1)  # 2x upsample: 8kHz → 16kHz
            resampled_bytes = resampled.astype(np.int16).tobytes()

            # Feed resampled audio to Bot (now clean 16kHz linear16)
            await self.bot.feed_audio(resampled_bytes)

        except Exception as e:
            logger.error(f"Error processing media for call {self.call_sid}: {e}")

    async def handle_stop_event(self, message: dict):
        """
        Handle 'stop' event from SignalWire.

        Cleans up the Bot instance and stream.
        """
        logger.info(f"Stream stopped for call {self.call_sid}")
        self.is_active = False
        await self.cleanup()

    def _sync_audio_output(self, pcm_chunk: bytes):
        """Sync wrapper to schedule async audio output."""
        asyncio.create_task(self.on_bot_audio_output(pcm_chunk))

    async def on_bot_audio_output(self, pcm_chunk: bytes):
        """
        Callback for Bot audio output.

        Converts linear16 PCM to mulaw and sends to SignalWire.

        Args:
            pcm_chunk: Linear16 PCM audio bytes (16-bit signed)
        """
        if self.websocket.client_state != WebSocketState.CONNECTED:
            logger.warning(f"WebSocket not connected for call {self.call_sid}")
            return

        try:
            # Convert linear16 PCM to mulaw
            mulaw_bytes = audioop.lin2ulaw(pcm_chunk, 2)  # 2 = 16-bit width

            # Encode to base64
            payload = base64.b64encode(mulaw_bytes).decode('utf-8')

            # Create SignalWire media message
            media_message = {
                "event": "media",
                "streamSid": self.stream_sid,
                "media": {
                    "payload": payload
                }
            }

            # Send to SignalWire
            await self.websocket.send_text(json.dumps(media_message))

        except Exception as e:
            logger.error(f"Error sending audio output for call {self.call_sid}: {e}")

    async def cleanup(self):
        """Clean up Bot instance and remove from active calls."""
        self.is_active = False  # Stop keepalive loop

        # Cancel keepalive task
        if self.keepalive_task:
            self.keepalive_task.cancel()
            try:
                await self.keepalive_task
            except asyncio.CancelledError:
                pass
            self.keepalive_task = None

        if self.bot:
            try:
                await self.bot.end_call("stream_closed")
                logger.info(f"Bot cleaned up for call {self.call_sid}")
            except Exception as e:
                logger.error(f"Error cleaning up bot for call {self.call_sid}: {e}")
            finally:
                self.bot = None

        # Remove from active calls
        if self.call_sid in active_calls:
            del active_calls[self.call_sid]
            logger.info(f"Removed call {self.call_sid} from active calls")

    async def process_message(self, message: dict):
        """
        Process incoming SignalWire message.

        Routes to appropriate handler based on event type.
        """
        event = message.get("event")

        if event == "start":
            await self.handle_start_event(message)
        elif event == "media":
            await self.handle_media_event(message)
        elif event == "stop":
            await self.handle_stop_event(message)
        else:
            logger.warning(f"Unknown event type: {event} for call {self.call_sid}")


@router.websocket("/stream/{call_sid}")
async def media_stream_endpoint(websocket: WebSocket, call_sid: str, agent_id: str = None, lead_name: str = None, call_type: str = "human", to_number: str = None):
    """
    WebSocket endpoint for SignalWire media stream.

    Args:
        websocket: FastAPI WebSocket connection
        call_sid: Unique call identifier from SignalWire
        agent_id: Optional agent ID for custom prompt
        lead_name: Optional lead name for prompt variables
        call_type: "human" or "voicemail" - controls if SMS links can be sent
        to_number: Destination phone number for SMS
    """
    await websocket.accept()
    logger.info(f"WebSocket connection accepted for call {call_sid}, agent_id={agent_id}, lead_name={lead_name}, call_type={call_type}, to_number={to_number}")

    handler = MediaStreamHandler(websocket, call_sid, agent_id=agent_id, lead_name=lead_name, call_type=call_type, to_number=to_number)

    try:
        while True:
            # Receive message from SignalWire
            try:
                data = await websocket.receive_text()
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected for call {call_sid}")
                break

            # Parse JSON message
            try:
                message = json.loads(data)
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON received for call {call_sid}: {e}")
                continue

            # Process message
            try:
                await handler.process_message(message)
            except Exception as e:
                logger.error(f"Error processing message for call {call_sid}: {e}")
                # Continue processing other messages

    except Exception as e:
        logger.error(f"Unexpected error in media stream for call {call_sid}: {e}")

    finally:
        # Cleanup on disconnect
        await handler.cleanup()

        # Close WebSocket if still open
        if websocket.client_state == WebSocketState.CONNECTED:
            try:
                await websocket.close()
            except Exception as e:
                logger.error(f"Error closing WebSocket for call {call_sid}: {e}")

        logger.info(f"WebSocket connection closed for call {call_sid}")


def get_active_call_count() -> int:
    """Get the number of currently active calls."""
    return len(active_calls)


def get_active_calls() -> Dict[str, Bot]:
    """Get dictionary of active calls."""
    return active_calls.copy()
