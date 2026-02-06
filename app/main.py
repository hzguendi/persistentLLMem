"""
CLI entrypoint for persistent memory LLM demo.
"""

import sys
import signal
from typing import Optional

from app.config import (
    ENABLE_PERSISTENT_MEMORY,
    ENABLE_BAD_MEMORY_MODE,
    HISTORY_LENGTH
)
from app.logger import setup_logging, StepLogger
from app.memory_store import MemoryStore
from app.embeddings import EmbeddingClient
from app.llm_client import LLMClient
from app.memory_search import MemorySearcher
from app.memory_extract import MemoryExtractor
from app.memory_eviction import MemoryEvictor
from app.chat_history import ChatHistory
from app.prompt_builder import PromptBuilder

logger = StepLogger(__name__)


class ChatController:
    """Main controller orchestrating the chat loop."""

    def __init__(self):
        """Initialize all components."""
        logger.step("Initialization", "Starting chat controller")

        # Core components
        self.memory_store = MemoryStore()
        self.embedding_client = EmbeddingClient()
        self.llm_client = LLMClient()
        self.chat_history = ChatHistory(max_length=HISTORY_LENGTH)
        self.prompt_builder = PromptBuilder()

        # Memory components
        self.memory_searcher = MemorySearcher(
            memory_store=self.memory_store,
            embedding_client=self.embedding_client,
            enable_bad_memory_mode=ENABLE_BAD_MEMORY_MODE
        )
        self.memory_extractor = MemoryExtractor()
        self.memory_evictor = MemoryEvictor(memory_store=self.memory_store)

        # State
        self.enable_persistent_memory = ENABLE_PERSISTENT_MEMORY
        self.conversation_count = 0

        # Run initial eviction
        self.memory_evictor.run_eviction()

        logger.info(f"Persistent memory enabled: {self.enable_persistent_memory}")
        logger.info(f"Bad memory mode enabled: {ENABLE_BAD_MEMORY_MODE}")
        logger.info(f"History length: {HISTORY_LENGTH}")

    def process_message(self, user_input: str) -> str:
        """Process a user message through the full pipeline."""
        self.conversation_count += 1
        logger.step("Conversation", f"Processing message #{self.conversation_count}")

        # 1. Add user message to history
        self.chat_history.add_message("user", user_input)

        # 2. Search relevant memories (if enabled)
        persistent_memories_text = None
        if self.enable_persistent_memory:
            relevant_memories = self.memory_searcher.search_relevant_memories(user_input)
            persistent_memories_text = self.memory_searcher.format_memories_for_prompt(relevant_memories)
        else:
            logger.info("Persistent memory bypassed (disabled)")

        # 3. Get chat history for prompt
        chat_history_text = self.chat_history.get_formatted_history()

        # 4. Build prompt
        prompt = self.prompt_builder.build_prompt(
            user_message=user_input,
            persistent_memories=persistent_memories_text,
            chat_history=chat_history_text
        )

        # 5. Generate response
        assistant_response = self.llm_client.generate_response(prompt)

        # 6. Add assistant response to history
        self.chat_history.add_message("assistant", assistant_response)

        # 7. Extract and store memory (if enabled)
        if self.enable_persistent_memory:
            self._extract_and_store_memory(user_input, assistant_response)

        return assistant_response

    def _extract_and_store_memory(self, user_input: str, assistant_response: str):
        """Extract memory from conversation and store if valid."""
        # Combine recent conversation for extraction
        recent_conversation = f"User: {user_input}\nAssistant: {assistant_response}"

        # Extract memory using LLM
        extracted = self.llm_client.extract_memory(recent_conversation)
        if not extracted:
            return

        # Apply validation and consent rules
        if not self.memory_extractor.should_store_memory(extracted, recent_conversation):
            logger.info("Memory extraction rejected (validation or consent)")
            return

        # Generate embedding and store
        try:
            embedding = self.embedding_client.generate_embedding(extracted["content"])
            self.memory_store.insert_memory(
                memory_type=extracted["memory_type"],
                content=extracted["content"],
                embedding=embedding,
                importance=extracted["importance"]
            )
        except Exception as e:
            logger.error(f"Failed to store memory: {e}")

    def run_chat_loop(self):
        """Run interactive chat loop."""
        print("\n" + "=" * 60)
        print("Persistent Memory LLM Demo")
        print("=" * 60)
        print(f"Persistent memory: {'ENABLED' if self.enable_persistent_memory else 'DISABLED'}")
        print(f"Bad memory mode: {'ENABLED' if ENABLE_BAD_MEMORY_MODE else 'DISABLED'}")
        print("Type 'exit' to quit, 'clear' to clear chat history")
        print("=" * 60)

        while True:
            try:
                user_input = input("\nYou: ").strip()

                if not user_input:
                    continue

                if user_input.lower() == "exit":
                    print("Goodbye!")
                    break

                if user_input.lower() == "clear":
                    self.chat_history.clear()
                    print("Chat history cleared")
                    continue

                # Process message
                response = self.process_message(user_input)
                print(f"\nAssistant: {response}")

            except KeyboardInterrupt:
                print("\n\nInterrupted by user")
                break
            except Exception as e:
                logger.error(f"Error in chat loop: {e}")
                print(f"\nError: {e}. Please try again.")

        # Cleanup
        self.memory_store.close()


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully."""
    print("\n\nExiting gracefully...")
    sys.exit(0)


def main():
    """Main entry point."""
    signal.signal(signal.SIGINT, signal_handler)
    setup_logging()

    try:
        controller = ChatController()
        controller.run_chat_loop()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"\nFatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()