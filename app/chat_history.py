"""
Ephemeral chat history management.
"""

from collections import deque
from typing import List, Dict
from datetime import datetime

from app.config import HISTORY_LENGTH
from app.logger import StepLogger

logger = StepLogger(__name__)


class ChatHistory:
    """Manages ephemeral chat history (last X messages)."""

    def __init__(self, max_length: int = HISTORY_LENGTH):
        self.max_length = max_length
        self.history = deque(maxlen=max_length)
        logger.info(f"Chat history initialized (max {max_length} messages)")

    def add_message(self, role: str, content: str):
        """Add a message to history."""
        message = {
            'role': role,
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        self.history.append(message)
        logger.debug(f"Added {role} message: {content[:50]}...")

    def get_recent_messages(self, count: int = None) -> List[Dict]:
        """Get recent messages (most recent first)."""
        if count is None or count > len(self.history):
            count = len(self.history)
        return list(self.history)[-count:]

    def get_formatted_history(self, count: int = None) -> str:
        """Format history for prompt injection."""
        messages = self.get_recent_messages(count)
        if not messages:
            return "No recent conversation history."

        formatted = "Recent conversation:\n"
        for msg in messages:
            role = "User" if msg['role'] == 'user' else "Assistant"
            formatted += f"{role}: {msg['content']}\n"

        logger.debug(f"Formatted history with {len(messages)} messages")
        return formatted

    def clear(self):
        """Clear all history."""
        self.history.clear()
        logger.info("Chat history cleared")

    def get_stats(self) -> Dict:
        """Get history statistics."""
        return {
            'current_size': len(self.history),
            'max_size': self.max_length,
            'oldest_timestamp': self.history[0]['timestamp'] if self.history else None,
            'newest_timestamp': self.history[-1]['timestamp'] if self.history else None
        }