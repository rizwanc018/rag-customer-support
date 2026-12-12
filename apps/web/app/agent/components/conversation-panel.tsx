"use client";

import { SubmitEvent, useEffect, useRef, useState } from "react";
import {
    assignConversation,
    getAgentConversationMessages,
    resolveConversation,
    sendAgentMessage,
} from "@/lib/agent/api";
import type { AgentConversation } from "@/lib/agent/types";
import type { ChatMessage } from "@/lib/chat/types";

interface ConversationPanelProps {
    conversation: AgentConversation;
    agentId: string;
    onConversationUpdated: (conversation: AgentConversation) => void;
}

const MESSAGE_POLL_INTERVAL_MS = 3000;

export function ConversationPanel({ conversation, agentId, onConversationUpdated }: ConversationPanelProps) {
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [content, setContent] = useState("");
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [actionError, setActionError] = useState<string | null>(null);
    const [reloadKey, setReloadKey] = useState(0);

    const shouldPoll =
        conversation.status === "waiting_for_human" ||
        conversation.status === "assigned" ||
        conversation.status === "human_active";

    const submittingRef = useRef(false);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const isAssignedToMe = conversation.assigned_agent_id === agentId;
    const canAssign = conversation.status === "waiting_for_human" && conversation.assigned_agent_id === null;
    const canReply =
        isAssignedToMe && (conversation.status === "assigned" || conversation.status === "human_active");
    const canResolve = canReply;
    const conversationId = conversation.id;

    useEffect(() => {
        const controller = new AbortController();
        let isFetching = false;

        const loadMessages = async () => {
            if (isFetching || submittingRef.current) return;

            isFetching = true;

            try {
                const result = await getAgentConversationMessages(conversationId, 50, 0, controller.signal);

                if (!controller.signal.aborted && !submittingRef.current) {
                    setMessages(result);
                    setError(null);
                }
            } catch {
                if (!controller.signal.aborted) {
                    setError("Unable to load messages.");
                }
            } finally {
                isFetching = false;

                if (!controller.signal.aborted) {
                    setIsLoading(false);
                }
            }
        };

        void loadMessages();

        const intervalId = shouldPoll
            ? window.setInterval(() => void loadMessages(), MESSAGE_POLL_INTERVAL_MS)
            : undefined;

        return () => {
            controller.abort();

            if (intervalId !== undefined) {
                window.clearInterval(intervalId);
            }
        };
    }, [conversationId, reloadKey, shouldPoll]);

    const handleAssign = async () => {
        if (!canAssign || submittingRef.current) return;

        submittingRef.current = true;
        setIsSubmitting(true);
        setActionError(null);

        try {
            const updatedConversation = await assignConversation(conversation.id);

            onConversationUpdated(updatedConversation);
        } catch (error) {
            setActionError(error instanceof Error ? error.message : "Unable to assign conversation.");
        } finally {
            submittingRef.current = false;
            setIsSubmitting(false);
        }
    };

    const handleSend = async (event: SubmitEvent<HTMLFormElement>) => {
        event.preventDefault();

        const messageContent = content.trim();

        if (!messageContent || !canReply || submittingRef.current) {
            return;
        }

        submittingRef.current = true;
        setIsSubmitting(true);
        setActionError(null);

        try {
            const message = await sendAgentMessage(conversation.id, messageContent);

            setMessages((previous) => [...previous, message]);
            setContent("");

            if (conversation.status === "assigned") {
                onConversationUpdated({
                    ...conversation,
                    status: "human_active",
                });
            }
        } catch (error) {
            setActionError(error instanceof Error ? error.message : "Unable to send message.");
        } finally {
            submittingRef.current = false;
            setIsSubmitting(false);
        }
    };

    const handleResolve = async () => {
        if (!canResolve || submittingRef.current) return;

        submittingRef.current = true;
        setIsSubmitting(true);
        setActionError(null);

        try {
            const updatedConversation = await resolveConversation(conversation.id);

            onConversationUpdated(updatedConversation);
        } catch (error) {
            setActionError(error instanceof Error ? error.message : "Unable to resolve conversation.");
        } finally {
            submittingRef.current = false;
            setIsSubmitting(false);
        }
    };

    const handleRefreshMessages = () => {
        if (isLoading || submittingRef.current) return;

        setIsLoading(true);
        setError(null);
        setReloadKey((previous) => previous + 1);
    };

    const lastMessageId = messages.at(-1)?.id;

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({
            behavior: "instant",
        });
    }, [lastMessageId]);

    return (
        <div className="flex min-h-0 min-w-0 flex-1 flex-col">
            <header className="flex items-center justify-between border-b border-[#D8DCDE] p-4">
                <div>
                    <h2 className="font-semibold">Visitor #{conversation.id.slice(0, 8)}</h2>

                    <p className="mt-1 text-sm text-gray-500">{conversation.status.replaceAll("_", " ")}</p>
                </div>

                {canAssign && (
                    <button
                        onClick={handleAssign}
                        disabled={isLoading || isSubmitting}
                        className="rounded bg-[#03363D] px-4 py-2 text-sm font-semibold text-white hover:bg-[#17494D] disabled:opacity-50"
                    >
                        Assign to me
                    </button>
                )}

                {canResolve && (
                    <button
                        onClick={handleResolve}
                        disabled={isLoading || isSubmitting}
                        className="rounded border border-[#D8DCDE] px-4 py-2 text-sm font-semibold hover:bg-[#F8F9F9] disabled:opacity-50"
                    >
                        Resolve
                    </button>
                )}
                <button
                    type="button"
                    onClick={handleRefreshMessages}
                    disabled={isLoading || isSubmitting}
                    aria-label="Refresh messages"
                    title="Refresh messages"
                    className="rounded border border-[#D8DCDE] p-2 hover:bg-[#F8F9F9] disabled:opacity-50"
                >
                    <svg
                        xmlns="http://www.w3.org/2000/svg"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth={2}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className={`h-4 w-4 ${isLoading ? "animate-spin" : ""}`}
                        aria-hidden="true"
                    >
                        <path d="M21 12a9 9 0 1 1-3-6.7" />
                        <path d="M21 3v6h-6" />
                    </svg>
                </button>
            </header>
            {actionError && (
                <p role="alert" className="bg-[#FFF0F1] p-3 text-sm text-[#CC3340]">
                    {actionError}
                </p>
            )}

            <div className="flex-1 space-y-4 overflow-y-auto p-4">
                {isLoading ? (
                    <p className="text-sm text-gray-500">Loading messages...</p>
                ) : error ? (
                    <p role="alert" className="text-sm text-red-600">
                        {error}
                    </p>
                ) : messages.length === 0 ? (
                    <p className="text-sm text-gray-500">No messages yet.</p>
                ) : (
                    messages.map((message) => (
                        <div
                            key={message.id}
                            className={`flex ${
                                message.sender_type === "agent" ? "justify-end" : "justify-start"
                            }`}
                        >
                            <div
                                className={`max-w-[80%] rounded-lg p-3 ${
                                    message.sender_type === "agent"
                                        ? "bg-[#03363D] text-white"
                                        : "bg-[#F8F9F9] text-[#2F3941] border border-[#E9EBED]"
                                }`}
                            >
                                <p className="mb-1 text-xs font-medium opacity-70">
                                    {message.sender_type === "assistant"
                                        ? "AI Assistant"
                                        : message.sender_type}
                                </p>

                                <p className="whitespace-pre-wrap wrap-break-word text-sm">
                                    {message.content}
                                </p>

                                <p className="mt-1 text-xs opacity-60">
                                    {new Date(message.created_at).toLocaleTimeString()}
                                </p>
                            </div>
                        </div>
                    ))
                )}
                <div ref={messagesEndRef} />
                {canReply && (
                    <form onSubmit={handleSend} className="flex items-end gap-2 border-t border-[#D8DCDE] p-4">
                        <textarea
                            value={content}
                            onChange={(event) => setContent(event.target.value)}
                            onKeyDown={(event) => {
                                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                                    event.preventDefault();
                                    event.currentTarget.form?.requestSubmit();
                                }
                            }}
                            placeholder="Type your reply..."
                            rows={2}
                            maxLength={5000}
                            disabled={isSubmitting}
                            className="min-w-0 flex-1 resize-none rounded border border-[#D8DCDE] p-2 text-sm outline-none focus:border-[#1F73B7] focus:ring-[3px] focus:ring-[#1F73B7]/25"
                        />

                        <button
                            type="submit"
                            disabled={isSubmitting || isLoading || !!error || !content.trim()}
                            className="rounded bg-[#03363D] px-4 py-2 text-sm font-semibold text-white hover:bg-[#17494D] disabled:opacity-50"
                        >
                            Send
                        </button>
                    </form>
                )}

                {(conversation.status === "resolved" || conversation.status === "closed") && (
                    <p className="border-t border-[#D8DCDE] p-4 text-center text-sm text-gray-500">
                        This conversation has ended.
                    </p>
                )}
            </div>
        </div>
    );
}
