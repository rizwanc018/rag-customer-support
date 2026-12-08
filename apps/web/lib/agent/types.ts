import type { ConversationResponse } from "../chat/types";

export interface Agent {
    id: string;
    name: string;
    is_active: boolean;
    created_at: string;
}

export interface AgentConversation extends ConversationResponse {
    assigned_agent_id: string | null;
    customer_id: string | null;
}
