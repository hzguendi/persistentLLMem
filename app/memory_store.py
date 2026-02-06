"""
SQLite persistent memory store.
Handles schema, inserts, searches, and evictions.
"""

import sqlite3
import json
import logging
from typing import List, Tuple, Optional, Any
from datetime import datetime, timedelta

from app.config import DB_PATH, MEMORY_TYPES
from app.logger import StepLogger

logger = StepLogger(__name__)


class MemoryStore:
    """SQLite store for persistent memories."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self.conn = None
        self._init_db()

    def _init_db(self):
        """Initialize database connection and create tables if needed."""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        """Create memories table if it doesn't exist."""
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                memory_type TEXT NOT NULL,
                content TEXT NOT NULL,
                embedding BLOB NOT NULL,
                importance INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        self.conn.commit()
        logger.info("Database initialized")

    def insert_memory(
        self,
        memory_type: str,
        content: str,
        embedding: List[float],
        importance: int = 1
    ) -> int:
        """Insert a new memory record.

        Args:
            memory_type: One of MEMORY_TYPES
            content: Memory text
            embedding: Vector embedding as list of floats
            importance: Importance score (1-5)

        Returns:
            Inserted memory ID
        """
        if memory_type not in MEMORY_TYPES:
            raise ValueError(f"Invalid memory_type: {memory_type}")

        # Convert embedding to JSON blob
        embedding_blob = json.dumps(embedding).encode('utf-8')

        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO memories (memory_type, content, embedding, importance, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            memory_type,
            content,
            embedding_blob,
            importance,
            datetime.utcnow().isoformat()
        ))
        logger.debug(f"  SQL INSERT: memory_type={memory_type}, content={content[:30]}..., importance={importance}")
        self.conn.commit()
        memory_id = cursor.lastrowid

        logger.step(
            "Memory write",
            f"Inserted memory ID {memory_id}",
            {"type": memory_type, "content": content[:50] + "..." if len(content) > 50 else content}
        )
        return memory_id

    def search_similar(
        self,
        query_embedding: List[float],
        limit: int = 5,
        threshold: float = 0.75
    ) -> List[dict]:
        """Find memories similar to query embedding using cosine similarity.

        Args:
            query_embedding: Embedding vector to compare against
            limit: Maximum number of results
            threshold: Minimum similarity score (0-1)

        Returns:
            List of memories with similarity scores
        """
        # SQLite doesn't have built-in vector operations, so we'll compute cosine similarity
        # using a Python function via SQLite's custom functions.
        # For simplicity and performance, we'll load all memories and compute in Python.
        # This is fine for a demo with limited memory count.
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id, memory_type, content, embedding, importance, created_at
            FROM memories
        """)
        rows = cursor.fetchall()
        logger.debug(f"  SQL SELECT fetched {len(rows)} rows")

        # Deserialize embeddings and compute similarities
        memories = []
        for row in rows:
            embedding = json.loads(row['embedding'])
            similarity = self._cosine_similarity(query_embedding, embedding)
            if similarity >= threshold:
                memories.append({
                    'id': row['id'],
                    'memory_type': row['memory_type'],
                    'content': row['content'],
                    'similarity': similarity,
                    'importance': row['importance'],
                    'created_at': row['created_at']
                })

        # Sort by similarity descending
        memories.sort(key=lambda x: x['similarity'], reverse=True)
        results = memories[:limit]

        # Log the search
        logger.step(
            "Memory search",
            f"Found {len(results)} memories above threshold {threshold}",
            {"query_embedding_length": len(query_embedding), "total_memories": len(rows)}
        )
        for mem in results:
            logger.info(f"  - score={mem['similarity']:.2f} | {mem['memory_type']} | {mem['content'][:50]}...")

        return results

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Compute cosine similarity between two vectors."""
        if len(vec1) != len(vec2):
            raise ValueError("Vectors must have same length")

        dot = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(a * a for a in vec1) ** 0.5
        norm2 = sum(b * b for b in vec2) ** 0.5

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot / (norm1 * norm2)

    def evict_old_memories(self, max_age_days: int = 30, min_importance: int = 1):
        """Evict memories older than max_age_days with importance below min_importance."""
        cursor = self.conn.cursor()
        cutoff_date = (datetime.utcnow() - timedelta(days=max_age_days)).isoformat()

        cursor.execute("""
            DELETE FROM memories
            WHERE created_at < ? AND importance < ?
        """, (cutoff_date, min_importance))
        logger.debug(f"  SQL DELETE: cutoff_date={cutoff_date}, min_importance={min_importance}")

        deleted_count = cursor.rowcount
        self.conn.commit()

        if deleted_count > 0:
            logger.step(
                "Memory eviction",
                f"Evicted {deleted_count} memories",
                {"cutoff_date": cutoff_date, "min_importance": min_importance}
            )

    def get_all_memories(self) -> List[dict]:
        """Get all memories for debugging."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id, memory_type, content, importance, created_at
            FROM memories
            ORDER BY created_at DESC
        """)
        return [dict(row) for row in cursor.fetchall()]

    def delete_memory(self, memory_id: int):
        """Delete a specific memory (for demo purposes)."""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        self.conn.commit()
        logger.info(f"Deleted memory ID {memory_id}")

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def __del__(self):
        self.close()