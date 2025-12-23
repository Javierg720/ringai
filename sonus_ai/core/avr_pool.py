"""
AVR Bot Pool Manager for Sonus AI.

Manages allocation of AVR bot containers (ports 9092-9111) for calls.
Tracks which bots are in use and provides thread-safe allocation/release.
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Dict, Optional, Set

logger = logging.getLogger(__name__)


@dataclass
class BotAllocation:
    """Represents an allocated AVR bot."""
    port: int
    call_id: str
    agent_id: Optional[int]
    allocated_at: float = field(default_factory=time.time)
    metadata: Dict = field(default_factory=dict)


class AVRBotPool:
    """
    Thread-safe manager for AVR bot container pool.

    Manages 20 AVR bot containers on ports 9092-9111.
    Provides allocation, release, and health monitoring.
    """

    DEFAULT_START_PORT = 9092
    DEFAULT_END_PORT = 9111
    DEFAULT_HOST = "127.0.0.1"

    def __init__(
        self,
        start_port: int = DEFAULT_START_PORT,
        end_port: int = DEFAULT_END_PORT,
        host: str = DEFAULT_HOST,
    ):
        self.host = host
        self.start_port = start_port
        self.end_port = end_port
        self._lock = asyncio.Lock()

        # All available ports
        self._all_ports: Set[int] = set(range(start_port, end_port + 1))
        # Currently available (not allocated) ports
        self._available: Set[int] = self._all_ports.copy()
        # Active allocations: call_id -> BotAllocation
        self._allocations: Dict[str, BotAllocation] = {}
        # Reverse lookup: port -> call_id
        self._port_to_call: Dict[int, str] = {}

        logger.info(
            f"AVRBotPool initialized with {len(self._all_ports)} bots "
            f"(ports {start_port}-{end_port})"
        )

    @property
    def total_bots(self) -> int:
        """Total number of bots in the pool."""
        return len(self._all_ports)

    @property
    def available_count(self) -> int:
        """Number of currently available bots (not thread-safe for display only)."""
        return len(self._available)

    @property
    def allocated_count(self) -> int:
        """Number of currently allocated bots."""
        return len(self._allocations)

    async def allocate(
        self,
        call_id: str,
        agent_id: Optional[int] = None,
        metadata: Optional[Dict] = None,
    ) -> Optional[BotAllocation]:
        """
        Allocate an AVR bot for a call.

        Args:
            call_id: Unique identifier for the call
            agent_id: Optional agent ID for configuration
            metadata: Optional metadata (lead_name, phone, etc.)

        Returns:
            BotAllocation if successful, None if no bots available
        """
        async with self._lock:
            # Check if call already has an allocation
            if call_id in self._allocations:
                existing = self._allocations[call_id]
                logger.warning(
                    f"Call {call_id} already has bot allocated on port {existing.port}"
                )
                return existing

            # Check availability
            if not self._available:
                logger.error(
                    f"No AVR bots available (all {self.total_bots} in use)"
                )
                return None

            # Allocate the lowest available port (for predictability)
            port = min(self._available)
            self._available.remove(port)

            # Create allocation record
            allocation = BotAllocation(
                port=port,
                call_id=call_id,
                agent_id=agent_id,
                metadata=metadata or {},
            )

            self._allocations[call_id] = allocation
            self._port_to_call[port] = call_id

            logger.info(
                f"Allocated AVR bot port {port} for call {call_id} "
                f"(agent_id={agent_id}, available={len(self._available)}/{self.total_bots})"
            )

            return allocation

    async def release(self, call_id: str) -> Optional[BotAllocation]:
        """
        Release an AVR bot allocation.

        Args:
            call_id: The call ID to release

        Returns:
            The released BotAllocation, or None if not found
        """
        async with self._lock:
            allocation = self._allocations.pop(call_id, None)

            if allocation:
                self._available.add(allocation.port)
                self._port_to_call.pop(allocation.port, None)

                duration = time.time() - allocation.allocated_at
                logger.info(
                    f"Released AVR bot port {allocation.port} for call {call_id} "
                    f"(duration={duration:.1f}s, available={len(self._available)}/{self.total_bots})"
                )
            else:
                logger.debug(f"Call {call_id} not found in AVR pool (already released)")

            return allocation

    async def get_allocation(self, call_id: str) -> Optional[BotAllocation]:
        """Get the allocation for a call."""
        async with self._lock:
            return self._allocations.get(call_id)

    async def get_allocation_by_port(self, port: int) -> Optional[BotAllocation]:
        """Get the allocation for a port."""
        async with self._lock:
            call_id = self._port_to_call.get(port)
            if call_id:
                return self._allocations.get(call_id)
            return None

    async def get_stats(self) -> Dict:
        """Get pool statistics."""
        async with self._lock:
            allocations_info = []
            for call_id, alloc in self._allocations.items():
                allocations_info.append({
                    "call_id": call_id,
                    "port": alloc.port,
                    "agent_id": alloc.agent_id,
                    "duration": time.time() - alloc.allocated_at,
                })

            return {
                "total_bots": self.total_bots,
                "available": len(self._available),
                "allocated": len(self._allocations),
                "available_ports": sorted(list(self._available)),
                "allocations": allocations_info,
            }

    async def cleanup_expired(self, max_duration: float = 3600) -> int:
        """
        Release allocations that exceed max duration.

        Args:
            max_duration: Maximum allocation duration in seconds (default 1 hour)

        Returns:
            Number of allocations cleaned up
        """
        now = time.time()
        expired = []

        async with self._lock:
            for call_id, alloc in self._allocations.items():
                if now - alloc.allocated_at > max_duration:
                    expired.append(call_id)

        # Release outside of lock to prevent deadlock
        for call_id in expired:
            await self.release(call_id)
            logger.warning(f"Cleaned up expired AVR allocation for call {call_id}")

        return len(expired)


# Global singleton instance
_avr_pool: Optional[AVRBotPool] = None


def get_avr_pool() -> AVRBotPool:
    """Get the global AVR bot pool instance."""
    global _avr_pool
    if _avr_pool is None:
        _avr_pool = AVRBotPool()
    return _avr_pool


def init_avr_pool(
    start_port: int = AVRBotPool.DEFAULT_START_PORT,
    end_port: int = AVRBotPool.DEFAULT_END_PORT,
    host: str = AVRBotPool.DEFAULT_HOST,
) -> AVRBotPool:
    """Initialize the global AVR bot pool with custom settings."""
    global _avr_pool
    _avr_pool = AVRBotPool(start_port=start_port, end_port=end_port, host=host)
    return _avr_pool
