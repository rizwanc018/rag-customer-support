"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type {
    ChatMessageView,
    ConversationStatus,
    CreateMessageResponse,
    StatusEvent,
    StatusStep,
} from "./types";
import { getConversation, getConversationMessages, sendCustomerMessage, streamCustomerMessage } from "./api";

type MessageStatus = "idle" | "loading" | "ready" | "error";

const MESSAGE_POLL_INTERVAL_MS = 3000;

const buildStatusLabel = (event: StatusEvent, intent: string | undefined): string => {
    switch (event.stage) {
        case "understanding":
            return event.state === "done" ? "Got your question" : "Analyzing your question...";
        case "retrieving": {
            const subject = intent === "faq" ? "our help articles" : "products";

            if (event.state === "started") return `Looking through ${subject}...`;

            const count = event.count ?? 0;
            return count > 0
                ? `Found ${count} relevant ${count === 1 ? "result" : "results"}`
                : "No relevant results found";
        }
        case "generating":
            return "Putting your answer together...";
    }
};

interface UseChatMessagesProps {
    conversationId: string | null;
    freshConversationId: string | null;
    enabled: boolean;
    conversationStatus: ConversationStatus | undefined;
    onConversationStatusChange: (conversationId: string, status: ConversationStatus) => void;
}

export const useChatMessages = ({
    conversationId,
    freshConversationId,
    enabled,
    conversationStatus,
    onConversationStatusChange,
}: UseChatMessagesProps) => {
    const [messages, setMessages] = useState<ChatMessageView[]>([]);
    const [status, setStatus] = useState<MessageStatus>("idle");
    const [error, setError] = useState<string | null>(null);
    const [reloadKey, setReloadKey] = useState(0);
    const [isSending, setIsSending] = useState(false);
    const [statusSteps, setStatusSteps] = useState<StatusStep[]>([]);

    const sendingRef = useRef(false);
    const messageVersionRef = useRef(0);
    const handledFreshConversationRef = useRef<string | null>(null);

    // Load messages from the backend
    useEffect(() => {
        if (!conversationId || !enabled) return;
        const controller = new AbortController();

        const loadMessages = async () => {
            const version = messageVersionRef.current;

            if (
                conversationId === freshConversationId &&
                handledFreshConversationRef.current !== conversationId
            ) {
                handledFreshConversationRef.current = conversationId;

                setMessages([]);
                setError(null);
                setStatus("ready");
                return;
            }

            setStatus("loading");
            setError(null);

            try {
                const latestConversation = await getConversation(conversationId);
                const result = await getConversationMessages(conversationId, 50, 0, controller.signal);

                if (controller.signal.aborted) return;
                if (!sendingRef.current && version === messageVersionRef.current) {
                    setMessages((previous) => [
                        ...result.map((message): ChatMessageView => ({
                            ...message,
                            delivery_status: "sent",
                        })),
                        ...previous.filter(
                            (message) =>
                                message.conversation_id === conversationId &&
                                message.delivery_status !== "sent",
                        ),
                    ]);
                    onConversationStatusChange(conversationId, latestConversation.status);
                }
                setStatus("ready");
            } catch (error) {
                if (controller.signal.aborted) return;

                setStatus("error");
                setError(error instanceof Error ? error.message : "Failed to load messages");
            }
        };

        void loadMessages();

        return () => controller.abort();
    }, [conversationId, freshConversationId, reloadKey, enabled, onConversationStatusChange]);

    const shouldPoll =
        conversationStatus === "waiting_for_human" ||
        conversationStatus === "assigned" ||
        conversationStatus === "human_active";

    useEffect(() => {
        if (!conversationId || !enabled || !shouldPoll || status !== "ready") {
            return;
        }

        const controller = new AbortController();
        let isFetching = false;

        const pollMessages = async () => {
            if (isFetching || sendingRef.current) return;

            isFetching = true;

            const version = messageVersionRef.current;

            try {
                const latestConversation = await getConversation(conversationId);

                const result = await getConversationMessages(conversationId, 50, 0, controller.signal);

                if (
                    controller.signal.aborted ||
                    sendingRef.current ||
                    version !== messageVersionRef.current
                ) {
                    return;
                }

                setMessages((previous) => [
                    ...result.map((message): ChatMessageView => ({
                        ...message,
                        delivery_status: "sent",
                    })),
                    ...previous.filter(
                        (message) =>
                            message.conversation_id === conversationId && message.delivery_status !== "sent",
                    ),
                ]);

                onConversationStatusChange(conversationId, latestConversation.status);
            } catch (error) {
                if (!controller.signal.aborted) {
                    console.warn("Chat polling failed", error);
                }
            } finally {
                isFetching = false;
            }
        };

        const intervalId = window.setInterval(() => void pollMessages(), MESSAGE_POLL_INTERVAL_MS);

        return () => {
            controller.abort();
            window.clearInterval(intervalId);
        };
    }, [conversationId, enabled, shouldPoll, status, reloadKey, onConversationStatusChange]);

    const intentRef = useRef<string | undefined>(undefined);

    const handleStatus = useCallback((event: StatusEvent) => {
        if (event.stage === "understanding" && event.state === "done") {
            intentRef.current = event.intent;
        }

        const step: StatusStep = {
            stage: event.stage,
            label: buildStatusLabel(event, intentRef.current),
            done: event.state === "done",
        };

        setStatusSteps((previous) => {
            const index = previous.findIndex((existing) => existing.stage === step.stage);

            if (index === -1) {
                // A new stage means every earlier stage has finished.
                return [...previous.map((existing) => ({ ...existing, done: true })), step];
            }

            return previous.map((existing, i) => (i === index ? step : existing));
        });
    }, []);

    const resetStatus = useCallback(() => {
        intentRef.current = undefined;
        setStatusSteps([]);
    }, []);

    const reload = useCallback(() => {
        setReloadKey((previous) => previous + 1);
    }, []);

    const submitMessage = useCallback(
        async (
            conversationId: string,
            content: string,
            temporaryAssistantId: string,
        ): Promise<CreateMessageResponse> => {
            console.log("Conversation status:", conversationStatus);

            if (conversationStatus !== "ai_active") {
                console.log("Using non-streaming API");

                return sendCustomerMessage(conversationId, content);
            }

            resetStatus();

            return streamCustomerMessage(
                conversationId,
                content,
                (token) => {
                    setMessages((previous) => {
                        const existingMessage = previous.find(
                            (message) => message.id === temporaryAssistantId,
                        );

                        if (existingMessage) {
                            return previous.map((message) =>
                                message.id === temporaryAssistantId
                                    ? { ...message, content: message.content + token }
                                    : message,
                            );
                        }

                        const assistantMessage: ChatMessageView = {
                            id: temporaryAssistantId,
                            conversation_id: conversationId,
                            sender_type: "assistant",
                            content: token,
                            created_at: new Date().toISOString(),
                            delivery_status: "sending",
                        };

                        return [...previous, assistantMessage];
                    });
                },
                handleStatus,
                (product) => {
                    // Each card arrives as soon as the model cites the product.
                    setMessages((previous) =>
                        previous.map((message) =>
                            message.id === temporaryAssistantId &&
                            !message.products?.some((existing) => existing.id === product.id)
                                ? {
                                      ...message,
                                      products: [...(message.products ?? []), product],
                                      animateProducts: true,
                                  }
                                : message,
                        ),
                    );
                },
            );
        },
        [conversationStatus, handleStatus, resetStatus],
    );

    const sendMessage = useCallback(
        async (content: string) => {
            if (!conversationId) {
                throw new Error("Conversation is not initialized");
            }

            if (sendingRef.current) {
                throw new Error("A message is already being processed");
            }

            const temporaryId = crypto.randomUUID();
            const temporaryAssistantId = crypto.randomUUID();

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
            messageVersionRef.current += 1;
            setIsSending(true);

            try {
                const result = await submitMessage(conversationId, content, temporaryAssistantId);

                onConversationStatusChange(conversationId, result.conversation_status);

                setMessages((previous) => {
                    const updatedMessages = previous.map((message): ChatMessageView =>
                        message.id === temporaryId
                            ? {
                                  ...result.customer_message,
                                  delivery_status: "sent",
                                  clientKey: message.clientKey ?? message.id,
                              }
                            : message.id === temporaryAssistantId
                              ? {
                                    ...(result.assistant_message ?? message),
                                    delivery_status: "sent",
                                    clientKey: temporaryAssistantId,
                                    animateProducts: true,
                                }
                              : message,
                    );

                    const hasStreamed = previous.some((message) => message.id === temporaryAssistantId);

                    if (result.assistant_message && !hasStreamed) {
                        updatedMessages.push({
                            ...result.assistant_message,
                            delivery_status: "sent",
                            animateProducts: true,
                        });
                    }

                    return hasStreamed && !result.assistant_message
                        ? updatedMessages.filter((message) => message.id !== temporaryAssistantId)
                        : updatedMessages;
                });
            } catch {
                setMessages((previous) =>
                    previous
                        .filter((message) => message.id !== temporaryAssistantId)
                        .map((message) =>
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
                resetStatus();
            }
        },
        [conversationId, onConversationStatusChange, resetStatus, submitMessage],
    );

    const retryMessage = useCallback(
        async (messageId: string) => {
            if (!conversationId || sendingRef.current) return;

            const failedMessage = messages.find(
                (message) =>
                    message.id === messageId &&
                    message.conversation_id === conversationId &&
                    message.delivery_status === "failed",
            );

            if (!failedMessage) return;

            const temporaryAssistantId = crypto.randomUUID();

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
            messageVersionRef.current += 1;
            setIsSending(true);

            try {
                const result = await submitMessage(
                    conversationId,
                    failedMessage.content,
                    temporaryAssistantId,
                );

                onConversationStatusChange(conversationId, result.conversation_status);

                setMessages((previous) => {
                    const updatedMessages = previous.map((message): ChatMessageView =>
                        message.id === messageId
                            ? {
                                  ...result.customer_message,
                                  delivery_status: "sent",
                                  clientKey: message.clientKey ?? message.id,
                              }
                            : message.id === temporaryAssistantId
                              ? {
                                    ...(result.assistant_message ?? message),
                                    delivery_status: "sent",
                                    clientKey: temporaryAssistantId,
                                    animateProducts: true,
                                }
                              : message,
                    );

                    const hasStreamed = previous.some((message) => message.id === temporaryAssistantId);

                    if (result.assistant_message && !hasStreamed) {
                        updatedMessages.push({
                            ...result.assistant_message,
                            delivery_status: "sent",
                            animateProducts: true,
                        });
                    }

                    return hasStreamed && !result.assistant_message
                        ? updatedMessages.filter((message) => message.id !== temporaryAssistantId)
                        : updatedMessages;
                });
            } catch {
                setMessages((previous) =>
                    previous
                        .filter((message) => message.id !== temporaryAssistantId)
                        .map((message) =>
                            message.id === messageId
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
                resetStatus();
            }
        },
        [conversationId, messages, onConversationStatusChange, resetStatus, submitMessage],
    );

    return {
        messages: conversationId ? messages : [],
        status: conversationId ? status : ("idle" as const),
        error: conversationId ? error : null,
        reload,
        sendMessage,
        retryMessage,
        isSending,
        statusSteps,
    };
};
