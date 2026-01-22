"""Conversation memory management for the CAD agent."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

try:
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, BaseMessage

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    BaseMessage = Any


@dataclass
class ConversationTurn:
    """A single turn in the conversation."""

    role: str  # "user", "assistant", "system"
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: dict = field(default_factory=dict)


class ConversationMemory:
    """
    Manages conversation history for the CAD agent.

    Provides methods to add messages, retrieve context,
    and summarize conversation history.
    """

    def __init__(self, max_turns: int = 50):
        """
        Initialize conversation memory.

        Args:
            max_turns: Maximum number of turns to keep in memory.
        """
        self._turns: list[ConversationTurn] = []
        self.max_turns = max_turns

    def add_user_message(self, content: str, metadata: Optional[dict] = None) -> None:
        """Add a user message to memory."""
        self._add_turn("user", content, metadata)

    def add_assistant_message(self, content: str, metadata: Optional[dict] = None) -> None:
        """Add an assistant message to memory."""
        self._add_turn("assistant", content, metadata)

    def add_system_message(self, content: str, metadata: Optional[dict] = None) -> None:
        """Add a system message to memory."""
        self._add_turn("system", content, metadata)

    def _add_turn(self, role: str, content: str, metadata: Optional[dict] = None) -> None:
        """Internal method to add a turn."""
        turn = ConversationTurn(
            role=role,
            content=content,
            metadata=metadata or {},
        )
        self._turns.append(turn)

        # Trim if over max
        if len(self._turns) > self.max_turns:
            self._turns = self._turns[-self.max_turns :]

    def get_messages(self) -> list[BaseMessage]:
        """
        Get conversation as LangChain messages.

        Returns:
            List of BaseMessage objects.
        """
        if not LANGCHAIN_AVAILABLE:
            raise ImportError("langchain is required")

        messages = []
        for turn in self._turns:
            if turn.role == "user":
                messages.append(HumanMessage(content=turn.content))
            elif turn.role == "assistant":
                messages.append(AIMessage(content=turn.content))
            elif turn.role == "system":
                messages.append(SystemMessage(content=turn.content))

        return messages

    def get_last_n_turns(self, n: int) -> list[ConversationTurn]:
        """Get the last n turns."""
        return self._turns[-n:]

    def get_context_window(self, max_tokens: int = 4000) -> list[ConversationTurn]:
        """
        Get turns that fit within a token budget.

        Args:
            max_tokens: Maximum approximate tokens.

        Returns:
            List of recent turns within budget.
        """
        # Rough approximation: 4 chars per token
        char_budget = max_tokens * 4
        total_chars = 0
        result = []

        for turn in reversed(self._turns):
            turn_chars = len(turn.content)
            if total_chars + turn_chars > char_budget:
                break
            result.insert(0, turn)
            total_chars += turn_chars

        return result

    def clear(self) -> None:
        """Clear all conversation history."""
        self._turns = []

    def __len__(self) -> int:
        return len(self._turns)

    def get_summary(self) -> str:
        """Get a brief summary of the conversation."""
        if not self._turns:
            return "No conversation history."

        user_count = sum(1 for t in self._turns if t.role == "user")
        assistant_count = sum(1 for t in self._turns if t.role == "assistant")

        return f"Conversation: {user_count} user messages, {assistant_count} assistant messages"
