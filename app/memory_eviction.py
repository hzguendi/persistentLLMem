"""
Memory eviction policy implementation.
"""

from datetime import datetime, timedelta
from typing import List, Dict

from app.config import EVICTION_ENABLED, MAX_MEMORY_AGE_DAYS, MIN_IMPORTANCE
from app.memory_store import MemoryStore
from app.logger import StepLogger

logger = StepLogger(__name__)


class MemoryEvictor:
    """Handles memory eviction based on age and importance."""

    def __init__(
        self,
        memory_store: MemoryStore,
        enabled: bool = EVICTION_ENABLED,
        max_age_days: int = MAX_MEMORY_AGE_DAYS,
        min_importance: int = MIN_IMPORTANCE
    ):
        self.memory_store = memory_store
        self.enabled = enabled
        self.max_age_days = max_age_days
        self.min_importance = min_importance

    def run_eviction(self):
        """Run eviction if enabled."""
        if not self.enabled:
            logger.info("Memory eviction is disabled")
            return

        logger.step(
            "Memory eviction",
            f"Running eviction policy (age > {self.max_age_days}d, importance < {self.min_importance})"
        )
        self.memory_store.evict_old_memories(self.max_age_days, self.min_importance)

    def analyze_memories(self) -> Dict:
        """Analyze memory store for eviction candidates."""
        all_memories = self.memory_store.get_all_memories()
        now = datetime.utcnow()

        candidates = []
        for mem in all_memories:
            created_at = datetime.fromisoformat(mem['created_at'])
            age_days = (now - created_at).days
            importance = mem['importance']

            if age_days > self.max_age_days and importance < self.min_importance:
                candidates.append({
                    'id': mem['id'],
                    'content': mem['content'],
                    'age_days': age_days,
                    'importance': importance
                })

        return {
            'total_memories': len(all_memories),
            'candidates': candidates,
            'max_age_days': self.max_age_days,
            'min_importance': self.min_importance
        }