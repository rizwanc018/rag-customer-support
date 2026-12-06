class ConversationError(Exception):
    """Base class for conversation business-rule errors."""


class ConversationNotFoundError(ConversationError):
    def __init__(self) -> None:
        super().__init__("Conversation not found")


class ConversationNotAcceptingMessagesError(ConversationError):
    def __init__(self) -> None:
        super().__init__("Conversation is not accepting customer messages")
