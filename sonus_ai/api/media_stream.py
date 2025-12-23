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
import time
from typing import Dict, Optional, Tuple

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.websockets import WebSocketState

# Use new modular VoiceBot
from core.voice_bot import VoiceBot, create_voice_bot, BotState
from utils.config import get_config

# Configure logging
logger = logging.getLogger(__name__)

# Router for media stream endpoints
router = APIRouter()


class MaxCallsExceededError(Exception):
    """Raised when attempting to add a call beyond the maximum limit."""

    pass


class ActiveCallsManager:
    """
    Thread-safe manager for active calls with capacity limits and TTL cleanup.

    Provides:
    - asyncio.Lock for all operations (coroutine-safe)
    - Maximum concurrent calls limit to prevent memory exhaustion
    - TTL-based cleanup for zombie calls
    - Capacity warnings when approaching limits
    """

    DEFAULT_MAX_CALLS = 200
    DEFAULT_TTL_SECONDS = 3600  # 1 hour max call duration
    WARNING_THRESHOLD = 0.8  # Warn at 80% capacity

    def __init__(
        self, max_calls: int = DEFAULT_MAX_CALLS, ttl_seconds: int = DEFAULT_TTL_SECONDS
    ):
        self._calls: Dict[
            str, Tuple[VoiceBot, float]
        ] = {}  # call_sid -> (VoiceBot, start_time)
        self._lock = asyncio.Lock()
        self._max_calls = max_calls
        self._ttl_seconds = ttl_seconds
        self._warned_capacity = False

    async def add(self, call_sid: str, bot: VoiceBot) -> None:
        """
        Add a call to the active calls registry.

        Args:
            call_sid: Unique call identifier
            bot: VoiceBot instance for the call

        Raises:
            MaxCallsExceededError: If max concurrent calls limit reached
        """
        async with self._lock:
            # Check capacity before adding
            current_count = len(self._calls)

            if current_count >= self._max_calls:
                logger.error(
                    f"Max concurrent calls limit reached ({self._max_calls}). "
                    f"Rejecting call {call_sid}"
                )
                raise MaxCallsExceededError(
                    f"Maximum concurrent calls ({self._max_calls}) exceeded"
                )

            # Warn if approaching capacity
            capacity_ratio = (current_count + 1) / self._max_calls
            if capacity_ratio >= self.WARNING_THRESHOLD and not self._warned_capacity:
                logger.warning(
                    f"Approaching max call capacity: {current_count + 1}/{self._max_calls} "
                    f"({capacity_ratio:.0%})"
                )
                self._warned_capacity = True
            elif capacity_ratio < self.WARNING_THRESHOLD:
                self._warned_capacity = False

            # Add the call with timestamp
            self._calls[call_sid] = (bot, time.time())
            logger.info(
                f"Added call {call_sid} to active calls. "
                f"Current count: {len(self._calls)}/{self._max_calls}"
            )

    async def remove(self, call_sid: str) -> Optional[VoiceBot]:
        """
        Remove a call from active calls registry.

        This is safe to call even if the call doesn't exist.

        Args:
            call_sid: Unique call identifier

        Returns:
            The removed VoiceBot instance, or None if not found
        """
        async with self._lock:
            entry = self._calls.pop(call_sid, None)
            if entry:
                bot, start_time = entry
                duration = time.time() - start_time
                logger.info(
                    f"Removed call {call_sid} from active calls. "
                    f"Duration: {duration:.1f}s. "
                    f"Remaining: {len(self._calls)}/{self._max_calls}"
                )
                return bot
            else:
                logger.debug(
                    f"Call {call_sid} not found in active calls (already removed)"
                )
                return None

    async def get(self, call_sid: str) -> Optional[VoiceBot]:
        """
        Get a VoiceBot by call_sid without removing it.

        Args:
            call_sid: Unique call identifier

        Returns:
            VoiceBot instance or None if not found
        """
        async with self._lock:
            entry = self._calls.get(call_sid)
            return entry[0] if entry else None

    async def count(self) -> int:
        """Get the current number of active calls."""
        async with self._lock:
            return len(self._calls)

    def count_sync(self) -> int:
        """Get the current number of active calls (non-async, for compatibility)."""
        return len(self._calls)

    async def get_all(self) -> Dict[str, VoiceBot]:
        """Get a copy of all active calls (without timestamps)."""
        async with self._lock:
            return {sid: entry[0] for sid, entry in self._calls.items()}

    def get_all_sync(self) -> Dict[str, VoiceBot]:
        """Get a copy of all active calls (non-async, for compatibility)."""
        return {sid: entry[0] for sid, entry in self._calls.items()}

    async def cleanup_expired(self) -> int:
        """
        Remove calls that have exceeded the TTL.

        Returns:
            Number of expired calls removed
        """
        # Collect expired calls under lock
        expired = []
        async with self._lock:
            now = time.time()
            expired = [
                (sid, bot)
                for sid, (bot, start_time) in self._calls.items()
                if now - start_time > self._ttl_seconds
            ]

            # Remove from dict while holding lock
            for sid, bot in expired:
                del self._calls[sid]
                logger.warning(
                    f"Removed expired call {sid} (exceeded TTL of {self._ttl_seconds}s)"
                )

        # Stop bots AFTER releasing lock to prevent deadlock
        # (bot.stop() may need to acquire this lock via cleanup callbacks)
        for sid, bot in expired:
            try:
                await bot.stop()
            except Exception as e:
                logger.error(f"Error stopping expired bot {sid}: {e}")

        if expired:
            logger.info(f"Cleaned up {len(expired)} expired calls")

        return len(expired)

    async def contains(self, call_sid: str) -> bool:
        """Check if a call exists in active calls."""
        async with self._lock:
            return call_sid in self._calls

    async def force_cleanup_all(self) -> None:
        """
        Force cleanup all active calls during shutdown.

        Used during graceful shutdown when the timeout is exceeded.
        Stops all bots and clears the active calls dictionary.
        """
        async with self._lock:
            call_count = len(self._calls)
            if call_count == 0:
                return

            logger.warning(f"Force cleanup initiated for {call_count} active call(s)")

            cleanup_tasks = []
            for call_sid, (bot, _) in list(self._calls.items()):
                try:
                    logger.info(f"Force stopping call {call_sid}")
                    cleanup_tasks.append(bot.stop())
                except Exception as e:
                    logger.error(f"Error initiating cleanup for call {call_sid}: {e}")

            # Wait for all cleanup tasks with a short timeout
            if cleanup_tasks:
                try:
                    await asyncio.wait_for(
                        asyncio.gather(*cleanup_tasks, return_exceptions=True),
                        timeout=5.0,
                    )
                except asyncio.TimeoutError:
                    logger.error("Force cleanup timed out after 5 seconds")

            # Clear all remaining calls
            self._calls.clear()
            logger.info("Force cleanup complete - all calls cleared")


# Global thread-safe active calls manager
active_calls_manager = ActiveCallsManager()

# Registry for MediaStreamHandlers (for audio listening)
_stream_handlers: Dict[str, "MediaStreamHandler"] = {}


class MediaStreamHandler:
    """Handles a single SignalWire media stream connection."""

    def __init__(
        self,
        websocket: WebSocket,
        call_sid: str,
        agent_id: str = None,
        lead_name: str = None,
        business_name: str = None,
        call_type: str = "human",
        to_number: str = None,
        lead_id: str = None,
        campaign_id: str = None,
    ):
        self.websocket = websocket
        self.call_sid = call_sid
        self.agent_id = agent_id
        self.lead_name = lead_name
        self.business_name = business_name  # Business/company name for prompt variables
        self.call_type = (
            call_type  # "human" or "voicemail" - controls if SMS can be sent
        )
        self.to_number = to_number  # Destination phone number for SMS
        self.lead_id = lead_id  # For call history
        self.campaign_id = campaign_id  # For call history
        self.call_start_time = None  # Track call duration
        self.bot: Optional[VoiceBot] = None
        self.stream_sid: Optional[str] = None
        self.is_active = False
        self.keepalive_task: Optional[asyncio.Task] = None
        # Track pending audio tasks to prevent GC during execution
        self._pending_audio_tasks: set[asyncio.Task] = set()
        # Track if we successfully added to active_calls_manager
        self._registered_in_manager = False
        # Track consecutive keepalive failures for stale connection detection
        self._keepalive_failures = 0
        # Audio backpressure: max pending audio sends per call (instance-level for scalability)
        self._audio_semaphore = asyncio.Semaphore(10)
        # Audio listeners for live monitoring (WebSocket connections)
        self._audio_listeners: set[WebSocket] = set()

    async def send_clear_event(self):
        """Send a clear event to SignalWire to flush audio buffer immediately.

        This is critical for responsive interrupts - without it, SignalWire
        will continue playing 1-2 seconds of buffered audio after interrupt.
        """
        if self.websocket.client_state == WebSocketState.CONNECTED and self.stream_sid:
            try:
                await self.websocket.send_text(
                    json.dumps({"event": "clear", "streamSid": self.stream_sid})
                )
                logger.info(f"Sent CLEAR event to flush audio for call {self.call_sid}")
            except Exception as e:
                logger.error(f"Failed to send clear event: {e}")

    def add_audio_listener(self, ws: WebSocket):
        """Add a WebSocket listener for live audio monitoring."""
        self._audio_listeners.add(ws)
        logger.info(
            f"Added audio listener for call {self.call_sid}. Total listeners: {len(self._audio_listeners)}"
        )

    def remove_audio_listener(self, ws: WebSocket):
        """Remove a WebSocket listener."""
        self._audio_listeners.discard(ws)
        logger.info(
            f"Removed audio listener for call {self.call_sid}. Total listeners: {len(self._audio_listeners)}"
        )

    async def broadcast_audio_to_listeners(
        self, audio_bytes: bytes, source: str = "caller"
    ):
        """Broadcast audio to all connected listeners.

        Args:
            audio_bytes: Raw mulaw audio bytes
            source: 'caller' or 'agent' to identify audio source
        """
        if not self._audio_listeners:
            return

        # Send as base64 encoded JSON with source info
        message = json.dumps(
            {
                "type": "audio",
                "source": source,
                "payload": base64.b64encode(audio_bytes).decode("utf-8"),
            }
        )

        # Broadcast to all listeners, remove dead connections
        dead_listeners = set()
        sent_count = 0
        for listener in self._audio_listeners:
            try:
                if listener.client_state == WebSocketState.CONNECTED:
                    await listener.send_text(message)
                    sent_count += 1
                else:
                    dead_listeners.add(listener)
            except Exception as e:
                logger.warning(f"Error sending audio to listener: {e}")
                dead_listeners.add(listener)

        # Log occasionally (every ~100 packets to avoid spam)
        if sent_count > 0 and len(audio_bytes) > 0:
            logger.debug(
                f"Broadcast {len(audio_bytes)} bytes ({source}) to {sent_count} listener(s)"
            )

        # Clean up dead listeners
        for listener in dead_listeners:
            self._audio_listeners.discard(listener)

    def _handle_bot_hangup(self):
        """Handle hangup request from bot (when LLM says goodbye)."""
        logger.info(f"Bot requested hangup for call {self.call_sid}")
        asyncio.create_task(self._trigger_hangup())

    async def _trigger_hangup(self):
        """Signal SignalWire to end the call."""
        try:
            from starlette.websockets import WebSocketState

            if self.websocket.client_state == WebSocketState.CONNECTED:
                await self.websocket.send_text(
                    json.dumps({"event": "stop", "streamSid": self.stream_sid})
                )
                logger.info(f"Sent stop event to SignalWire for call {self.call_sid}")
            self.is_active = False
        except Exception as e:
            logger.error(f"Error triggering hangup for {self.call_sid}: {e}")

    def _extract_greeting(
        self,
        prompt: str,
        lead_name: str = "there",
        business_name: str = "your business",
    ) -> Optional[str]:
        """
        Extract initial greeting from agent prompt.

        Looks for patterns like:
        - GREETING: "text here"
        - GREETING (only say once): "text here"
        - GREETING:\n"text here"

        Args:
            prompt: The full system prompt
            lead_name: Lead name for variable replacement
            business_name: Business name for variable replacement

        Returns:
            Extracted greeting text or None
        """
        import re

        # Pattern to match GREETING section with quoted text
        # Search for GREETING: at the start of a line (or near end of prompt)
        patterns = [
            # GREETING: "text" at start of line
            r'^GREETING:\s*["\']([^"\']+)["\']',
            # GREETING: "text" anywhere
            r'GREETING:\s*["\']([^"\']+)["\']',
        ]

        for pattern in patterns:
            # Use MULTILINE to match ^ at start of lines, search all matches and take last one
            matches = list(re.finditer(pattern, prompt, re.IGNORECASE | re.MULTILINE))
            if matches:
                # Take the LAST match (greeting is typically at the end)
                greeting = matches[-1].group(1).strip()
                # Replace any remaining variables
                greeting = greeting.replace("{{first_name}}", lead_name)
                greeting = greeting.replace("{{lead_name}}", lead_name)
                greeting = greeting.replace("{{business_name}}", business_name)
                return greeting

        return None

    async def send_keepalive(self):
        """Send empty media packet every 3s to prevent SignalWire timeout."""
        MAX_KEEPALIVE_FAILURES = 3
        while self.is_active:
            await asyncio.sleep(3)
            try:
                if (
                    self.websocket.client_state == WebSocketState.CONNECTED
                    and self.stream_sid
                ):
                    await self.websocket.send_text(
                        json.dumps(
                            {
                                "event": "media",
                                "streamSid": self.stream_sid,
                                "media": {"payload": ""},
                            }
                        )
                    )
                    # Reset failure counter on success
                    self._keepalive_failures = 0
                else:
                    # Connection not ready, count as failure
                    self._keepalive_failures += 1
                    logger.warning(
                        f"Keepalive failed for {self.call_sid}: connection not ready "
                        f"(failures: {self._keepalive_failures}/{MAX_KEEPALIVE_FAILURES})"
                    )
            except Exception as e:
                self._keepalive_failures += 1
                logger.warning(
                    f"Keepalive exception for {self.call_sid}: {e} "
                    f"(failures: {self._keepalive_failures}/{MAX_KEEPALIVE_FAILURES})"
                )

            # Check for stale connection after too many failures
            if self._keepalive_failures >= MAX_KEEPALIVE_FAILURES:
                logger.error(
                    f"Stale connection detected for {self.call_sid}: "
                    f"{self._keepalive_failures} consecutive keepalive failures, marking inactive"
                )
                self.is_active = False
                break

    async def handle_start_event(self, message: dict):
        """
        Handle 'start' event from SignalWire.

        LATENCY OPTIMIZATION: Runs all initialization in parallel:
        1. DB agent lookup (sync but fast ~5ms)
        2. Bot creation (fast, just object init)
        3. STT connection + greeting TTS synthesis (parallel in bot.start())

        Target: <500ms from WebSocket connect to first audio byte
        """
        import time

        start_time = time.time()
        self.call_start_time = time.time()  # Track for call duration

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

        # Load agent settings if agent_id is provided
        # This is sync but fast (~5ms for SQLite)
        system_prompt = None
        initial_greeting = None
        agent_settings = {}
        edge_voice = "en-US-AvaNeural"  # Default voice

        if self.agent_id:
            try:
                from utils.storage import get_db

                db = get_db()
                agent = db.get_agent(self.agent_id)
                if agent:
                    # Set up variable substitution values
                    lead_name = self.lead_name or "there"
                    # Extract just the first name for {{first_name}} variable
                    first_name = (
                        lead_name.split()[0]
                        if lead_name and lead_name != "there"
                        else "there"
                    )
                    business_name = self.business_name or "your business"

                    # Load prompt
                    if agent.get("prompt"):
                        system_prompt = agent["prompt"]
                        # Replace variables in prompt
                        system_prompt = system_prompt.replace(
                            "{{first_name}}", first_name
                        )
                        system_prompt = system_prompt.replace(
                            "{{lead_name}}", lead_name
                        )
                        system_prompt = system_prompt.replace(
                            "{{business_name}}", business_name
                        )

                        # Extract greeting from prompt if it has a GREETING section
                        initial_greeting = self._extract_greeting(
                            system_prompt, first_name, business_name
                        )
                        if initial_greeting:
                            logger.info(
                                f"Extracted greeting: {initial_greeting[:60]}..."
                            )

                    # Process voicemail message with variable substitution
                    vm_message = agent.get("vm_message")
                    if vm_message:
                        vm_message = vm_message.replace("{{first_name}}", first_name)
                        vm_message = vm_message.replace("{{lead_name}}", lead_name)
                        vm_message = vm_message.replace(
                            "{{business_name}}", business_name
                        )

                    # Load other agent settings
                    agent_settings = {
                        "voice_model": agent.get("voice_model"),
                        "speed": agent.get("speed", 1.0),
                        "pitch": agent.get("pitch", 1.0),
                        "temperature": agent.get("temperature", 0.7),
                        "interrupt_sensitivity": agent.get(
                            "interrupt_sensitivity", 0.5
                        ),
                        "vm_message": vm_message,  # Use variable-substituted vm_message
                        "llm_provider": agent.get("llm_provider", "groq"),
                        "prompt": system_prompt,  # Use variable-substituted prompt
                    }

                    # Determine voice
                    if agent.get("voice_model") and agent["voice_model"].startswith(
                        "en-US-"
                    ):
                        edge_voice = agent["voice_model"]

                    logger.info(
                        f"Loaded settings from agent {agent.get('name', self.agent_id)}: speed={agent_settings['speed']}, temp={agent_settings['temperature']}"
                    )
                else:
                    logger.warning(f"Agent {self.agent_id} not found")
                    # Use default sales prompt when agent not found
                    from utils.prompts import get_default_prompt, render_prompt

                    lead_name = self.lead_name or "there"
                    system_prompt = render_prompt(
                        get_default_prompt("sales"),
                        {"first_name": lead_name, "name": lead_name},
                    )
                    initial_greeting = (
                        f"{lead_name}? Glad I caught you — Ava, Fund Express!"
                    )
            except Exception as e:
                logger.error(f"Failed to load agent {self.agent_id}: {e}")

        db_time = (time.time() - start_time) * 1000
        logger.info(f"Agent lookup completed in {db_time:.0f}ms")

        # Create Bot instance for this call
        try:
            config = get_config()

            # Get voice from agent settings - supports Edge TTS and Deepgram
            if agent_settings.get("voice_model"):
                voice_model = agent_settings["voice_model"]

                # Check voice type
                if voice_model.startswith("en-US-"):
                    edge_voice = voice_model
                    logger.info(f"Using Edge TTS voice: {edge_voice}")
                elif voice_model.startswith("deepgram-"):
                    # Deepgram voice - keep as-is, don't override
                    logger.info(f"Using Deepgram TTS voice: {voice_model}")
                    edge_voice = None  # Don't use edge voice for greeting cache
                else:
                    # Unknown voice format, use default Edge TTS
                    logger.warning(
                        f"Voice model {voice_model} format unknown, using default Edge TTS"
                    )
                    edge_voice = "en-US-AvaNeural"
                    agent_settings["voice_model"] = edge_voice

            # Add edge_voice to agent_settings for bot to use (only for Edge TTS)
            if edge_voice:
                agent_settings["edge_voice"] = edge_voice

            # OPTIMIZATION: Check for pre-synthesized greeting in cache (Edge TTS only)
            from core.voice_bot import get_cached_greeting

            pre_synthesized_audio = None
            if initial_greeting and edge_voice:
                # Only use cache for Edge TTS voices
                pre_synthesized_audio = get_cached_greeting(
                    initial_greeting, edge_voice, self.agent_id or "default"
                )
                if pre_synthesized_audio:
                    logger.info(
                        f"Using pre-cached greeting audio ({len(pre_synthesized_audio)} bytes)"
                    )

            # Create new modular VoiceBot (fast - just object construction)
            bot_create_start = time.time()
            self.bot = await create_voice_bot(
                bot_id=self.call_sid,
                groq_api_key=config.GROQ_API_KEY,
                deepgram_api_key=config.DEEPGRAM_API_KEY,
                system_prompt=system_prompt,
                on_audio_output=self._sync_audio_output,
                agent_settings=agent_settings,
            )

            # Hook up the clear buffer callback for responsive interrupts
            self.bot.on_clear_buffer = self.send_clear_event

            bot_create_time = (time.time() - bot_create_start) * 1000
            logger.info(f"VoiceBot created in {bot_create_time:.0f}ms")

            # Register with thread-safe manager (may raise MaxCallsExceededError)
            try:
                await active_calls_manager.add(self.call_sid, self.bot)
                self._registered_in_manager = True
            except MaxCallsExceededError:
                # Clean up the bot we just created since we can't accept the call
                await self.bot.stop()
                self.bot = None
                raise

            self.is_active = True
            # Register this handler for audio listening
            _stream_handlers[self.call_sid] = self
            logger.info(
                f"VoiceBot created for call {self.call_sid} with custom prompt: {bool(system_prompt)}, call_type={self.call_type}"
            )

            # Set caller info for SMS functionality (only for human calls, not voicemail)
            if self.to_number and self.call_type == "human":
                self.bot.set_caller_info(
                    phone=self.to_number, name=self.lead_name or "there"
                )
                logger.info(f"Caller info set for SMS: {self.to_number}")

            # Set hangup callback so LLM can end the call
            self.bot.on_hangup = self._handle_bot_hangup

            # Start keep-alive task to prevent SignalWire timeout
            self.keepalive_task = asyncio.create_task(self.send_keepalive())

            # Start the bot (STT + greeting synthesis run in PARALLEL)
            # Pass pre-synthesized audio if available for instant playback
            bot_start_time = time.time()
            await self.bot.start(
                initial_greeting=initial_greeting,
                pre_synthesized_audio=pre_synthesized_audio,
            )
            bot_start_elapsed = (time.time() - bot_start_time) * 1000

            total_time = (time.time() - start_time) * 1000
            logger.info(
                f"VoiceBot connected and started for call {self.call_sid} "
                f"(bot.start: {bot_start_elapsed:.0f}ms, total: {total_time:.0f}ms)"
            )
        except MaxCallsExceededError:
            logger.error(
                f"Call {self.call_sid} rejected: max concurrent calls exceeded"
            )
            raise
        except Exception as e:
            logger.error(f"Failed to create bot for call {self.call_sid}: {e}")
            raise

    async def handle_media_event(self, message: dict):
        """
        Handle 'media' event from SignalWire.

        Perfect mulaw 8kHz → linear16 16kHz conversion. Zero static.
        """
        if not self.bot or not self.is_active:
            return

        media_data = message.get("media", {})
        payload = media_data.get("payload")

        if not payload:
            return  # Empty payloads are normal

        try:
            # Decode base64 mulaw audio
            audio_bytes = base64.b64decode(payload)

            # Broadcast to listeners (caller audio)
            if self._audio_listeners:
                logger.info(
                    f"Broadcasting caller audio to {len(self._audio_listeners)} listener(s) for call {self.call_sid}"
                )
                asyncio.create_task(
                    self.broadcast_audio_to_listeners(audio_bytes, "caller")
                )

            # Feed to bot - it handles mulaw->linear16 conversion
            await self.bot.process_audio(audio_bytes)

        except Exception as e:
            logger.error(f"Audio processing error: {e}")

    async def handle_stop_event(self, message: dict):
        """
        Handle 'stop' event from SignalWire.

        Cleans up the Bot instance and stream.
        """
        logger.info(f"Stream stopped for call {self.call_sid}")
        self.is_active = False
        await self.cleanup()

    def _sync_audio_output(self, pcm_chunk: bytes):
        """Sync wrapper to schedule async audio output with backpressure."""
        # Check semaphore to prevent OOM from too many pending audio sends
        if self._audio_semaphore.locked():
            logger.warning(
                f"Audio backpressure: dropping chunk for {self.call_sid} "
                f"(max pending sends reached)"
            )
            return

        task = asyncio.create_task(self._send_audio_with_backpressure(pcm_chunk))
        # Store task reference to prevent GC during execution
        self._pending_audio_tasks.add(task)
        # Add done callback for cleanup and error logging
        task.add_done_callback(self._on_audio_task_done)

    async def _send_audio_with_backpressure(self, pcm_chunk: bytes):
        """Send audio with semaphore-based backpressure."""
        async with self._audio_semaphore:
            await self.on_bot_audio_output(pcm_chunk)

    def _on_audio_task_done(self, task: asyncio.Task):
        """Callback to handle audio task completion, cleanup, and log any exceptions."""
        # Remove from pending set
        self._pending_audio_tasks.discard(task)
        # Log any exceptions
        try:
            exc = task.exception()
            if exc is not None:
                logger.error(f"Audio send task failed for {self.call_sid}: {exc}")
        except asyncio.CancelledError:
            logger.debug(f"Audio task cancelled for {self.call_sid}")
        except asyncio.InvalidStateError:
            pass

    async def on_bot_audio_output(self, mulaw_chunk: bytes):
        """
        Callback for Bot audio output.

        Receives mulaw audio directly from bot and sends to SignalWire.
        Implements proper pacing: 160 bytes every 20ms for 8kHz mulaw.

        Args:
            mulaw_chunk: Mulaw audio bytes (already converted by bot)
        """
        if self.websocket.client_state != WebSocketState.CONNECTED:
            logger.error(
                f"WebSocket NOT CONNECTED (state: {self.websocket.client_state}) "
                f"- DROPPING audio chunk for call {self.call_sid}"
            )
            return

        if not self.stream_sid:
            logger.error(
                f"stream_sid not set - cannot send audio for call {self.call_sid}"
            )
            return

        try:
            # Broadcast to listeners (agent audio)
            if self._audio_listeners:
                asyncio.create_task(
                    self.broadcast_audio_to_listeners(mulaw_chunk, "agent")
                )

            # Send audio directly to SignalWire - it handles its own buffering/playback
            # No pacing needed - SignalWire's media stream buffers and plays at correct rate
            payload = base64.b64encode(mulaw_chunk).decode("utf-8")

            # Create SignalWire media message
            media_message = {
                "event": "media",
                "streamSid": self.stream_sid,
                "media": {"payload": payload},
            }

            # Send to SignalWire with timeout to prevent hangs
            try:
                await asyncio.wait_for(
                    self.websocket.send_text(json.dumps(media_message)), timeout=5.0
                )
            except asyncio.TimeoutError:
                logger.error(
                    f"WebSocket send timeout for call {self.call_sid}, marking inactive"
                )
                self.is_active = False
                return
            except Exception as e:
                logger.error(f"WebSocket send error for call {self.call_sid}: {e}")
                return

            logger.debug(
                f"Sent {len(mulaw_chunk)}B mulaw "
                f"(stream: {self.stream_sid}, call: {self.call_sid})"
            )

        except Exception as e:
            logger.error(f"Error sending audio output for call {self.call_sid}: {e}")

    async def cleanup(self):
        """
        Clean up Bot instance and remove from active calls.

        CRITICAL: Remove from active_calls FIRST to prevent memory leaks.
        Even if bot.stop() fails, we must remove the reference to allow GC.
        """
        self.is_active = False  # Stop keepalive loop

        # Unregister from stream handlers
        _stream_handlers.pop(self.call_sid, None)

        # Close all audio listeners
        for listener in list(self._audio_listeners):
            try:
                await listener.close()
            except Exception:
                pass
        self._audio_listeners.clear()

        # Save call history before cleanup
        await self._save_call_history()

        # FIRST: Remove from active calls manager to prevent memory leak
        # This MUST happen before any other cleanup that could fail
        if self._registered_in_manager:
            try:
                await active_calls_manager.remove(self.call_sid)
            except Exception as e:
                logger.error(f"Error removing call {self.call_sid} from manager: {e}")
            finally:
                self._registered_in_manager = False

        # Cancel keepalive task
        if self.keepalive_task:
            self.keepalive_task.cancel()
            try:
                await self.keepalive_task
            except asyncio.CancelledError:
                pass
            self.keepalive_task = None

        # Cancel all pending audio tasks to prevent orphaned coroutines
        if self._pending_audio_tasks:
            logger.info(
                f"Cancelling {len(self._pending_audio_tasks)} pending audio tasks for {self.call_sid}"
            )
            for task in list(self._pending_audio_tasks):
                if not task.done():
                    task.cancel()
            # Wait for all tasks to complete cancellation
            if self._pending_audio_tasks:
                await asyncio.gather(*self._pending_audio_tasks, return_exceptions=True)
            self._pending_audio_tasks.clear()

        # Stop the bot (this can fail, but we've already removed from active_calls)
        if self.bot:
            try:
                await self.bot.stop()
                logger.info(f"Bot cleaned up for call {self.call_sid}")
            except Exception as e:
                logger.error(f"Error cleaning up bot for call {self.call_sid}: {e}")
            finally:
                self.bot = None

    async def _save_call_history(self):
        """Save call history to database and update lead/campaign stats."""
        try:
            if not self.bot:
                logger.warning(f"No bot to save call history for {self.call_sid}")
                return

            # Calculate duration
            duration = 0
            if self.call_start_time:
                duration = int(time.time() - self.call_start_time)

            # Build transcript from conversation
            transcript = ""
            if hasattr(self.bot, "conversation") and self.bot.conversation:
                transcript_lines = []
                for turn in self.bot.conversation:
                    speaker = "Customer" if turn.speaker == "human" else "Agent"
                    transcript_lines.append(f"{speaker}: {turn.text}")
                transcript = "\n".join(transcript_lines)

            # Determine disposition based on conversation
            disposition = "answered"
            if not transcript:
                disposition = "no_conversation"
            elif duration < 10:
                disposition = "short_call"

            # Save to database
            from utils.storage import get_db
            from datetime import datetime

            db = get_db()

            # Parse lead_id and campaign_id safely (could be string "None", empty, or valid int)
            lead_id_int = None
            campaign_id_int = None
            agent_id_int = None

            if self.lead_id and self.lead_id not in ("None", "null", ""):
                try:
                    lead_id_int = int(self.lead_id)
                except (ValueError, TypeError):
                    logger.warning(f"Invalid lead_id: {self.lead_id}")

            if self.campaign_id and self.campaign_id not in ("None", "null", ""):
                try:
                    campaign_id_int = int(self.campaign_id)
                except (ValueError, TypeError):
                    logger.warning(f"Invalid campaign_id: {self.campaign_id}")

            if self.agent_id and self.agent_id not in ("None", "null", ""):
                try:
                    agent_id_int = int(self.agent_id)
                except (ValueError, TypeError):
                    logger.warning(f"Invalid agent_id: {self.agent_id}")

            record_id = db.create_call_record(
                lead_id=lead_id_int,
                campaign_id=campaign_id_int,
                bot_id=agent_id_int,
                phone=self.to_number or "",
                duration=duration,
                disposition=disposition,
                recording_path=None,
                transcript=transcript,
                call_sid=self.call_sid,  # Link to SignalWire recording
            )

            # Update lead status and attempt count in database
            if lead_id_int:
                try:
                    # Determine new status based on disposition
                    if disposition in ("answered", "short_call"):
                        new_status = "called"
                    elif disposition == "no_conversation":
                        new_status = "no_answer"
                    else:
                        new_status = "attempted"

                    # Get current lead to increment attempts
                    current_lead = db.get_lead(lead_id_int)
                    current_attempts = (
                        current_lead.get("attempts", 0) if current_lead else 0
                    )

                    db.update_lead(
                        lead_id_int,
                        status=new_status,
                        attempts=current_attempts + 1,
                        last_called=datetime.now().isoformat(),
                    )
                    logger.info(
                        f"Updated lead {lead_id_int} status to '{new_status}', attempts={current_attempts + 1}"
                    )
                except Exception as lead_err:
                    logger.error(f"Error updating lead {lead_id_int}: {lead_err}")

            # Update campaign statistics in database
            if campaign_id_int:
                try:
                    campaign = db.get_campaign(campaign_id_int)
                    if campaign:
                        new_total_calls = campaign.get("total_calls", 0) + 1
                        new_answered = campaign.get("answered", 0)

                        # Increment answered count if call was actually answered
                        if disposition in ("answered", "short_call"):
                            new_answered += 1

                        db.update_campaign(
                            campaign_id_int,
                            total_calls=new_total_calls,
                            answered=new_answered,
                        )
                        logger.info(
                            f"Updated campaign {campaign_id_int}: total_calls={new_total_calls}, answered={new_answered}"
                        )
                except Exception as campaign_err:
                    logger.error(
                        f"Error updating campaign {campaign_id_int}: {campaign_err}"
                    )

            logger.info(
                f"Saved call history for {self.call_sid}: "
                f"record_id={record_id}, duration={duration}s, "
                f"transcript_len={len(transcript)}, disposition={disposition}, "
                f"lead_id={lead_id_int}, campaign_id={campaign_id_int}"
            )

        except Exception as e:
            logger.error(f"Error saving call history for {self.call_sid}: {e}")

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
async def media_stream_endpoint(
    websocket: WebSocket,
    call_sid: str,
    agent_id: str = None,
    lead_name: str = None,
    business_name: str = None,
    call_type: str = "human",
    to_number: str = None,
    lead_id: str = None,
    campaign_id: str = None,
):
    """
    WebSocket endpoint for SignalWire media stream.

    Args:
        websocket: FastAPI WebSocket connection
        call_sid: Unique call identifier from SignalWire
        agent_id: Optional agent ID for custom prompt
        lead_name: Optional lead name for prompt variables
        business_name: Optional business name for prompt variables
        call_type: "human" or "voicemail" - controls if SMS links can be sent
        to_number: Destination phone number for SMS
        lead_id: Optional lead ID for call history
        campaign_id: Optional campaign ID for call history
    """
    await websocket.accept()
    logger.info(
        f"WebSocket connection accepted for call {call_sid}, agent_id={agent_id}, lead_name={lead_name}, "
        f"business_name={business_name}, call_type={call_type}, to_number={to_number}, lead_id={lead_id}, campaign_id={campaign_id}"
    )

    handler = MediaStreamHandler(
        websocket,
        call_sid,
        agent_id=agent_id,
        lead_name=lead_name,
        business_name=business_name,
        call_type=call_type,
        to_number=to_number,
        lead_id=lead_id,
        campaign_id=campaign_id,
    )

    # Register handler immediately for audio listeners (fixes race condition)
    _stream_handlers[call_sid] = handler
    logger.info(f"Registered stream handler for {call_sid}")

    try:
        while True:
            # Receive message from SignalWire with timeout to prevent zombie connections
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=60.0,  # 60 second timeout
                )
            except asyncio.TimeoutError:
                logger.warning(
                    f"WebSocket receive timeout for call {call_sid}, closing connection"
                )
                break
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
            except MaxCallsExceededError:
                # Close the websocket gracefully when at capacity
                logger.warning(f"Closing websocket for {call_sid}: max calls exceeded")
                break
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
    return active_calls_manager.count_sync()


def get_active_calls() -> Dict[str, VoiceBot]:
    """Get dictionary of active calls."""
    return active_calls_manager.get_all_sync()


async def get_active_call_count_async() -> int:
    """Get the number of currently active calls (async version)."""
    return await active_calls_manager.count()


async def get_active_calls_async() -> Dict[str, VoiceBot]:
    """Get dictionary of active calls (async version)."""
    return await active_calls_manager.get_all()


async def force_cleanup_all_calls():
    """
    Force cleanup all active calls during shutdown.

    Used during graceful shutdown when the timeout is exceeded.
    Stops all bots and clears the active calls dictionary.
    """
    await active_calls_manager.force_cleanup_all()


async def cleanup_expired_calls() -> int:
    """
    Remove calls that have exceeded the TTL.

    Should be called periodically (e.g., every 5 minutes) to clean up zombie calls.

    Returns:
        Number of expired calls removed
    """
    return await active_calls_manager.cleanup_expired()


# Background cleanup task reference
_cleanup_task: Optional[asyncio.Task] = None


async def _periodic_cleanup_loop():
    """Background task that periodically cleans up expired calls."""
    CLEANUP_INTERVAL = 300  # 5 minutes
    logger.info(f"Starting periodic cleanup task (interval: {CLEANUP_INTERVAL}s)")

    while True:
        try:
            await asyncio.sleep(CLEANUP_INTERVAL)
            expired_count = await cleanup_expired_calls()
            if expired_count > 0:
                logger.info(f"Periodic cleanup removed {expired_count} expired call(s)")
        except asyncio.CancelledError:
            logger.info("Periodic cleanup task cancelled")
            break
        except Exception as e:
            logger.error(f"Error in periodic cleanup: {e}")


async def start_periodic_cleanup():
    """Start the periodic cleanup background task."""
    global _cleanup_task
    if _cleanup_task is None or _cleanup_task.done():
        _cleanup_task = asyncio.create_task(_periodic_cleanup_loop())
        logger.info("Periodic cleanup task started")


async def stop_periodic_cleanup():
    """Stop the periodic cleanup background task."""
    global _cleanup_task
    if _cleanup_task is not None and not _cleanup_task.done():
        _cleanup_task.cancel()
        try:
            await _cleanup_task
        except asyncio.CancelledError:
            pass
        logger.info("Periodic cleanup task stopped")
    _cleanup_task = None


@router.websocket("/listen/{call_sid}")
async def listen_to_call(websocket: WebSocket, call_sid: str):
    """
    WebSocket endpoint to listen to a live call.

    Streams mulaw audio from both caller and agent to the connected client.
    Audio is sent as JSON messages with base64 encoded payload:
    {
        "type": "audio",
        "source": "caller" | "agent",
        "payload": "<base64 encoded mulaw audio>"
    }
    """
    await websocket.accept()
    logger.info(f"Audio listener connected for call {call_sid}")

    # Find the stream handler for this call
    handler = _stream_handlers.get(call_sid)
    if not handler:
        logger.warning(f"No active call found for {call_sid}")
        await websocket.send_text(
            json.dumps(
                {"type": "error", "message": f"Call {call_sid} not found or not active"}
            )
        )
        await websocket.close()
        return

    # Add this websocket as a listener
    handler.add_audio_listener(websocket)

    try:
        # Keep connection alive and wait for disconnect
        while True:
            try:
                # Wait for any message (ping/pong or close)
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30.0,  # Keepalive timeout
                )
                # Handle ping messages
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
            except asyncio.TimeoutError:
                # Send keepalive
                try:
                    await websocket.send_text(json.dumps({"type": "keepalive"}))
                except Exception:
                    break
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.debug(f"Listener error for {call_sid}: {e}")
                break
    finally:
        # Remove listener on disconnect
        handler.remove_audio_listener(websocket)
        logger.info(f"Audio listener disconnected for call {call_sid}")


def get_stream_handler(call_sid: str) -> Optional["MediaStreamHandler"]:
    """Get the MediaStreamHandler for a call (for external access)."""
    return _stream_handlers.get(call_sid)


@router.get("/handlers")
async def list_stream_handlers():
    """Debug endpoint to list all active stream handlers."""
    handlers = []
    for call_sid, handler in _stream_handlers.items():
        handlers.append(
            {
                "call_sid": call_sid,
                "is_active": handler.is_active,
                "listeners": len(handler._audio_listeners),
                "lead_name": handler.lead_name,
                "to_number": handler.to_number,
            }
        )
    return {"count": len(handlers), "handlers": handlers}
