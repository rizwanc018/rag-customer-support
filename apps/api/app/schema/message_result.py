from app.db.models.conversation import ConversationStatus
from app.db.models.message import Message
from pydantic import BaseModel


class CreateMessageResult(BaseModel):
    customer_message: Message
    assistant_message: Message | None = None
    conversation_status: ConversationStatus
