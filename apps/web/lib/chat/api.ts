import type {
    ChatMessage,
    ChatProduct,
    ConversationResponse,
    CreateMessageResponse,
    StatusEvent,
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

export const streamCustomerMessage = async (
    conversationId: string,
    content: string,
    onToken: (token: string) => void,
    onStatus?: (status: StatusEvent) => void,
    onProduct?: (product: ChatProduct) => void,
): Promise<CreateMessageResponse> => {
    const response = await fetch(
        `/api/v1/chat/conversations/${encodeURIComponent(conversationId)}/messages?stream=true`,
        {
            method: "POST",
            credentials: "include",
            headers: {
                "Content-Type": "application/json",
                Accept: "text/event-stream",
            },
            body: JSON.stringify({ content }),
        },
    );

    if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new ApiError(body?.detail ?? "Something went wrong", response.status);
    }

    if (!response.body) {
        throw new Error("Streaming response body is unavailable");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    try {
        while (true) {
            const { done, value } = await reader.read();
            if (done) {
                break;
            }

            buffer += decoder.decode(value, { stream: true });
            let boundary: number;

            while ((boundary = buffer.indexOf("\n\n")) !== -1) {
                const rawEvent = buffer.slice(0, boundary);

                buffer = buffer.slice(boundary + 2);
                const lines = rawEvent.split("\n");

                const eventType = lines
                    .find((line) => line.startsWith("event:"))
                    ?.slice(6)
                    .trim();

                const dataLine = lines
                    .find((line) => line.startsWith("data:"))
                    ?.slice(5)
                    .trim();

                if (!dataLine) {
                    continue;
                }

                const data = JSON.parse(dataLine);

                if (eventType === "token") {
                    onToken(data.text);
                } else if (eventType === "status") {
                    onStatus?.(data as StatusEvent);
                } else if (eventType === "product") {
                    onProduct?.(data.product as ChatProduct);
                } else if (eventType === "message_complete") {
                    return data as CreateMessageResponse;
                } else if (eventType === "error") {
                    throw new ApiError(data.detail ?? "Failed to process message", data.status ?? 500);
                }
            }
        }

        throw new Error("Stream ended before message completion");
    } finally {
        try {
            await reader.cancel();
        } finally {
            reader.releaseLock();
        }
    }
};

export { ApiError };
