"""
Simple WebSocket server for xAI Grok Voice calls
Minimal dependencies - just websockets and browser speech recognition
"""

import asyncio
import os
import websockets
import json
import base64
import aiohttp
import edge_tts
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# xAI Grok API - SECURITY: loaded from environment (see sonus_ai/.env.template)
GROK_API_KEY = os.getenv("XAI_API_KEY")
if not GROK_API_KEY:
    raise RuntimeError("Missing required environment variable: XAI_API_KEY")
GROK_API_URL = "https://api.x.ai/v1/chat/completions"

class GrokVoiceSession:
    def __init__(self, websocket):
        self.websocket = websocket
        self.conversation = []
        
    async def get_grok_response(self, user_text):
        """Get response from xAI Grok"""
        self.conversation.append({"role": "user", "content": user_text})
        
        headers = {
            "Authorization": f"Bearer {GROK_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "grok-beta",
            "messages": [
                {"role": "system", "content": "You are Ava, a helpful AI assistant. Be concise and friendly. Keep responses brief for voice interaction."},
                *self.conversation
            ],
            "max_tokens": 100
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(GROK_API_URL, headers=headers, json=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        reply = result["choices"][0]["message"]["content"]
                        self.conversation.append({"role": "assistant", "content": reply})
                        return reply
        except Exception as e:
            logger.error(f"Grok error: {e}")
            return "I'm having trouble connecting."
    
    async def text_to_speech(self, text):
        """Convert to speech using Edge TTS"""
        communicate = edge_tts.Communicate(text, "en-US-AvaNeural")
        audio_data = b""
        
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data += chunk["data"]
        
        return base64.b64encode(audio_data).decode("utf-8")
    
    async def handle_message(self, message):
        msg_type = message.get("type")
        
        if msg_type == "start":
            await self.websocket.send_json({"type": "status", "status": "ready"})
            
        elif msg_type == "text":
            user_text = message.get("text", "")
            
            # Send user transcript
            await self.websocket.send_json({
                "type": "transcript",
                "text": user_text,
                "speaker": "user"
            })
            
            # Get Grok response
            response = await self.get_grok_response(user_text)
            
            # Send bot transcript
            await self.websocket.send_json({
                "type": "transcript",
                "text": response,
                "speaker": "bot"
            })
            
            # Generate and send audio
            audio_base64 = await self.text_to_speech(response)
            await self.websocket.send_json({
                "type": "audio",
                "data": audio_base64
            })

async def handle_connection(websocket):
    logger.info("New connection")
    session = GrokVoiceSession(websocket)
    
    try:
        async for message in websocket:
            data = json.loads(message)
            await session.handle_message(data)
    except websockets.exceptions.ConnectionClosed:
        logger.info("Connection closed")

async def main():
    logger.info("Starting xAI Grok Voice server on ws://0.0.0.0:8766")
    async with websockets.serve(handle_connection, "0.0.0.0", 8766):
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
