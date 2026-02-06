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
            request_json = {
                "model": self.model,
                "messages": messages,
                "options": {"temperature": temperature},
                "stream": False
            }
            logger.debug(f"  Request JSON: {request_json}")

            response = requests.post(
                f"{self.base_url}/api/chat",
                json=request_json,
                timeout=60
            )
            response.raise_for_status()
            logger.debug(f"  Response status: {response.status_code}")

            # Parse response - handle both single JSON object and streaming responses
            response_text = response.text
            logger.debug(f"  Response text (first 500 chars): {response_text[:500]}")
            result = None

            try:
                # Try to parse as single JSON object
                result = response.json()
                if isinstance(result, dict):
                    logger.debug(f"  Parsed result keys: {list(result.keys())}")
                else:
                    logger.debug(f"  Parsed result type: {type(result)}")
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse as single JSON: {e}. Trying to parse as streaming response...")

                # Try to parse as streaming response (multiple JSON objects, one per line)
                lines = response_text.strip().split('\n')
                parsed_objects = []
                for line in lines:
                    line = line.strip()
                    if line:
                        try:
                            obj = json.loads(line)
                            parsed_objects.append(obj)
                        except json.JSONDecodeError:
                            logger.warning(f"Failed to parse line as JSON: {line[:100]}...")

                if parsed_objects:
                    # Use the last object (should contain the complete response)
                    result = parsed_objects[-1]
                    logger.info(f"Parsed {len(parsed_objects)} streaming objects, using last one")
                    if isinstance(result, dict):
                        logger.debug(f"  Streamed result keys: {list(result.keys())}")
                    else:
                        logger.debug(f"  Streamed result type: {type(result)}")
                else:
                    raise RuntimeError(f"Could not parse response as JSON: {response_text[:200]}...")

            # Extract assistant message
            if result is None:
                raise RuntimeError("No valid JSON response found")

            # Try multiple possible response formats
            assistant_response = ""

            # 1. Standard Ollama format: {"message": {"content": "..."}}
            if "message" in result and isinstance(result["message"], dict) and "content" in result["message"]:
                assistant_response = result["message"]["content"]

            # 2. Alternative format: {"response": "..."}
            elif not assistant_response and "response" in result:
                assistant_response = result["response"]

            # 3. Direct content field: {"content": "..."}
            elif not assistant_response and "content" in result:
                assistant_response = result["content"]

            # 4. Check if result itself is a string (unlikely but possible)
            elif not assistant_response and isinstance(result, str):
                assistant_response = result

            # If still empty, log the result structure for debugging
            if not assistant_response:
                logger.warning(f"Could not extract response from result: {result}")
                assistant_response = ""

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
            "memory_type": One of: "preference", "profile", "goal", "project", "fact", "name",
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