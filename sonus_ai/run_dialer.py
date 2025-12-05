#!/usr/bin/env python3
"""
Sonus AI Dialer Runner
Starts the predictive dialer and syncs campaigns from database.
Run this alongside the API server.
"""

import asyncio
import logging
import signal
import sys
from datetime import datetime

from core.dialer import get_dialer, init_dialer
from utils.storage import get_db

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
log = logging.getLogger(__name__)


async def sync_campaigns_from_db(dialer):
    """Load running campaigns from database into dialer."""
    db = get_db()
    campaigns = db.get_all_campaigns()

    for campaign in campaigns:
        if campaign["status"] not in ["running", "active"]:
            continue

        campaign_id = str(campaign["id"])

        # Skip if already loaded
        if campaign_id in dialer.campaigns:
            continue

        log.info(f"Loading campaign: {campaign['name']} (ID: {campaign_id})")

        try:
            # Create campaign in dialer
            await dialer.create_campaign(
                campaign_id=campaign_id,
                name=campaign["name"],
                agent_id=campaign.get("agent_id"),
            )

            # Start it
            await dialer.start_campaign(campaign_id)

            # Load leads
            leads = db.get_all_leads(campaign_id=campaign["id"])
            new_leads = [l for l in leads if l.get("status") == "new"]

            if new_leads:
                lead_data = [
                    {
                        "lead_id": str(l["id"]),
                        "phone_number": l["phone"],
                        "name": (
                            (l.get("firstname") or "") + " " + (l.get("lastname") or "")
                        ).strip()
                        or l.get("name", ""),
                        "priority": 0,
                    }
                    for l in new_leads
                ]
                added = await dialer.add_leads(campaign_id, lead_data)
                log.info(f"Added {added} leads to campaign {campaign_id}")

        except Exception as e:
            log.error(f"Error loading campaign {campaign_id}: {e}")


async def ensure_bots(dialer, min_bots=1):
    """Ensure minimum bots are running."""
    current_bots = len(dialer.bots)

    if current_bots < min_bots:
        for _ in range(min_bots - current_bots):
            bot_id = await dialer.add_bot()
            log.info(f"Added bot: {bot_id}")

            # Assign to first running campaign
            for cid, campaign in dialer.campaigns.items():
                if campaign.state.value == "running":
                    await dialer.assign_bot_to_campaign(bot_id, cid)
                    log.info(f"Assigned {bot_id} to campaign {cid}")
                    break


async def db_sync_loop(dialer):
    """Periodically sync database state to dialer."""
    while not dialer.shutdown_event.is_set():
        try:
            await sync_campaigns_from_db(dialer)
            await ensure_bots(dialer, min_bots=1)

            # Log stats
            stats = await dialer.get_stats()
            log.info(
                f"Stats: bots={stats['total_bots']}, "
                f"active_calls={stats['active_calls']}, "
                f"queue={stats['leads_in_queue']}, "
                f"campaigns={stats['campaigns_running']}"
            )

        except Exception as e:
            log.error(f"DB sync error: {e}")

        await asyncio.sleep(10)  # Sync every 10 seconds


async def main():
    """Main entry point."""
    log.info("=" * 50)
    log.info("Sonus AI Dialer Starting")
    log.info("=" * 50)

    # Initialize dialer
    dialer = await init_dialer(max_bots=5, min_bots=1)

    # Initial sync
    await sync_campaigns_from_db(dialer)
    await ensure_bots(dialer, min_bots=1)

    # Start background tasks
    dialer.dialer_task = asyncio.create_task(dialer._dialer_loop())
    dialer.stats_task = asyncio.create_task(dialer._stats_loop())
    dialer.monitor_task = asyncio.create_task(dialer._monitor_loop())

    # Start DB sync loop
    sync_task = asyncio.create_task(db_sync_loop(dialer))

    log.info("Dialer running. Press Ctrl+C to stop.")

    # Handle shutdown
    def signal_handler(sig, frame):
        log.info("Shutdown signal received")
        dialer.shutdown_event.set()

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Wait for shutdown
    try:
        while not dialer.shutdown_event.is_set():
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        pass

    # Cleanup
    log.info("Shutting down...")
    await dialer.shutdown()
    sync_task.cancel()

    log.info("Dialer stopped")


if __name__ == "__main__":
    asyncio.run(main())
