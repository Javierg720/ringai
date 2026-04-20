# RingAI Scaling Architecture: 50 → 500+ Concurrent Calls

## Executive Summary

This document provides the complete architecture to scale RingAI from 50 to 500+ concurrent calls.

## Current Bottlenecks Analysis

| Component | Current Limit | Issue | Solution |
|-----------|---------------|-------|----------|
| SQLite | ~100 writes/sec | Single writer lock | PostgreSQL with connection pool |
| Python GIL | 1 CPU core | Single process | Multi-worker uvicorn |
| Memory/Call | ~40MB | WebSocket + Bot | Connection pooling, 100/worker limit |
| TTS API | Rate limits | Per-call HTTP | Shared httpx client pool |
| Single Server | SPOF | No redundancy | Multi-node + load balancer |

---

## PART 1: MINIMUM VIABLE (200 Calls on Single Server)

**Time: 30 minutes | Cost: $0 | Risk: Low**

### Step 1: Run uvicorn with workers

```bash
# Create /home/ubuntu/Desktop/sonus/sonus_ai/run_production.sh
#!/bin/bash
set -e

# Increase file descriptors
ulimit -n 65536 2>/dev/null || true

# Export environment
export PYTHONPATH=/home/ubuntu/Desktop/sonus/sonus_ai

# Run with 4 workers (GIL bypass)
exec uvicorn api.server:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 4 \
    --limit-concurrency 250 \
    --timeout-keep-alive 30 \
    --ws-ping-interval 20 \
    --ws-ping-timeout 20 \
    --loop uvloop 2>/dev/null || \
exec uvicorn api.server:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 4 \
    --limit-concurrency 250
```

### Step 2: System limits

```bash
# /etc/security/limits.conf
* soft nofile 65536
* hard nofile 65536
* soft nproc 65536
* hard nproc 65536

# /etc/sysctl.conf
net.core.somaxconn = 65536
net.ipv4.tcp_max_syn_backlog = 65536
net.core.netdev_max_backlog = 65536
net.ipv4.tcp_tw_reuse = 1
net.ipv4.ip_local_port_range = 1024 65535

# Apply: sudo sysctl -p && sudo reboot
```

### Step 3: Verify SQLite WAL mode

```bash
sqlite3 data/sonus.db "PRAGMA journal_mode;"
# Should return: wal
```

**Expected Result: 200 stable concurrent calls**

---

## PART 2: FULL PRODUCTION (500+ Calls)

### Architecture Diagram

```
                                    ┌─────────────────┐
                                    │   SignalWire    │
                                    └────────┬────────┘
                                             │ Webhooks
                                             ▼
┌──────────────────────────────────────────────────────────────────┐
│                         NGINX (Load Balancer)                     │
│  - ip_hash for WebSocket sticky sessions                         │
│  - Rate limiting for webhooks                                     │
│  - SSL termination                                                │
└────────────────────────────┬─────────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  API Worker 1   │ │  API Worker 2   │ │  API Worker 3   │
│  (100 calls)    │ │  (100 calls)    │ │  (100 calls)    │
│                 │ │                 │ │                 │
│  FastAPI        │ │  FastAPI        │ │  FastAPI        │
│  VoiceBot       │ │  VoiceBot       │ │  VoiceBot       │
│  Prometheus     │ │  Prometheus     │ │  Prometheus     │
└────────┬────────┘ └────────┬────────┘ └────────┬────────┘
         │                   │                   │
         └───────────────────┼───────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│   PostgreSQL    │ │      Redis      │ │   Edge TTS      │
│  (Primary DB)   │ │  (Pub/Sub)      │ │  (Shared)       │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

### File Structure Created

```
infrastructure/
├── docker-compose.yml       # Full stack deployment
├── Dockerfile               # API worker image
├── nginx/
│   ├── nginx.conf          # Main nginx config
│   └── locations.conf      # Location blocks
├── postgresql/
│   └── schema.sql          # Full PostgreSQL schema
└── prometheus/
    └── prometheus.yml      # Metrics scraping
```

---

## PART 3: DEPLOYMENT COMMANDS

### Option A: Docker Compose (Recommended)

```bash
cd /home/ubuntu/Desktop/sonus/sonus_ai/infrastructure

# Create .env file with secrets
cat > .env << 'EOF'
POSTGRES_PASSWORD=your_secure_password_here
GRAFANA_PASSWORD=your_secure_password_here
SIGNALWIRE_PROJECT_ID=your_project_id
SIGNALWIRE_TOKEN=your_token
SIGNALWIRE_SPACE=your_space
SIGNALWIRE_SPACE_URL=your_space_url
MASTER_NUMBER=+1234567890
WEBHOOK_BASE_URL=https://your-domain.com
GROQ_API_KEY=your_groq_key
DEEPGRAM_API_KEY=your_deepgram_key
EOF

# Generate SSL certificates (for production, use Let's Encrypt)
mkdir -p nginx/ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout nginx/ssl/key.pem \
    -out nginx/ssl/cert.pem \
    -subj "/CN=ringai"

# Start the stack
docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f api-worker-1
```

### Option B: Manual Multi-Server

```bash
# Server 1: Database + Redis
docker run -d --name postgres \
    -e POSTGRES_USER=ringai \
    -e POSTGRES_PASSWORD=changeme \
    -e POSTGRES_DB=ringai \
    -v postgres_data:/var/lib/postgresql/data \
    -p 5432:5432 \
    postgres:16-alpine

docker run -d --name redis \
    -p 6379:6379 \
    redis:7-alpine

# Servers 2-4: API Workers
export DATABASE_URL=postgresql://ringai:changeme@db-server:5432/ringai
export REDIS_URL=redis://db-server:6379/0
export WORKER_ID=worker-1

uvicorn api.server:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 1 \
    --limit-concurrency 120
```

---

## PART 4: POSTGRESQL MIGRATION

### SQLite → PostgreSQL Data Migration

```python
#!/usr/bin/env python3
"""migrate_to_postgres.py - One-time migration script"""

import sqlite3
import psycopg2
from psycopg2.extras import execute_values

# Connection details
SQLITE_PATH = "/home/ubuntu/Desktop/sonus/sonus_ai/data/sonus.db"
PG_DSN = "postgresql://ringai:password@localhost:5432/ringai"

def migrate():
    sqlite_conn = sqlite3.connect(SQLITE_PATH)
    sqlite_conn.row_factory = sqlite3.Row
    pg_conn = psycopg2.connect(PG_DSN)
    
    tables = ['leads', 'campaigns', 'agents', 'call_history', 'dnc_list', 
              'opt_outs', 'compliance_violations', 'call_dispositions', 'settings']
    
    for table in tables:
        print(f"Migrating {table}...")
        
        # Get data from SQLite
        cursor = sqlite_conn.execute(f"SELECT * FROM {table}")
        rows = cursor.fetchall()
        
        if not rows:
            print(f"  No data in {table}")
            continue
        
        # Get column names
        columns = [desc[0] for desc in cursor.description]
        
        # Skip 'id' column (auto-generated in PostgreSQL)
        if 'id' in columns:
            id_idx = columns.index('id')
            columns = [c for c in columns if c != 'id']
            rows = [[r[i] for i in range(len(r)) if i != id_idx] for r in rows]
        
        # Insert into PostgreSQL
        placeholders = ', '.join(['%s'] * len(columns))
        columns_str = ', '.join(columns)
        
        pg_cursor = pg_conn.cursor()
        insert_sql = f"INSERT INTO {table} ({columns_str}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"
        
        for row in rows:
            try:
                pg_cursor.execute(insert_sql, row)
            except Exception as e:
                print(f"  Error inserting row: {e}")
        
        pg_conn.commit()
        print(f"  Migrated {len(rows)} rows")
    
    sqlite_conn.close()
    pg_conn.close()
    print("Migration complete!")

if __name__ == "__main__":
    migrate()
```

---

## PART 5: MONITORING

### Key Metrics to Watch

| Metric | Warning | Critical | Action |
|--------|---------|----------|--------|
| `ringai_active_calls` | >80% capacity | >95% capacity | Scale workers |
| `ringai_memory_usage_mb` | >3GB/worker | >3.5GB/worker | Check leaks |
| `ringai_call_duration_seconds` | p99 > 1800s | p99 > 3600s | Check stuck calls |
| `ringai_tts_latency_seconds` | p99 > 1s | p99 > 2s | Check TTS service |
| `ringai_db_query_duration_seconds` | p99 > 100ms | p99 > 500ms | Add indexes |

### Grafana Dashboard Query Examples

```promql
# Active calls across all workers
sum(ringai_active_calls)

# Calls per minute
rate(ringai_calls_total[1m]) * 60

# TTS P99 latency
histogram_quantile(0.99, rate(ringai_tts_latency_seconds_bucket[5m]))

# Error rate
rate(ringai_errors_total[5m]) / rate(ringai_calls_total[5m])

# Memory per worker
ringai_memory_usage_mb
```

---

## PART 6: COST ANALYSIS

### Infrastructure Costs (AWS)

| Component | Size | Monthly Cost |
|-----------|------|--------------|
| 3x API Workers | c6a.xlarge (4 vCPU, 8GB) | $315 |
| PostgreSQL | db.r6g.large (2 vCPU, 16GB) | $220 |
| Redis | cache.r6g.large | $180 |
| Load Balancer | ALB | $25 |
| **Total** | | **~$740/month** |

### Per-Call Costs

| Item | Cost |
|------|------|
| SignalWire outbound | $0.015/min |
| Deepgram STT | $0.0043/min |
| Groq LLM | ~$0.0001/call |
| Edge TTS | Free (local) |
| **Total per 3-min call** | **~$0.06** |

---

## PART 7: CAPACITY PLANNING

### Calls per Worker

| Config | Max Calls | Memory | CPU |
|--------|-----------|--------|-----|
| Conservative | 75 | 3GB | 50% |
| Balanced | 100 | 4GB | 70% |
| Aggressive | 150 | 5GB | 90% |

### Scaling Formula

```
Workers Needed = ceil(Target Concurrent Calls / 100) + 1 (headroom)

Examples:
- 200 calls → 3 workers
- 300 calls → 4 workers  
- 500 calls → 6 workers
- 1000 calls → 11 workers
```

---

## PART 8: QUICK REFERENCE

### Health Check Endpoints

```bash
# Individual worker health
curl http://worker-1:8000/health

# Prometheus metrics
curl http://worker-1:8000/metrics

# Active calls count
curl http://worker-1:8000/metrics/json
```

### Emergency Commands

```bash
# Force cleanup stale calls (PostgreSQL)
psql -c "SELECT cleanup_stale_calls('5 minutes');"

# Restart stuck worker
docker-compose restart api-worker-1

# Scale up workers
docker-compose up -d --scale api-worker=5

# Check Redis pub/sub
redis-cli PUBSUB CHANNELS 'ringai:*'
```

### Rollback Plan

```bash
# Revert to single-server mode
docker-compose down
cd /home/ubuntu/Desktop/sonus/sonus_ai
python -m api.server
```

---

## Summary

1. **Immediate (30 min)**: Run `uvicorn --workers 4` for 200 calls
2. **Short-term (1 day)**: Docker Compose for 300 calls
3. **Production (1 week)**: Full PostgreSQL + Redis for 500+ calls

The infrastructure code is in `infrastructure/` and ready to deploy.
