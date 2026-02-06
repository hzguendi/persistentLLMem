"""
Semantic memory search with optional bad memory injection.
"""

from typing import List, Dict, Optional
import random

from app.config import ENABLE_BAD_MEMORY_MODE, SIMILARITY_THRESHOLD, MAX_MEMORIES_RETURNED
from app.embeddings import EmbeddingClient
from app.memory_store import MemoryStore
from app.logger import StepLogger

logger = StepLogger(__name__)


class MemorySearcher:
    """Handles semantic memory search with optional failure modes."""

    def __init__(
        self,
        memory_store: MemoryStore,
        embedding_client: EmbeddingClient,
        enable_bad_memory_mode: bool = ENABLE_BAD_MEMORY_MODE,
        similarity_threshold: float = SIMILARITY_THRESHOLD,
        max_memories: int = MAX_MEMORIES_RETURNED
    ):
        self.memory_store = memory_store
        self.embedding_client = embedding_client
        self.enable_bad_memory_mode = enable_bad_memory_mode
        self.similarity_threshold = similarity_threshold
        self.max_memories = max_memories

    def search_relevant_memories(self, query: str) -> List[Dict]:
        """Search for memories relevant to the query.

        Args:
            query: User message or context

        Returns:
            List of relevant memories with similarity scores
        """
        logger.step("Memory search", f"Searching memories for query: {query[:50]}...")

        # Generate embedding for query
        query_embedding = self.embedding_client.generate_embedding(query)

        # Perform semantic search
        memories = self.memory_store.search_similar(
            query_embedding,
            limit=self.max_memories,
            threshold=self.similarity_threshold
        )

        # Apply bad memory mode if enabled
        if self.enable_bad_memory_mode and memories:
            memories = self._inject_bad_memory(memories, query)

        # Format for prompt injection
        formatted = []
        for mem in memories:
            formatted.append({
                'type': mem['memory_type'],
                'content': mem['content'],
                'similarity': mem['similarity']
            })

        logger.info(f"  Returning {len(formatted)} memories")
        return formatted

    def _inject_bad_memory(self, memories: List[Dict], query: str) -> List[Dict]:
        """Inject irrelevant memory to demonstrate degradation."""
        logger.warning("  BAD MEMORY MODE ACTIVE: Injecting irrelevant memory")

        # Create a completely irrelevant memory
        bad_memory = {
            'memory_type': random.choice(['preference', 'fact']),
            'content': "User loves pineapple on pizza (this is an irrelevant injected memory)",
            'similarity': 0.1  # Low similarity to highlight irrelevance
        }

        # Insert at random position
        insert_pos = random.randint(0, len(memories))
        memories.insert(insert_pos, bad_memory)

        logger.info(f"  Injected bad memory at position {insert_pos}: {bad_memory['content']}")
        return memories

    def format_memories_for_prompt(self, memories: List[Dict]) -> str:
        """Format memories for injection into prompt."""
        if not memories:
            return "No persistent memories."

        formatted = "Persistent memories about you:\n"
        for i, mem in enumerate(memories, 1):
            formatted += f"{i}. [{mem['type']}] {mem['content']}\n"

        return formatted