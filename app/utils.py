"""
Utility functions for the memory system.
"""

import json
import re
from typing import Any, Optional


def safe_json_parse(text: str) -> Optional[Any]:
    """Safely parse JSON from text, handling common formatting issues."""
    try:
        # Try direct parse first
        return json.loads(text)
    except json.JSONDecodeError:
        # Try extracting JSON from markdown code blocks
        json_match = re.search(r'```(?:json)?\s*(.*?)\s*```', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Try finding any JSON object
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass

    return None


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


def validate_memory_dict(memory: dict) -> bool:
    """Validate extracted memory dictionary."""
    required_keys = {"memory_type", "content", "importance"}
    if not all(key in memory for key in required_keys):
        return False

    # Normalize memory type (handle pipe-separated combinations)
    memory_type = memory["memory_type"]
    if "|" in memory_type:
        # Take the first part that matches allowed types
        for part in memory_type.split("|"):
            if part.strip() in ["preference", "profile", "goal", "project", "fact", "name", "none"]:
                memory_type = part.strip()
                break
        # Update the dict with normalized type
        memory["memory_type"] = memory_type

    if memory["memory_type"] not in ["preference", "profile", "goal", "project", "fact", "name", "none"]:
        return False

    if not isinstance(memory["content"], str) or not memory["content"].strip():
        return False

    if not isinstance(memory["importance"], int) or not (1 <= memory["importance"] <= 5):
        return False

    return True