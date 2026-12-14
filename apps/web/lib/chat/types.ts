export type SenderType = "customer" | "assistant" | "agent" | "system";

export type ConversationStatus =
    "ai_active" | "waiting_for_human" | "assigned" | "human_active" | "resolved" | "closed";

/** A product the assistant's answer relied on, shown as a card under the message. */
export interface ChatProduct {
    id: string;
    name: string;
    category: string | null;
    price_paise: number;
    currency: string;
}

export interface ChatMessage {
    id: string;
    conversation_id: string;
    sender_type: SenderType;
    content: string;
    created_at: string;
    /** Only present on assistant messages that cite products. */
    products?: ChatProduct[];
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
    /** Reveal the product cards one by one. Set only on a reply that just finished streaming. */
    animateProducts?: boolean;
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
