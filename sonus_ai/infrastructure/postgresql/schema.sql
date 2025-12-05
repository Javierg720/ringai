-- ============================================================================
-- RingAI PostgreSQL Schema
-- Designed for 500+ concurrent calls with proper indexing
-- ============================================================================

-- Enable UUID extension for distributed IDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For fast text search

-- ============================================================================
-- CORE TABLES
-- ============================================================================

-- Leads table (high write volume during campaigns)
CREATE TABLE leads (
    id BIGSERIAL PRIMARY KEY,
    phone VARCHAR(20) NOT NULL,
    firstname VARCHAR(100),
    lastname VARCHAR(100),
    name VARCHAR(200),
    email VARCHAR(255),
    company VARCHAR(255),
    address1 VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(50),
    zip VARCHAR(20),
    data_source VARCHAR(100),
    campaign_id BIGINT,
    status VARCHAR(50) DEFAULT 'new',
    attempts INTEGER DEFAULT 0,
    last_called TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Partial unique index handles duplicates per campaign
    CONSTRAINT leads_phone_campaign_unique UNIQUE (phone, campaign_id)
);

-- Campaigns table
CREATE TABLE campaigns (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    status VARCHAR(50) DEFAULT 'paused',
    bot_count INTEGER DEFAULT 1,
    ratio REAL DEFAULT 1.0,
    agent_id BIGINT,
    total_calls INTEGER DEFAULT 0,
    answered INTEGER DEFAULT 0,
    converted INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Agents/Bots configuration
CREATE TABLE agents (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    prompt TEXT NOT NULL,
    voice_model VARCHAR(100) DEFAULT 'en-US-AvaNeural',
    speed REAL DEFAULT 1.0,
    pitch REAL DEFAULT 1.0,
    temperature REAL DEFAULT 0.7,
    interrupt_sensitivity REAL DEFAULT 0.5,
    vm_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Call history (very high write volume)
CREATE TABLE call_history (
    id BIGSERIAL PRIMARY KEY,
    call_sid VARCHAR(100) UNIQUE,  -- SignalWire call ID
    lead_id BIGINT REFERENCES leads(id) ON DELETE SET NULL,
    campaign_id BIGINT REFERENCES campaigns(id) ON DELETE SET NULL,
    bot_id BIGINT REFERENCES agents(id) ON DELETE SET NULL,
    phone VARCHAR(20) NOT NULL,
    duration INTEGER DEFAULT 0,
    disposition VARCHAR(50),
    recording_url TEXT,
    transcript TEXT,
    sentiment VARCHAR(20),  -- positive, negative, neutral
    call_cost DECIMAL(10, 4),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    ended_at TIMESTAMPTZ
);

-- DNC (Do Not Call) list
CREATE TABLE dnc_list (
    id BIGSERIAL PRIMARY KEY,
    phone VARCHAR(20) NOT NULL UNIQUE,
    reason TEXT,
    added_by VARCHAR(100) DEFAULT 'system',
    added_at TIMESTAMPTZ DEFAULT NOW()
);

-- Opt-outs tracking (TCPA compliance)
CREATE TABLE opt_outs (
    id BIGSERIAL PRIMARY KEY,
    phone VARCHAR(20) NOT NULL,
    transcript_snippet TEXT,
    detected_phrase VARCHAR(255),
    call_id VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Compliance violations log
CREATE TABLE compliance_violations (
    id BIGSERIAL PRIMARY KEY,
    phone VARCHAR(20) NOT NULL,
    violation_type VARCHAR(100) NOT NULL,
    violation_reason TEXT,
    call_id VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Call dispositions (separate table for analytics)
CREATE TABLE call_dispositions (
    id BIGSERIAL PRIMARY KEY,
    call_id VARCHAR(100) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    disposition VARCHAR(100) NOT NULL,
    reason TEXT,
    duration_seconds INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Settings (key-value store)
CREATE TABLE settings (
    key VARCHAR(255) PRIMARY KEY,
    value JSONB NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- ACTIVE CALLS TABLE (for distributed state)
-- ============================================================================

-- Track active calls across multiple workers
CREATE TABLE active_calls (
    call_sid VARCHAR(100) PRIMARY KEY,
    worker_id VARCHAR(100) NOT NULL,  -- Which worker handles this call
    lead_id BIGINT,
    campaign_id BIGINT,
    agent_id BIGINT,
    phone VARCHAR(20) NOT NULL,
    state VARCHAR(50) DEFAULT 'connected',  -- connected, speaking, listening, ended
    started_at TIMESTAMPTZ DEFAULT NOW(),
    last_heartbeat TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- INDEXES FOR HIGH-CONCURRENCY QUERIES
-- ============================================================================

-- Leads: Hot path for dialer fetching next lead
CREATE INDEX CONCURRENTLY idx_leads_campaign_status_attempts 
    ON leads(campaign_id, status, attempts) 
    WHERE status = 'new' OR status = 'retry';

CREATE INDEX CONCURRENTLY idx_leads_phone_btree ON leads(phone);
CREATE INDEX CONCURRENTLY idx_leads_status ON leads(status);
CREATE INDEX CONCURRENTLY idx_leads_last_called ON leads(last_called);

-- DNC: Hot path for compliance check
CREATE INDEX CONCURRENTLY idx_dnc_phone ON dnc_list(phone);

-- Call history: Analytics queries
CREATE INDEX CONCURRENTLY idx_call_history_campaign_created 
    ON call_history(campaign_id, created_at DESC);
CREATE INDEX CONCURRENTLY idx_call_history_lead ON call_history(lead_id);
CREATE INDEX CONCURRENTLY idx_call_history_phone ON call_history(phone);
CREATE INDEX CONCURRENTLY idx_call_history_disposition ON call_history(disposition);
CREATE INDEX CONCURRENTLY idx_call_history_created_at ON call_history(created_at DESC);

-- Active calls: Cleanup and monitoring
CREATE INDEX CONCURRENTLY idx_active_calls_worker ON active_calls(worker_id);
CREATE INDEX CONCURRENTLY idx_active_calls_heartbeat ON active_calls(last_heartbeat);

-- Compliance
CREATE INDEX CONCURRENTLY idx_opt_outs_phone ON opt_outs(phone);
CREATE INDEX CONCURRENTLY idx_compliance_phone ON compliance_violations(phone);
CREATE INDEX CONCURRENTLY idx_compliance_type ON compliance_violations(violation_type);

-- ============================================================================
-- FUNCTIONS AND TRIGGERS
-- ============================================================================

-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_leads_updated_at BEFORE UPDATE ON leads
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_campaigns_updated_at BEFORE UPDATE ON campaigns
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_agents_updated_at BEFORE UPDATE ON agents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- FUNCTION: Get next lead for dialing (optimistic locking)
-- ============================================================================

CREATE OR REPLACE FUNCTION get_next_lead_for_dial(p_campaign_id BIGINT)
RETURNS TABLE(
    lead_id BIGINT,
    phone VARCHAR(20),
    firstname VARCHAR(100),
    lastname VARCHAR(100),
    name VARCHAR(200),
    company VARCHAR(255)
) AS $$
DECLARE
    v_lead_id BIGINT;
BEGIN
    -- Use SKIP LOCKED for high-concurrency lead acquisition
    -- Multiple workers can call this concurrently without blocking
    SELECT l.id INTO v_lead_id
    FROM leads l
    WHERE l.campaign_id = p_campaign_id
      AND l.status IN ('new', 'retry')
      AND l.attempts < 3
      AND NOT EXISTS (
          SELECT 1 FROM dnc_list d WHERE d.phone = l.phone
      )
    ORDER BY l.attempts ASC, l.created_at ASC
    LIMIT 1
    FOR UPDATE SKIP LOCKED;
    
    IF v_lead_id IS NULL THEN
        RETURN;
    END IF;
    
    -- Mark as in-progress
    UPDATE leads
    SET status = 'calling',
        attempts = attempts + 1,
        last_called = NOW()
    WHERE id = v_lead_id;
    
    -- Return the lead
    RETURN QUERY
    SELECT l.id, l.phone, l.firstname, l.lastname, l.name, l.company
    FROM leads l
    WHERE l.id = v_lead_id;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- FUNCTION: Cleanup stale active calls
-- ============================================================================

CREATE OR REPLACE FUNCTION cleanup_stale_calls(stale_threshold INTERVAL DEFAULT '5 minutes')
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM active_calls
    WHERE last_heartbeat < NOW() - stale_threshold;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- PARTITIONING FOR call_history (optional, for very high volume)
-- ============================================================================

-- Uncomment for production with >1M calls/month:
-- CREATE TABLE call_history_template (LIKE call_history INCLUDING ALL);
-- ALTER TABLE call_history_template ADD PRIMARY KEY (id, created_at);
-- 
-- CREATE TABLE call_history PARTITION OF call_history_template
--     FOR VALUES FROM (MINVALUE) TO (MAXVALUE);

-- ============================================================================
-- ROLE-BASED ACCESS (production security)
-- ============================================================================

-- Application user with limited privileges
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ringai_app') THEN
        CREATE ROLE ringai_app WITH LOGIN PASSWORD 'CHANGE_ME_IN_PRODUCTION';
    END IF;
END
$$;

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO ringai_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO ringai_app;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO ringai_app;

-- Read-only user for analytics
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ringai_readonly') THEN
        CREATE ROLE ringai_readonly WITH LOGIN PASSWORD 'CHANGE_ME_IN_PRODUCTION';
    END IF;
END
$$;

GRANT SELECT ON ALL TABLES IN SCHEMA public TO ringai_readonly;
