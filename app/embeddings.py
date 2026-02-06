"""
Embedding generation using Ollama's embedding models.
"""

import requests
import json
import logging
from typing import List

from app.config import OLLAMA_BASE_URL, EMBEDDING_MODEL
from app.logger import StepLogger

logger = StepLogger(__name__)


class EmbeddingClient:
    """Client for generating embeddings via Ollama."""

    def __init__(self, base_url: str = OLLAMA_BASE_URL, model: str = EMBEDDING_MODEL):
        self.base_url = base_url
        self.model = model

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding vector for given text.

        Args:
            text: Input text to embed

        Returns:
            Embedding vector as list of floats

        Raises:
            RuntimeError: If embedding generation fails
        """
        logger.step("Embedding generation", f"Generating embedding for: {text[:50]}...")

        try:
            response = requests.post(
                f"{self.base_url}/v1/embeddings",
                json={
                    "model": self.model,
                    "input": text
                },
                timeout=30
            )
            response.raise_for_status()
            result = response.json()
            # Extract embedding from OpenAI-compatible response format
            # Expected format: {"data": [{"embedding": [float, ...], ...}], ...}
            embedding = []
            if isinstance(result, dict) and "data" in result:
                data = result["data"]
                if isinstance(data, list) and len(data) > 0:
                    first_item = data[0]
                    if isinstance(first_item, dict) and "embedding" in first_item:
                        embedding = first_item["embedding"]

            if not embedding:
                raise ValueError("Empty embedding returned or invalid response format")

            logger.info(f"  Embedding length: {len(embedding)}")
            return embedding

        except requests.exceptions.ConnectionError:
            logger.error(f"Cannot connect to Ollama at {self.base_url}")
            raise RuntimeError(
                f"Ollama embedding service unavailable at {self.base_url}. "
                "Ensure Ollama is running locally and accessible."
            )
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise RuntimeError(f"Failed to generate embedding: {e}")

    def batch_embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts (sequential)."""
        return [self.generate_embedding(text) for text in texts]