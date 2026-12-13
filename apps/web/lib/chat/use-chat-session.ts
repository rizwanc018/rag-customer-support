"use client";

import { useCallback, useRef, useState } from "react";
import { ApiError, createConversation, createVisitorSession, getConversation } from "./api";
import type { ConversationResponse, ConversationStatus } from "./types";

const STORAGE_KEY = "customer_support_conversation_id";

type ChatSessionStatus = "idle" | "initializing" | "ready" | "error";

export function useChatSession() {
    const [conversation, setConversation] = useState<ConversationResponse | null>(null);
    const [isCreatingConversation, setIsCreatingConversation] = useState(false);
    const [freshConversationId, setFreshConversationId] = useState<string | null>(null);

    const [status, setStatus] = useState<ChatSessionStatus>("idle");
    const [error, setError] = useState<string | null>(null);

    // Prevent duplicate initialization requests.
    const initializationRef = useRef<Promise<void> | null>(null);
    const initializedRef = useRef(false);

    const createConversationWithRecovery = async (): Promise<ConversationResponse> => {
        try {
            return await createConversation();
        } catch (error) {
            if (!(error instanceof ApiError) || error.status !== 401) {
                throw error;
            }
            await createVisitorSession(); // Visitor cookie is missing or expired.
            return await createConversation(); // Retry using the newly established visitor session.
        }
    };

    const initialize = useCallback(async () => {
        if (initializedRef.current) return;

        if (initializationRef.current) {
            return initializationRef.current;
        }

        const task = (async () => {
            setStatus("initializing");
            setError(null);

            try {
                const storedConversationId = localStorage.getItem(STORAGE_KEY);
                let activeConversation: ConversationResponse;

                if (storedConversationId) {
                    try {
                        activeConversation = await getConversation(storedConversationId);
                    } catch (error) {
                        if (!(error instanceof ApiError) || ![401, 404].includes(error.status)) {
                            throw error;
                        }
                        localStorage.removeItem(STORAGE_KEY); // Remove expired or inaccessible conversation.
                        activeConversation = await createConversationWithRecovery();
                    }
                } else {
                    activeConversation = await createConversationWithRecovery();
                }

                localStorage.setItem(STORAGE_KEY, activeConversation.id);

                setConversation(activeConversation);
                setStatus("ready");
                initializedRef.current = true;
            } catch (error) {
                setStatus("error");

                setError(error instanceof Error ? error.message : "Failed to initialize chat");
            }
        })();

        initializationRef.current = task;

        try {
            await task;
        } finally {
            initializationRef.current = null;
        }
    }, []);

    const startNewConversation = async () => {
        if (initializationRef.current || isCreatingConversation) {
            return;
        }

        setIsCreatingConversation(true);
        setError(null);

        try {
            const newConversation = await createConversationWithRecovery();

            localStorage.setItem(STORAGE_KEY, newConversation.id);

            setFreshConversationId(newConversation.id);
            setConversation(newConversation);
            setStatus("ready");
            initializedRef.current = true;
        } catch (error) {
            setError(error instanceof Error ? error.message : "Failed to create a new conversation");
        } finally {
            setIsCreatingConversation(false);
        }
    };

    const updateConversationStatus = useCallback((conversationId: string, newStatus: ConversationStatus) => {
        setConversation((previous) => {
            if (!previous || previous.id !== conversationId) {
                return previous;
            }

            return {
                ...previous,
                status: newStatus,
            };
        });
    }, []);

    return {
        conversation,
        status,
        error,
        initialize,
        updateConversationStatus,
        startNewConversation,
        isCreatingConversation,
        freshConversationId,
    };
}
