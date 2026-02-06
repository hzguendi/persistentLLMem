"""
Memory extraction logic with consent rules.
"""

from typing import Optional, Dict, List
from datetime import datetime

from app.config import CONSENT_REQUIRED, MIN_SIGNAL_COUNT, MEMORY_TYPES
from app.logger import StepLogger

logger = StepLogger(__name__)


class MemoryExtractor:
    """Handles memory extraction with consent rules."""

    def __init__(self, consent_required: bool = CONSENT_REQUIRED, min_signal_count: int = MIN_SIGNAL_COUNT):
        self.consent_required = consent_required
        self.min_signal_count = min_signal_count
        self.signal_tracker = {}  # Tracks potential memories across conversations

    def should_store_memory(
        self,
        extracted_memory: Dict,
        conversation_context: str
    ) -> bool:
        """Determine if a memory should be stored based on consent rules.

        Args:
            extracted_memory: Memory extracted by LLM
            conversation_context: Recent conversation

        Returns:
            True if memory should be stored
        """
        memory_type = extracted_memory.get("memory_type")
        content = extracted_memory.get("content", "")

        # Normalize memory type (handle pipe-separated combinations)
        if "|" in memory_type:
            # Take the first part that matches allowed types
            for part in memory_type.split("|"):
                if part.strip() in MEMORY_TYPES:
                    memory_type = part.strip()
                    break
            else:
                # If no valid part found, keep original for warning
                pass

        if memory_type not in MEMORY_TYPES:
            logger.warning(f"Invalid memory type: {memory_type}")
            return False

        # Check for explicit consent signals
        has_explicit_consent = self._check_explicit_consent(conversation_context, content)
        has_implicit_consent = self._check_implicit_consent(content)

        if self.consent_required and not has_explicit_consent and not has_implicit_consent:
            logger.info("  Consent check failed: no explicit or implicit consent")
            return False

        logger.info(f"  Consent check passed: explicit={has_explicit_consent}, implicit={has_implicit_consent}")
        return True

    def _check_explicit_consent(self, conversation: str, content: str) -> bool:
        """Check for explicit consent phrases in conversation."""
        # Simple keyword matching for demo
        consent_phrases = [
            "remember that",
            "don't forget",
            "i always",
            "i never",
            "i prefer",
            "i like",
            "i dislike",
            "i want to",
            "my goal is",
            "i'm working on"
        ]

        conversation_lower = conversation.lower()
        for phrase in consent_phrases:
            if phrase in conversation_lower:
                logger.info(f"  Found explicit consent phrase: '{phrase}'")
                return True
        return False

    def _check_implicit_consent(self, content: str) -> bool:
        """Check if similar content has been seen multiple times (implicit consent)."""
        # Simple tracking of content signals
        content_key = content.lower().strip()
        if content_key not in self.signal_tracker:
            self.signal_tracker[content_key] = {
                "count": 1,
                "first_seen": datetime.now()
            }
        else:
            self.signal_tracker[content_key]["count"] += 1

        count = self.signal_tracker[content_key]["count"]
        logger.info(f"  Signal count for '{content_key[:30]}...': {count}")

        if count >= self.min_signal_count:
            logger.info(f"  Implicit consent achieved (seen {count} times)")
            return True

        return False

    def reset_tracker(self):
        """Reset signal tracker (for testing)."""
        self.signal_tracker.clear()