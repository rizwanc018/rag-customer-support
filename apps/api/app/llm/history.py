import json
from collections.abc import Sequence
from functools import lru_cache

import tiktoken
from app.db.models.message import Message
from app.llm.schemas.conversation_history import (
    ConversationMessage,
)


def build_conversation_history(
    messages: Sequence[Message],
) -> list[ConversationMessage]:
    history: list[ConversationMessage] = []

    for message in messages:
        if message.sender_type == "customer":
            role = "user"
        elif message.sender_type == "assistant":
            role = "assistant"
        else:
            continue

        history.append(
            ConversationMessage(
                role=role,
                content=message.content,
            )
        )

    return history


@lru_cache(maxsize=1)
def get_history_encoding() -> tiktoken.Encoding:
    return tiktoken.get_encoding("o200k_base")


def count_history_tokens(
    messages: Sequence[ConversationMessage],
) -> int:
    serialized_history = json.dumps(
        [message.model_dump() for message in messages],
        ensure_ascii=False,
    )

    encoding = get_history_encoding()

    return len(encoding.encode_ordinary(serialized_history))


def trim_conversation_history(
    messages: Sequence[ConversationMessage],
    max_messages: int,
    max_tokens: int,
) -> list[ConversationMessage]:
    if max_messages < 1:
        raise ValueError("max_messages must be positive")

    if max_tokens < 1:
        raise ValueError("max_tokens must be positive")

    history = list(messages[-max_messages:])

    while history:
        if count_history_tokens(history) <= max_tokens:
            return history

        history.pop(0)

    return []
