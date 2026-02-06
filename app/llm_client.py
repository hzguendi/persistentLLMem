"""
LLM client for Ollama chat completions.
"""

import requests
import json
import logging
from typing import Dict, List, Optional

from app.config import OLLAMA_BASE_URL, LLM_MODEL
from app.logger import StepLogger

logger = StepLogger(__name__)


class LLMClient:
    """Client for LLM interactions via Ollama."""

    def __init__(self, base_url: str = OLLAMA_BASE_URL, model: str = LLM_MODEL):
        self.base_url = base_url
        self.model = model

    def generate_response(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """Generate LLM response.

        Args:
            prompt: User prompt
            system_prompt: Optional system instructions
            temperature: Sampling temperature

        Returns:
            Generated text

        Raises:
            RuntimeError: If LLM call fails
        """
        logger.step("LLM call", f"Generating response with model {self.model}")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "options": {"temperature": temperature}
                },
                timeout=60
            )
            response.raise_for_status()
            result = response.json()

            # Extract assistant message
            if "message" in result and "content" in result["message"]:
                assistant_response = result["message"]["content"]
            else:
                # Fallback for different response format
                assistant_response = result.get("response", "")

            logger.info(f"  Response length: {len(assistant_response)} characters")
            logger.debug(f"  Full response: {assistant_response[:200]}...")
            return assistant_response

        except requests.exceptions.ConnectionError:
            logger.error(f"Cannot connect to Ollama at {self.base_url}")
            raise RuntimeError(
                f"Ollama unavailable at {self.base_url}. "
                "Ensure Ollama is running locally with the specified model."
            )
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            raise RuntimeError(f"Failed to generate response: {e}")

    def extract_memory(self, conversation: str) -> Optional[Dict]:
        """Extract persistent memory from conversation using LLM.

        Args:
            conversation: Recent conversation context

        Returns:
            Structured memory dict or None if no memory found
        """
        logger.step("Memory extraction", "Extracting persistent memory from conversation")

        system_prompt = """
        You are a memory extraction system. Analyze the conversation and extract any
        persistent memories about the user that should be remembered long-term.

        Extract ONLY:
        - User preferences (likes, dislikes, habits)
        - User profile (traits, characteristics, recurring patterns)
        - User goals (long-term objectives, recurring tasks)
        - User projects (ongoing work, side projects)
        - Important facts (verifiable information about the user)

        DO NOT extract:
        - Transient tasks (one-off requests)
        - Sensitive personal information
        - Ephemeral conversation topics

        Return a JSON object with this structure:
        {
            "memory_type": "preference|profile|goal|project|fact",
            "content": "Clear description of the memory",
            "importance": 1-5 (5 = most important)
        }

        If no persistent memory should be stored, return {"memory_type": "none"}.
        """

        prompt = f"""
        Conversation to analyze:
        {conversation}

        Extract any persistent memory as JSON:
        """

        try:
            response = self.generate_response(prompt, system_prompt, temperature=0.1)
            # Extract JSON from response (might be wrapped in markdown code blocks)
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                memory = json.loads(json_str)
                if memory.get("memory_type") != "none":
                    logger.info(f"  Extracted memory: {memory}")
                    return memory
                else:
                    logger.info("  No persistent memory to store")
            else:
                logger.warning("  Could not parse JSON from extraction response")
        except Exception as e:
            logger.error(f"Memory extraction failed: {e}")

        return None