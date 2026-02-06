"""
Prompt assembly with strict ordering.
"""

from typing import Optional

from app.logger import StepLogger

logger = StepLogger(__name__)


class PromptBuilder:
    """Builds final prompt following strict assembly order."""

    SYSTEM_INSTRUCTIONS = """You are a helpful assistant with access to persistent memory about the user.
Use the provided memories to personalize your responses when relevant.
If memories conflict with the current conversation, prioritize the current conversation.
Be natural and conversational."""

    def build_prompt(
        self,
        user_message: str,
        persistent_memories: Optional[str] = None,
        chat_history: Optional[str] = None
    ) -> str:
        """Assemble final prompt in strict order.

        Order:
        1. System instructions
        2. Persistent memory block
        3. Chat history (last X messages)
        4. Current user message

        Args:
            user_message: Current user input
            persistent_memories: Formatted persistent memories
            chat_history: Formatted chat history

        Returns:
            Assembled prompt
        """
        logger.step("Prompt assembly", "Building final prompt")

        prompt_parts = []

        # 1. System instructions
        prompt_parts.append(f"System: {self.SYSTEM_INSTRUCTIONS}\n")
        logger.debug("  Added system instructions")

        # 2. Persistent memory block
        if persistent_memories:
            prompt_parts.append(f"{persistent_memories}\n")
            logger.debug(f"  Added persistent memories: {persistent_memories[:50]}...")
        else:
            prompt_parts.append("No persistent memories available.\n")
            logger.debug("  Added 'no persistent memories' placeholder")

        # 3. Chat history
        if chat_history:
            prompt_parts.append(f"{chat_history}\n")
            logger.debug(f"  Added chat history: {len(chat_history)} chars")
        else:
            prompt_parts.append("No recent conversation history.\n")
            logger.debug("  Added 'no chat history' placeholder")

        # 4. Current user message
        prompt_parts.append(f"User: {user_message}\n")
        prompt_parts.append("Assistant:")

        final_prompt = "\n".join(prompt_parts)
        logger.info(f"  Final prompt length: {len(final_prompt)} characters")
        logger.debug(f"  Final prompt preview: {final_prompt[:200]}...")

        return final_prompt