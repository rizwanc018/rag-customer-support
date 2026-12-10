import type {
    ChatMessage,
    ConversationResponse,
    CreateMessageResponse,
    VisitorSessionResponse,
} from "./types";

class ApiError extends Error {
    constructor(
        message: string,
        public status: number,
    ) {
        super(message);
        this.name = "ApiError";
    }
}

const apiRequest = async <T>(path: string, options: RequestInit = {}): Promise<T> => {
    const response = await fetch(path, {
        ...options,
        credentials: "include",
        headers: {
            "Content-Type": "application/json",
            ...options.headers,
        },
    });

    if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new ApiError(body?.detail ?? "Something went wrong", response.status);
    }

    return response.json() as Promise<T>;
};

export const createVisitorSession = () => {
    return apiRequest<VisitorSessionResponse>("/api/v1/chat/sessions", {
        method: "POST",
    });
};

export const createConversation = () => {
    return apiRequest<ConversationResponse>("/api/v1/chat/conversations", {
        method: "POST",
    });
};

export const getConversation = (conversationId: string) => {
    return apiRequest<ConversationResponse>(
        `/api/v1/chat/conversations/${encodeURIComponent(conversationId)}`,
    );
};

export const getConversationMessages = (
    conversationId: string,
    limit: number = 50,
    offset: number = 0,
    signal?: AbortSignal,
) => {
    const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    return apiRequest<ChatMessage[]>(
        `/api/v1/chat/conversations/${encodeURIComponent(conversationId)}/messages?${params.toString()}`,
        { signal },
    );
};

export const sendCustomerMessage = (conversationId: string, content: string) => {
    return apiRequest<CreateMessageResponse>(
        `/api/v1/chat/conversations/${encodeURIComponent(conversationId)}/messages`,
        {
            method: "POST",
            body: JSON.stringify({ content }),
        },
    );
};

export { ApiError };
