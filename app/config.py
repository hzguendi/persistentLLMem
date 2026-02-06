"""
Configuration for the persistent memory LLM demo.
All tunable parameters are centralized here.
"""

import os

# LLM and Embeddings
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")

# Database
DB_PATH = "/app/db/memory.db"  # Mounted volume path inside container

# Memory settings
ENABLE_PERSISTENT_MEMORY = os.getenv("ENABLE_PERSISTENT_MEMORY", "true").lower() == "true"
ENABLE_BAD_MEMORY_MODE = os.getenv("ENABLE_BAD_MEMORY_MODE", "false").lower() == "true"
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.75"))
MAX_MEMORIES_RETURNED = int(os.getenv("MAX_MEMORIES_RETURNED", "5"))

# Chat history
HISTORY_LENGTH = int(os.getenv("HISTORY_LENGTH", "5"))

# Memory eviction
EVICTION_ENABLED = os.getenv("EVICTION_ENABLED", "true").lower() == "true"
MAX_MEMORY_AGE_DAYS = int(os.getenv("MAX_MEMORY_AGE_DAYS", "30"))
MIN_IMPORTANCE = int(os.getenv("MIN_IMPORTANCE", "1"))

# Memory consent
CONSENT_REQUIRED = os.getenv("CONSENT_REQUIRED", "true").lower() == "true"
MIN_SIGNAL_COUNT = int(os.getenv("MIN_SIGNAL_COUNT", "2"))

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

# Allowed memory types
MEMORY_TYPES = ["preference", "profile", "goal", "project", "fact", "name"]