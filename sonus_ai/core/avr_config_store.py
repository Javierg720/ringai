"""
AVR Agent Configuration Store for Sonus AI.

Stores agent configurations for active calls so that AVR provider services
(LLM, TTS) can fetch per-call settings dynamically.

Flow:
1. When call starts: store_config(call_id, agent_config)
2. AVR LLM provider: GET /avr/config/{call_id} -> returns systemPrompt, etc.
3. When call ends: remove_config(call_id)
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class AgentConfig:
    """Agent configuration for an AVR call."""
    call_id: str
    agent_id: Optional[int] = None
    agent_name: str = "Default Agent"
    system_prompt: str = "You are a helpful assistant."
    voice_model: str = "en-US-AvaMultilingualNeural"
    voice_rate: str = "+10%"
    voice_pitch: str = "+0Hz"
    temperature: float = 0.7
    llm_model: str = "llama-3.3-70b-versatile"
    llm_provider: str = "groq"
    # Greeting spoken at call start
    initial_greeting: Optional[str] = None
    # Variable substitutions applied
    variables: Dict[str, str] = field(default_factory=dict)
    # Metadata (lead info, etc.)
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Timestamps
    created_at: float = field(default_factory=time.time)


class AVRConfigStore:
    """
    Thread-safe in-memory store for AVR call configurations.

    Provides fast lookup by call_id for AVR provider services.
    """

    def __init__(self, ttl_seconds: int = 7200):
        """
        Initialize the config store.

        Args:
            ttl_seconds: Time-to-live for configs (default 2 hours)
        """
        self._configs: Dict[str, AgentConfig] = {}
        self._lock = asyncio.Lock()
        self._ttl_seconds = ttl_seconds

    async def store(self, config: AgentConfig) -> None:
        """Store an agent configuration."""
        async with self._lock:
            self._configs[config.call_id] = config
            logger.info(
                f"Stored AVR config for call {config.call_id}: "
                f"agent={config.agent_name}, voice={config.voice_model}"
            )

    async def get(self, call_id: str) -> Optional[AgentConfig]:
        """Get agent configuration by call ID."""
        async with self._lock:
            config = self._configs.get(call_id)
            if config:
                logger.debug(f"Retrieved AVR config for call {call_id}")
            return config

    async def remove(self, call_id: str) -> Optional[AgentConfig]:
        """Remove and return agent configuration."""
        async with self._lock:
            config = self._configs.pop(call_id, None)
            if config:
                logger.info(f"Removed AVR config for call {call_id}")
            return config

    async def get_prompt(self, call_id: str) -> Optional[str]:
        """Get just the system prompt for a call (convenience method)."""
        config = await self.get(call_id)
        return config.system_prompt if config else None

    async def get_voice_settings(self, call_id: str) -> Optional[Dict]:
        """Get voice settings for a call."""
        config = await self.get(call_id)
        if config:
            return {
                "voice": config.voice_model,
                "rate": config.voice_rate,
                "pitch": config.voice_pitch,
            }
        return None

    async def cleanup_expired(self) -> int:
        """Remove expired configurations."""
        now = time.time()
        expired = []

        async with self._lock:
            for call_id, config in self._configs.items():
                if now - config.created_at > self._ttl_seconds:
                    expired.append(call_id)

            for call_id in expired:
                del self._configs[call_id]

        if expired:
            logger.info(f"Cleaned up {len(expired)} expired AVR configs")

        return len(expired)

    async def get_stats(self) -> Dict:
        """Get store statistics."""
        async with self._lock:
            return {
                "total_configs": len(self._configs),
                "ttl_seconds": self._ttl_seconds,
                "configs": [
                    {
                        "call_id": c.call_id,
                        "agent_name": c.agent_name,
                        "age_seconds": time.time() - c.created_at,
                    }
                    for c in self._configs.values()
                ],
            }


# Global singleton
_config_store: Optional[AVRConfigStore] = None


def get_avr_config_store() -> AVRConfigStore:
    """Get the global AVR config store instance."""
    global _config_store
    if _config_store is None:
        _config_store = AVRConfigStore()
    return _config_store


async def store_call_config(
    call_id: str,
    agent_id: Optional[int] = None,
    agent_name: str = "Default Agent",
    system_prompt: str = "You are a helpful assistant.",
    voice_model: str = "en-US-AvaMultilingualNeural",
    temperature: float = 0.7,
    initial_greeting: Optional[str] = None,
    variables: Optional[Dict[str, str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    **kwargs,
) -> AgentConfig:
    """
    Convenience function to store call configuration.

    Args:
        call_id: Unique call identifier
        agent_id: Agent ID from database
        agent_name: Agent name for logging
        system_prompt: LLM system prompt
        voice_model: TTS voice model
        temperature: LLM temperature
        initial_greeting: Optional greeting to speak first
        variables: Variable substitutions (e.g., lead_name)
        metadata: Additional metadata
        **kwargs: Additional AgentConfig fields

    Returns:
        The stored AgentConfig
    """
    config = AgentConfig(
        call_id=call_id,
        agent_id=agent_id,
        agent_name=agent_name,
        system_prompt=system_prompt,
        voice_model=voice_model,
        temperature=temperature,
        initial_greeting=initial_greeting,
        variables=variables or {},
        metadata=metadata or {},
        **kwargs,
    )

    store = get_avr_config_store()
    await store.store(config)
    return config


async def get_call_config(call_id: str) -> Optional[AgentConfig]:
    """Get call configuration by ID."""
    store = get_avr_config_store()
    return await store.get(call_id)


async def remove_call_config(call_id: str) -> Optional[AgentConfig]:
    """Remove call configuration."""
    store = get_avr_config_store()
    return await store.remove(call_id)
