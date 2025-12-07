"""
Memory Manager - Persistent rule storage for voice bot training.

Handles:
- Loading/saving rules from JSON files
- Hash verification for integrity
- Auto-backup on every change
- Rollback to any version
"""

import json
import os
import hashlib
from datetime import datetime
from typing import List, Dict, Optional
import logging

log = logging.getLogger(__name__)


class MemoryManager:
    """Manages persistent training rules for an agent."""

    def __init__(self, agent_id: str):
        """Initialize memory manager for an agent.

        Args:
            agent_id: Unique agent identifier
        """
        self.agent_id = agent_id
        self.path = f"agents/{agent_id}/memory.json"
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.rules: List[Dict] = self.load()
        log.info(
            f"MemoryManager initialized for agent {agent_id} with {len(self.rules)} rules"
        )

    def load(self) -> List[Dict]:
        """Load rules from JSON file with hash verification.

        Returns:
            List of rule dictionaries
        """
        if os.path.exists(self.path):
            try:
                with open(self.path, "r") as f:
                    data = json.load(f)

                # Verify hashes for integrity
                for r in data:
                    expected_hash = hashlib.sha256(r["rule"].encode()).hexdigest()
                    if r.get("hash") != expected_hash:
                        log.warning(
                            f"Hash mismatch in rule v{r.get('version')}, attempting recovery"
                        )
                        raise ValueError("corrupt hash")

                log.info(f"Loaded {len(data)} rules for agent {self.agent_id}")
                return data

            except Exception as e:
                log.error(f"Error loading memory.json: {e}")
                # Fallback to backup
                backup_path = self.path + ".bak"
                if os.path.exists(backup_path):
                    log.info(f"Recovering from backup: {backup_path}")
                    os.replace(backup_path, self.path)
                    with open(self.path, "r") as f:
                        return json.load(f)

        return []

    def save(self):
        """Save rules to JSON file with backup."""
        # Save main file
        with open(self.path, "w") as f:
            json.dump(self.rules, f, indent=2)

        # Save backup atomically
        backup_path = self.path + ".bak"
        with open(backup_path, "w") as f:
            json.dump(self.rules, f, indent=2)

        log.info(f"Saved {len(self.rules)} rules for agent {self.agent_id}")

    def add_rule(self, rule_text: str) -> int:
        """Add a new rule.

        Args:
            rule_text: The rule text to add

        Returns:
            The new version number
        """
        rule_text = rule_text.strip()
        new_rule = {
            "version": len(self.rules) + 1,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "rule": rule_text,
            "hash": hashlib.sha256(rule_text.encode()).hexdigest(),
        }
        self.rules.append(new_rule)
        self.save()
        log.info(
            f"Agent {self.agent_id}: Added rule v{new_rule['version']}: {rule_text[:50]}..."
        )
        return new_rule["version"]

    def revert_last(self) -> int:
        """Remove the last rule.

        Returns:
            Current version after revert
        """
        if self.rules:
            removed = self.rules.pop()
            self.save()
            log.info(f"Agent {self.agent_id}: Reverted rule v{removed['version']}")
        return len(self.rules)

    def revert_to_version(self, version: int) -> int:
        """Rollback to a specific version.

        Args:
            version: Target version number

        Returns:
            Current version after rollback
        """
        if 0 < version <= len(self.rules):
            removed_count = len(self.rules) - version
            self.rules = self.rules[:version]
            self.save()
            log.info(
                f"Agent {self.agent_id}: Rolled back to v{version}, removed {removed_count} rules"
            )
            return version
        return len(self.rules)

    def get_rules_text(self) -> str:
        """Get all rules as formatted text for prompt injection.

        Returns:
            Formatted string of all rules
        """
        if not self.rules:
            return ""
        return "\n".join(f"[Rule {r['version']}]: {r['rule']}" for r in self.rules)

    def get_rules_list(self) -> str:
        """Get rules as a speakable list.

        Returns:
            String suitable for TTS
        """
        if not self.rules:
            return "No rules active."
        return "; ".join(f"Rule {r['version']}: {r['rule']}" for r in self.rules)

    def get_current_version(self) -> int:
        """Get current version number.

        Returns:
            Number of rules (version)
        """
        return len(self.rules)
