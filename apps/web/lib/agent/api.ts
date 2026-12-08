import { supabase } from "../supabase/client";
import { ApiError } from "../chat/api";
import type { ChatMessage } from "../chat/types";
import type { Agent, AgentConversation } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL;

const agentApiRequest = async <T>(path: string, options: RequestInit = {}): Promise<T> => {
    if (!API_BASE_URL) {
        throw new Error("NEXT_PUBLIC_API_BASE_URL is not configured");
    }

    const { data, error } = await supabase.auth.getSession();

    if (error || !data.session) {
        throw new ApiError("Authentication required", 401);
    }

    const headers = new Headers(options.headers);

    headers.set("Content-Type", "application/json");
    headers.set("Authorization", `Bearer ${data.session.access_token}`);

    const response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        credentials: "omit",
        headers,
    });

    if (!response.ok) {
        const body = await response.json().catch(() => null);

        throw new ApiError(body?.detail ?? "Something went wrong", response.status);
    }

    return response.json() as Promise<T>;
};

export const getCurrentAgent = () => {
    return agentApiRequest<Agent>("/api/v1/agents/me");
};

export const getWaitingConversations = () => {
    return agentApiRequest<AgentConversation[]>("/api/v1/agents/conversations/waiting");
};

export const getAssignedConversations = () => {
    return agentApiRequest<AgentConversation[]>("/api/v1/agents/conversations/mine");
};

export const assignConversation = (conversationId: string) => {
    return agentApiRequest<AgentConversation>(
        `/api/v1/agents/conversations/${encodeURIComponent(conversationId)}/assign`,
        {
            method: "POST",
        },
    );
};

export const getAgentConversationMessages = (
    conversationId: string,
    limit: number = 50,
    offset: number = 0,
    signal?: AbortSignal,
) => {
    const params = new URLSearchParams({
        limit: String(limit),
        offset: String(offset),
    });

    return agentApiRequest<ChatMessage[]>(
        `/api/v1/agents/conversations/${encodeURIComponent(conversationId)}/messages?${params.toString()}`,
        { signal },
    );
};

export const sendAgentMessage = (conversationId: string, content: string) => {
    return agentApiRequest<ChatMessage>(
        `/api/v1/agents/conversations/${encodeURIComponent(conversationId)}/messages`,
        {
            method: "POST",
            body: JSON.stringify({ content }),
        },
    );
};

export const resolveConversation = (conversationId: string) => {
    return agentApiRequest<AgentConversation>(
        `/api/v1/agents/conversations/${encodeURIComponent(conversationId)}/resolve`,
        {
            method: "POST",
        },
    );
};
