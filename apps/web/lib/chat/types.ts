export type SenderType = "customer" | "assistant" | "agent" | "system";

export type ConversationStatus =
    "ai_active" | "waiting_for_human" | "assigned" | "human_active" | "resolved" | "closed";

export interface ChatMessage {
    id: string;
    conversation_id: string;
    sender_type: SenderType;
    content: string;
    created_at: string;
}

export interface VisitorSessionResponse {
    session_id: string;
    expires_at: string;
}

export interface ConversationResponse {
    id: string;
    visitor_session_id: string;
    status: ConversationStatus;
    created_at: string;
    updated_at: string;
}

export interface CreateMessageResponse {
    customer_message: ChatMessage;
    assistant_message: ChatMessage | null;
    conversation_status: ConversationStatus;
}

export type MessageDeliveryStatus = "sending" | "sent" | "failed";

export interface ChatMessageView extends ChatMessage {
    delivery_status: MessageDeliveryStatus;
    /** Stable React key that survives the temp -> persisted id swap. */
    clientKey?: string;
}

export type StatusStage = "understanding" | "retrieving" | "generating";

export interface StatusEvent {
    stage: StatusStage;
    state: "started" | "done";
    intent?: string;
    search_query?: string | null;
    count?: number;
}

export interface StatusStep {
    stage: StatusStage;
    label: string;
    done: boolean;
}
