export type SenderType = "customer" | "assistant" | "agent" | "system";

export interface ChatMessage {
    id: string;
    conversation_id: string;
    sender_type: SenderType;
    content: string;
    metadata: Record<string, unknown>;
    created_at: string;
}

export interface VisitorSessionResponse {
    session_id: string;
    expires_at: string;
}

export interface ConversationResponse {
    id: string;
    visitor_session_id: string;
    status: string;
    created_at: string;
    updated_at: string;
}

export type MessageDeliveryStatus = "sending" | "sent" | "failed";

export interface ChatMessageView extends ChatMessage {
    delivery_status: MessageDeliveryStatus;
}
