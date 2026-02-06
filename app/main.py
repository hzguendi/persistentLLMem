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

from app.colors import COLORS, color_text

# Helper functions for colored output (using imported COLORS)
def bold(text: str) -> str:
    return color_text(text, COLORS["BOLD"])

def underline(text: str) -> str:
    return color_text(text, COLORS["UNDERLINE"])

def green(text: str) -> str:
    return color_text(text, COLORS["GREEN"])

def blue(text: str) -> str:
    return color_text(text, COLORS["BLUE"])

def cyan(text: str) -> str:
    return color_text(text, COLORS["CYAN"])

def yellow(text: str) -> str:
    return color_text(text, COLORS["YELLOW"])

def red(text: str) -> str:
    return color_text(text, COLORS["RED"])

def magenta(text: str) -> str:
    return color_text(text, COLORS["MAGENTA"])

def dim(text: str) -> str:
    return color_text(text, COLORS["DIM"])

def print_header(text: str) -> None:
    """Print a formatted header."""
    print(f"\n{color_text(text, COLORS['BOLD'], COLORS['CYAN'], COLORS['UNDERLINE'])}")

def print_success(text: str) -> None:
    """Print success message."""
    print(color_text(text, COLORS['BOLD'], COLORS['GREEN']))

def print_warning(text: str) -> None:
    """Print warning message."""
    print(color_text(text, COLORS['BOLD'], COLORS['YELLOW']))

def print_error(text: str) -> None:
    """Print error message."""
    print(color_text(text, COLORS['BOLD'], COLORS['RED']))

def print_info(text: str) -> None:
    """Print informational message."""
    print(color_text(text, COLORS['CYAN']))

def print_debug(text: str) -> None:
    """Print debug message (dim)."""
    print(color_text(text, COLORS["DIM"]))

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
        logger.debug(f"  User message added to history: {user_input[:100]}{'...' if len(user_input) > 100 else ''}")

        # 2. Search relevant memories (if enabled)
        persistent_memories_text = None
        if self.enable_persistent_memory:
            relevant_memories = self.memory_searcher.search_relevant_memories(user_input)
            logger.debug(f"  Found {len(relevant_memories)} relevant memories")
            persistent_memories_text = self.memory_searcher.format_memories_for_prompt(relevant_memories)
            logger.debug(f"  Formatted memories: {persistent_memories_text[:200] if persistent_memories_text else 'None'}{'...' if persistent_memories_text and len(persistent_memories_text) > 200 else ''}")
        else:
            logger.info("Persistent memory bypassed (disabled)")

        # 3. Get chat history for prompt
        chat_history_text = self.chat_history.get_formatted_history()
        logger.debug(f"  Chat history: {chat_history_text[:200] if chat_history_text else 'None'}{'...' if chat_history_text and len(chat_history_text) > 200 else ''}")

        # 4. Build prompt
        prompt = self.prompt_builder.build_prompt(
            user_message=user_input,
            persistent_memories=persistent_memories_text,
            chat_history=chat_history_text
        )
        logger.debug(f"  Prompt built, length: {len(prompt)}")

        # 5. Generate response
        assistant_response = self.llm_client.generate_response(prompt)
        logger.debug(f"  Generated response length: {len(assistant_response)}")

        # 6. Add assistant response to history
        self.chat_history.add_message("assistant", assistant_response)
        logger.debug(f"  Assistant response added to history")

        # 7. Extract and store memory (if enabled)
        if self.enable_persistent_memory:
            self._extract_and_store_memory(user_input, assistant_response)

        return assistant_response

    def _extract_and_store_memory(self, user_input: str, assistant_response: str):
        """Extract memory from conversation and store if valid."""
        # Combine recent conversation for extraction
        recent_conversation = f"User: {user_input}\nAssistant: {assistant_response}"
        logger.debug(f"  Recent conversation for extraction: {recent_conversation[:200]}{'...' if len(recent_conversation) > 200 else ''}")

        # Extract memory using LLM
        extracted = self.llm_client.extract_memory(recent_conversation)
        if not extracted:
            logger.debug("  No memory extracted")
            return

        logger.debug(f"  Extracted memory: {extracted}")

        # Apply validation and consent rules
        should_store = self.memory_extractor.should_store_memory(extracted, recent_conversation)
        if not should_store:
            logger.info("Memory extraction rejected (validation or consent)")
            return
        logger.debug("  Memory validation/consent passed")

        # Generate embedding and store
        try:
            embedding = self.embedding_client.generate_embedding(extracted["content"])
            logger.debug(f"  Embedding generated, length: {len(embedding)}")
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
        print("\n" + color_text("=" * 60, COLORS["CYAN"], COLORS["BOLD"]))
        print_header("Persistent Memory LLM Demo")
        print(color_text("=" * 60, COLORS["CYAN"], COLORS["BOLD"]))

        # Status indicators
        memory_status = "ENABLED" if self.enable_persistent_memory else "DISABLED"
        memory_color = COLORS["GREEN"] if self.enable_persistent_memory else COLORS["RED"]
        print(f"{color_text('Persistent memory:', COLORS['BOLD'])} {color_text(memory_status, memory_color, COLORS['BOLD'])}")

        bad_memory_status = "ENABLED" if ENABLE_BAD_MEMORY_MODE else "DISABLED"
        bad_memory_color = COLORS["YELLOW"] if ENABLE_BAD_MEMORY_MODE else COLORS["GREEN"]
        print(f"{color_text('Bad memory mode:', COLORS['BOLD'])} {color_text(bad_memory_status, bad_memory_color, COLORS['BOLD'])}")

        print_info("Type 'exit' to quit, 'clear' to clear chat history")
        print(color_text("=" * 60, COLORS["CYAN"], COLORS["BOLD"]))

        while True:
            try:
                user_input = input(f"\n{color_text('You:', COLORS['BOLD'], COLORS['GREEN'])} ").strip()

                if not user_input:
                    continue

                if user_input.lower() == "exit":
                    print_success("Goodbye!")
                    break

                if user_input.lower() == "clear":
                    self.chat_history.clear()
                    print_success("Chat history cleared")
                    continue

                # Process message
                response = self.process_message(user_input)
                print(f"\n{color_text('Assistant:', COLORS['BOLD'], COLORS['CYAN'])} {response}")

            except KeyboardInterrupt:
                print_warning("\n\nInterrupted by user")
                break
            except Exception as e:
                logger.error(f"Error in chat loop: {e}")
                print_error(f"\nError: {e}. Please try again.")

        # Cleanup
        self.memory_store.close()


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully."""
    print_info("\n\nExiting gracefully...")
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
        print_error(f"\nFatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()