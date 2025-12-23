#!/bin/bash
# Sync Python files to AWS server
# Usage: ./sync_to_aws.sh [--dry-run]

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
KEY_FILE="$PROJECT_DIR/keypair.pem"
REMOTE_HOST="ubuntu@3.151.198.109"
REMOTE_PATH="/opt/dialer/"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Parse arguments
DRY_RUN=""
if [ "$1" == "--dry-run" ]; then
    DRY_RUN="--dry-run"
    echo -e "${YELLOW}=== DRY RUN MODE - No changes will be made ===${NC}"
fi

# Check if keypair exists
if [ ! -f "$KEY_FILE" ]; then
    echo -e "${RED}Error: SSH key not found at $KEY_FILE${NC}"
    exit 1
fi

# Ensure correct permissions on key file
chmod 600 "$KEY_FILE"

# SSH options
SSH_OPTS="-i $KEY_FILE -o StrictHostKeyChecking=no -o ConnectTimeout=10"

# Rsync exclude patterns
EXCLUDES="--exclude=__pycache__ --exclude=.git --exclude=venv --exclude=*.pyc --exclude=.venv --exclude=env --exclude=.opencode --exclude=.claude --exclude=node_modules --exclude=*.json --exclude=*.txt --exclude=*.md --exclude=*.pdf --exclude=*.zip --exclude=*.tar.gz --exclude=*.bak --exclude=*.backup --exclude=tmp_* --exclude=cloverseo --exclude=capclover_site --exclude=Prompt-Perfecter --exclude=tmp_ring --exclude=assets --exclude=models --exclude=*.pem --exclude=*.key"

echo -e "${GREEN}=== Sonus AI Sync to AWS ===${NC}"
echo "Source: $PROJECT_DIR"
echo "Destination: $REMOTE_HOST:$REMOTE_PATH"
echo ""

# Show diff of changed files
echo -e "${YELLOW}=== Files to be synced ===${NC}"
rsync -avzn --itemize-changes \
    $EXCLUDES \
    --include="*/" \
    --include="*.py" \
    --exclude="*" \
    -e "ssh $SSH_OPTS" \
    "$PROJECT_DIR/" "$REMOTE_HOST:$REMOTE_PATH" 2>/dev/null | grep -E "^[<>ch]" || echo "No changes detected"

echo ""

# If dry run, exit here
if [ -n "$DRY_RUN" ]; then
    echo -e "${YELLOW}=== Dry run complete - no files were transferred ===${NC}"
    exit 0
fi

# Confirm sync
read -p "Proceed with sync? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Sync cancelled"
    exit 0
fi

# Perform actual sync
echo -e "${GREEN}=== Syncing files ===${NC}"
rsync -avz --progress \
    $EXCLUDES \
    --include="*/" \
    --include="*.py" \
    --exclude="*" \
    -e "ssh $SSH_OPTS" \
    "$PROJECT_DIR/" "$REMOTE_HOST:$REMOTE_PATH"

echo ""
echo -e "${GREEN}=== Sync complete ===${NC}"

# Restart services on remote
echo -e "${YELLOW}=== Restarting services on remote ===${NC}"

echo "Restarting dialer service..."
ssh $SSH_OPTS "$REMOTE_HOST" "sudo systemctl restart dialer" && \
    echo -e "${GREEN}Dialer service restarted${NC}" || \
    echo -e "${RED}Failed to restart dialer service${NC}"

echo "Restarting streamlit..."
ssh $SSH_OPTS "$REMOTE_HOST" "sudo systemctl restart streamlit" && \
    echo -e "${GREEN}Streamlit service restarted${NC}" || \
    echo -e "${RED}Failed to restart streamlit service${NC}"

echo ""
echo -e "${GREEN}=== All done! ===${NC}"
