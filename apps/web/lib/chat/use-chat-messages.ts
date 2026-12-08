"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { ChatMessageView, ConversationStatus } from "./types";
import { getConversationMessages, sendCustomerMessage } from "./api";

type MessageStatus = "idle" | "loading" | "ready" | "error";

export const useChatMessages = (
    conversationId: string | null,
    enabled: boolean,
    onConversationStatusChange: (conversationId: string, status: ConversationStatus) => void,
) => {
    const [messages, setMessages] = useState<ChatMessageView[]>([]);
    const [status, setStatus] = useState<MessageStatus>("idle");
    const [error, setError] = useState<string | null>(null);
    const [reloadKey, setReloadKey] = useState(0);
    const [isSending, setIsSending] = useState(false);
    const sendingRef = useRef(false);

    // Load messages from the backend
    useEffect(() => {
        if (!conversationId || !enabled) {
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

            if (sendingRef.current) {
                throw new Error("A message is already being processed");
            }

            const temporaryId = crypto.randomUUID();

            const optimisticMessage: ChatMessageView = {
                id: temporaryId,
                conversation_id: conversationId,
                sender_type: "customer",
                content,
                created_at: new Date().toISOString(),
                delivery_status: "sending",
            };

            setMessages((previous) => [...previous, optimisticMessage]);

            sendingRef.current = true;
            setIsSending(true);

            try {
                const result = await sendCustomerMessage(conversationId, content);

                onConversationStatusChange(conversationId, result.conversation_status);

                setMessages((previous) => {
                    const updatedMessages = previous.map((message): ChatMessageView =>
                        message.id === temporaryId
                            ? {
                                  ...result.customer_message,
                                  delivery_status: "sent",
                              }
                            : message,
                    );

                    if (result.assistant_message) {
                        updatedMessages.push({
                            ...result.assistant_message,
                            delivery_status: "sent",
                        });
                    }

                    return updatedMessages;
                });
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
                sendingRef.current = false;
                setIsSending(false);
            }
        },
        [conversationId, onConversationStatusChange],
    );

    const retryMessage = useCallback(
        async (messageId: string) => {
            if (!conversationId || sendingRef.current) return;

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

            sendingRef.current = true;
            setIsSending(true);

            try {
                const result = await sendCustomerMessage(conversationId, failedMessage.content);

                onConversationStatusChange(conversationId, result.conversation_status);

                setMessages((previous) => {
                    const updatedMessages = previous.map((message): ChatMessageView =>
                        message.id === messageId
                            ? {
                                  ...result.customer_message,
                                  delivery_status: "sent",
                              }
                            : message,
                    );

                    if (result.assistant_message) {
                        updatedMessages.push({
                            ...result.assistant_message,
                            delivery_status: "sent",
                        });
                    }

                    return updatedMessages;
                });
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
                sendingRef.current = true;
                setIsSending(false);
            }
        },
        [conversationId, messages, onConversationStatusChange],
    );

    return {
        messages: conversationId ? messages : [],
        status: conversationId ? status : ("idle" as const),
        error: conversationId ? error : null,
        reload,
        sendMessage,
        retryMessage,
        isSending,
    };
};
