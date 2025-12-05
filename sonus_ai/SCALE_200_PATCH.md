# Quick Patch: Scale to 200 Concurrent Calls (Single Server)

## Changes Required (30 minutes)

### 1. Run uvicorn with multiple workers

```bash
# Instead of running via api/server.py, use:
uvicorn api.server:app --host 0.0.0.0 --port 8000 --workers 4 --limit-concurrency 250

# Or create a startup script:
#!/bin/bash
exec uvicorn api.server:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 4 \
    --limit-concurrency 250 \
    --timeout-keep-alive 30 \
    --ws-ping-interval 20 \
    --ws-ping-timeout 20
```

### 2. SQLite WAL mode optimization (already done, verify)

The storage.py already has WAL mode enabled. Verify with:
```sql
sqlite3 data/sonus.db "PRAGMA journal_mode;"
-- Should return: wal
```

### 3. Increase system limits

```bash
# Add to /etc/security/limits.conf:
* soft nofile 65536
* hard nofile 65536
* soft nproc 65536
* hard nproc 65536

# Add to /etc/sysctl.conf:
net.core.somaxconn = 65536
net.ipv4.tcp_max_syn_backlog = 65536
net.core.netdev_max_backlog = 65536

# Apply:
sudo sysctl -p
```

### 4. Memory optimization for voice_bot.py

The current MAX_CONVERSATION_TURNS = 50 and MAX_LLM_HISTORY_TOKENS = 4000 are good.
Keep httpx connection pooling (already implemented).

### 5. Run Edge TTS with multiple workers

```bash
# If using edge-tts-server, run with more workers:
edge-tts-server --host 0.0.0.0 --port 5050 --workers 4
```

## Expected Results

- 200 concurrent calls stable
- SQLite can handle ~500 writes/second with WAL mode
- 4 workers = 4x webhook throughput
- Memory: ~8GB (200 calls × 40MB)

## When to Migrate to Full Architecture

- When you need 300+ concurrent calls
- When you need high availability (multi-server)
- When SQLite write contention becomes measurable (>50ms latency)
