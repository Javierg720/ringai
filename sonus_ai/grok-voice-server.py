#!/usr/bin/env python3
"""
Simple WebSocket server that bridges the original interface to Grok's voice.
Keeps EVERYTHING the same, just swaps the voice backend.
"""

import asyncio
import os
import websockets
import json
import base64
import aiohttp
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Grok Configuration - SECURITY: loaded from environment (see sonus_ai/.env.template)
GROK_API_KEY = os.getenv("XAI_API_KEY")
if not GROK_API_KEY:
    raise RuntimeError("Missing required environment variable: XAI_API_KEY")
GROK_API_URL = "https://api.x.ai/v1/chat/completions"

# Edge TTS for voice (keeping the same TTS system)
import edge_tts


class GrokVoiceBridge:
    def __init__(self):
        self.conversation_history = [
            {
                "role": "system",
                "content": "You are Ava, a helpful AI assistant. Be concise, friendly, and natural in conversation. Keep responses brief for voice interaction.",
            }
        ]
        self.tts_voice = "en-US-AriaNeural"  # Natural female voice

    async def get_grok_response(self, user_text):
        """Get response from Grok API"""
        self.conversation_history.append({"role": "user", "content": user_text})

        async with aiohttp.ClientSession() as session:
            headers = {
                "Authorization": f"Bearer {GROK_API_KEY}",
                "Content-Type": "application/json",
            }

            data = {
                "model": "grok-3",
                "messages": self.conversation_history,
                "temperature": 0.7,
                "max_tokens": 150,
                "stream": False,
            }

            try:
                async with session.post(
                    GROK_API_URL, headers=headers, json=data
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        assistant_message = result["choices"][0]["message"]["content"]
                        self.conversation_history.append(
                            {"role": "assistant", "content": assistant_message}
                        )
                        return assistant_message
                    else:
                        logger.error(f"Grok API error: {response.status}")
                        return "I'm having trouble connecting right now."
            except Exception as e:
                logger.error(f"Error calling Grok: {e}")
                return "Sorry, I'm having technical difficulties."

    async def text_to_speech(self, text):
        """Convert text to speech using Edge TTS (same as original)"""
        communicate = edge_tts.Communicate(text, self.tts_voice)
        audio_data = b""

        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data += chunk["data"]

        # Convert to base64 for WebSocket transport (same as original)
        return base64.b64encode(audio_data).decode("utf-8")

    async def handle_websocket(self, websocket, path):
        """Handle WebSocket connection from the original interface"""
        logger.info(f"New connection from {websocket.remote_address}")

        try:
            async for message in websocket:
                data = json.loads(message)
                msg_type = data.get("type")

                if msg_type == "start":
                    logger.info("Call started")
                    await websocket.send(
                        json.dumps({"type": "status", "message": "Connected"})
                    )

                elif msg_type == "text":
                    user_text = data.get("text", "")
                    logger.info(f"User: {user_text}")

                    # Send transcript back
                    await websocket.send(
                        json.dumps(
                            {
                                "type": "transcript",
                                "text": user_text,
                                "speaker": "user",
                                "is_final": True,
                            }
                        )
                    )

                    # Get Grok's response
                    response_text = await self.get_grok_response(user_text)
                    logger.info(f"Grok: {response_text}")

                    # Send Grok's transcript
                    await websocket.send(
                        json.dumps(
                            {
                                "type": "transcript",
                                "text": response_text,
                                "speaker": "bot",
                                "is_final": True,
                            }
                        )
                    )

                    # Convert to speech and send audio
                    audio_base64 = await self.text_to_speech(response_text)
                    await websocket.send(
                        json.dumps({"type": "audio", "data": audio_base64})
                    )

                elif msg_type == "stop":
                    logger.info("Call ended")
                    # Reset conversation
                    self.conversation_history = [
                        {
                            "role": "system",
                            "content": "You are Ava, a helpful AI assistant. Be concise, friendly, and natural in conversation. Keep responses brief for voice interaction.",
                        }
                    ]

                elif msg_type == "ping":
                    await websocket.send(json.dumps({"type": "pong"}))

                elif msg_type == "interrupt":
                    logger.info("Interrupt received")
                    # Could stop TTS here if needed

        except websockets.exceptions.ConnectionClosed:
            logger.info("Connection closed")
        except Exception as e:
            logger.error(f"Error: {e}")


async def main():
    bridge = GrokVoiceBridge()

    # Start WebSocket server on port 8765 (or whatever the original used)
    logger.info("Starting Grok Voice Bridge on ws://localhost:8765")
    async with websockets.serve(bridge.handle_websocket, "0.0.0.0", 8765):
        await asyncio.Future()  # Run forever


if __name__ == "__main__":
    print("🎤 Grok Voice Bridge Starting...")
    print("📡 WebSocket server on ws://localhost:8765")
    print("🤖 Using Grok-3 model for responses")
    print("🔊 Using Edge TTS for voice synthesis")
    asyncio.run(main())
