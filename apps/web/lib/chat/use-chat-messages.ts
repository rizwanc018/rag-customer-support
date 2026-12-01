"use client";

import { useCallback, useEffect, useState } from "react";
import type { ChatMessageView } from "./types";
import { getConversationMessages, sendCustomerMessage } from "./api";

type MessageStatus = "idle" | "loading" | "ready" | "error";

export const useChatMessages = (conversationId: string | null, enabled: boolean) => {
    const [messages, setMessages] = useState<ChatMessageView[]>([]);
    const [status, setStatus] = useState<MessageStatus>("idle");
    const [error, setError] = useState<string | null>(null);
    const [reloadKey, setReloadKey] = useState(0);
    const [isSending, setIsSending] = useState(false);

    // Load messages from the backend
    useEffect(() => {
        if (!conversationId || !enabled) {
            if (!conversationId) {
                setMessages([]);
                setStatus("idle");
                setError(null);
            }
            return;
        }

        const controller = new AbortController();

        const loadMessages = async () => {
            setStatus("loading");
            setError(null);

            try {
                const result = await getConversationMessages(conversationId, 50, 0, controller.signal);

                if (controller.signal.aborted) return;

                setMessages(
                    result.map((message) => ({
                        ...message,
                        delivery_status: "sent",
                    })),
                );

                setStatus("ready");
            } catch (error) {
                if (controller.signal.aborted) return;

                setStatus("error");
                setError(error instanceof Error ? error.message : "Failed to load messages");
            }
        };

        void loadMessages();

        return () => controller.abort();
    }, [conversationId, reloadKey, enabled]);

    const reload = useCallback(() => {
        setReloadKey((previous) => previous + 1);
    }, []);

    // Send a new message
    const sendMessage = useCallback(
        async (content: string) => {
            if (!conversationId) {
                throw new Error("Conversation is not initialized");
            }

            const temporaryId = crypto.randomUUID();

            const optimisticMessage: ChatMessageView = {
                id: temporaryId,
                conversation_id: conversationId,
                sender_type: "customer",
                content,
                metadata: {},
                created_at: new Date().toISOString(),
                delivery_status: "sending",
            };

            setMessages((previous) => [...previous, optimisticMessage]);

            setIsSending(true);

            try {
                const savedMessage = await sendCustomerMessage(conversationId, content);

                // Replace temporary message with backend response
                setMessages((previous) =>
                    previous.map((message) =>
                        message.id === temporaryId
                            ? {
                                  ...savedMessage,
                                  delivery_status: "sent",
                              }
                            : message,
                    ),
                );
            } catch {
                setMessages((previous) =>
                    previous.map((message) =>
                        message.id === temporaryId
                            ? {
                                  ...message,
                                  delivery_status: "failed",
                              }
                            : message,
                    ),
                );
            } finally {
                setIsSending(false);
            }
        },
        [conversationId],
    );

    const retryMessage = useCallback(
        async (messageId: string) => {
            if (!conversationId) return;

            const failedMessage = messages.find(
                (message) => message.id === messageId && message.delivery_status === "failed",
            );

            if (!failedMessage) return;

            setMessages((previous) =>
                previous.map((message) =>
                    message.id === messageId
                        ? {
                              ...message,
                              delivery_status: "sending",
                          }
                        : message,
                ),
            );

            setIsSending(true);

            try {
                const savedMessage = await sendCustomerMessage(conversationId, failedMessage.content);

                setMessages((previous) =>
                    previous.map((message) =>
                        message.id === messageId
                            ? {
                                  ...savedMessage,
                                  delivery_status: "sent",
                              }
                            : message,
                    ),
                );
            } catch {
                setMessages((previous) =>
                    previous.map((message) =>
                        message.id === messageId
                            ? {
                                  ...message,
                                  delivery_status: "failed",
                              }
                            : message,
                    ),
                );
            } finally {
                setIsSending(false);
            }
        },
        [conversationId, messages],
    );

    return {
        messages,
        status,
        error,
        reload,
        sendMessage,
        retryMessage,
        isSending,
    };
};
