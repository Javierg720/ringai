#!/bin/bash
# Database backup script for Sonus AI
# Run via cron every 4 hours:
# 0 */4 * * * /home/ubuntu/Desktop/sonus/sonus_ai/scripts/backup_db.sh
#
# This script:
# 1. Checkpoints the WAL file to ensure consistent backup
# 2. Copies the database to a timestamped backup file
# 3. Maintains the last 30 backups, removing older ones

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
DB_PATH="$PROJECT_DIR/data/sonus.db"
BACKUP_DIR="$PROJECT_DIR/backups"
MAX_BACKUPS=30

# Ensure backup directory exists
mkdir -p "$BACKUP_DIR"

# Check if database exists
if [ ! -f "$DB_PATH" ]; then
    echo "Error: Database not found at $DB_PATH"
    exit 1
fi

# Generate timestamp for backup filename
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="$BACKUP_DIR/sonus_${TIMESTAMP}.db"

# Checkpoint WAL to ensure all data is in main database file
# TRUNCATE mode resets the WAL file after checkpoint
echo "Checkpointing WAL..."
sqlite3 "$DB_PATH" "PRAGMA wal_checkpoint(TRUNCATE);" 2>/dev/null || true

# Copy database to backup location
echo "Creating backup: $BACKUP_FILE"
cp "$DB_PATH" "$BACKUP_FILE"

# Also copy the WAL and SHM files if they exist (for completeness)
if [ -f "${DB_PATH}-wal" ]; then
    cp "${DB_PATH}-wal" "${BACKUP_FILE}-wal"
fi
if [ -f "${DB_PATH}-shm" ]; then
    cp "${DB_PATH}-shm" "${BACKUP_FILE}-shm"
fi

# Verify backup integrity
echo "Verifying backup integrity..."
if ! sqlite3 "$BACKUP_FILE" "PRAGMA integrity_check;" | grep -q "ok"; then
    echo "Warning: Backup integrity check failed"
    rm -f "$BACKUP_FILE" "${BACKUP_FILE}-wal" "${BACKUP_FILE}-shm"
    exit 1
fi

# Remove old backups, keeping only the last MAX_BACKUPS
echo "Cleaning up old backups..."
cd "$BACKUP_DIR"

# Count and remove excess backups (only .db files, not WAL/SHM)
BACKUP_COUNT=$(ls -1 sonus_*.db 2>/dev/null | wc -l)
if [ "$BACKUP_COUNT" -gt "$MAX_BACKUPS" ]; then
    REMOVE_COUNT=$((BACKUP_COUNT - MAX_BACKUPS))
    echo "Removing $REMOVE_COUNT old backup(s)..."
    
    # Get the oldest backups to remove
    ls -1t sonus_*.db | tail -n "$REMOVE_COUNT" | while read -r OLD_BACKUP; do
        echo "  Removing: $OLD_BACKUP"
        rm -f "$OLD_BACKUP" "${OLD_BACKUP}-wal" "${OLD_BACKUP}-shm"
    done
fi

echo "Backup completed successfully: $BACKUP_FILE"
echo "Total backups: $(ls -1 sonus_*.db 2>/dev/null | wc -l)"
