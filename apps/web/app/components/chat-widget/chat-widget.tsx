"use client";

import { useState } from "react";
import { ChatLauncher } from "./chat-launcher";
import { MessageInput } from "./message-input";
import { MessageList } from "./message-list";
import { useChatSession } from "@/lib/chat/use-chat-session";
import { useChatMessages } from "@/lib/chat/use-chat-messages";
import { ConversationStatus } from "@/lib/chat/types";

const CONVERSATION_STATUS_LABELS: Record<ConversationStatus, string> = {
    ai_active: "AI assistant",
    waiting_for_human: "Waiting for a support agent",
    assigned: "Connecting to a support agent",
    human_active: "Human support",
    resolved: "Conversation resolved",
    closed: "Conversation closed",
};

export function ChatWidget() {
    const [isOpen, setIsOpen] = useState(false);

    const {
        conversation,
        status,
        error,
        initialize,
        updateConversationStatus,
        startNewConversation,
        isCreatingConversation,
        freshConversationId,
    } = useChatSession();
    const {
        messages,
        status: messageStatus,
        error: messageError,
        reload,
        sendMessage,
        isSending,
        retryMessage,
        statusSteps,
    } = useChatMessages({
        conversationId: conversation?.id ?? null,
        freshConversationId,
        enabled: isOpen && status === "ready" && !isCreatingConversation,
        conversationStatus: conversation?.status,
        onConversationStatusChange: updateConversationStatus,
    });

    const isStreaming = messages.some(
        (message) => message.sender_type === "assistant" && message.delivery_status === "sending",
    );

    const isConversationEnded = conversation?.status === "resolved" || conversation?.status === "closed";

    const handleOpen = () => {
        setIsOpen(true);
        void initialize();
    };

    const handleClose = () => {
        setIsOpen(false);
    };

    const handleSend = async (content: string) => {
        await sendMessage(content);
    };

    return (
        <>
            {!isOpen && <ChatLauncher onClick={handleOpen} />}

            {isOpen && (
                <div className="fixed bottom-6 right-6 z-50 flex h-[640px] max-h-[calc(100vh-3rem)] w-[420px] max-w-[calc(100vw-3rem)] flex-col overflow-hidden rounded-sm border border-stone-800 bg-white shadow-2xl">
                    {/* Header */}
                    <div className="flex items-center justify-between border-b border-stone-800 bg-black px-4 py-3 text-stone-100">
                        <div>
                            <h2 className="font-serif text-lg font-medium uppercase ">Customer Support</h2>
                            <p className="text-[10px] uppercase tracking-[0.15em] text-amber-400">
                                {conversation
                                    ? CONVERSATION_STATUS_LABELS[conversation.status]
                                    : "We're here to help"}
                            </p>
                        </div>

                        <div className="flex items-center gap-2">
                            <button
                                type="button"
                                onClick={() => void startNewConversation()}
                                disabled={status !== "ready" || isSending || isCreatingConversation}
                                className="rounded-sm border border-amber-500 px-2 py-1 text-[10px] uppercase tracking-[0.15em] text-amber-400 hover:bg-stone-900 disabled:cursor-not-allowed disabled:opacity-50"
                            >
                                + New chat
                            </button>

                            <button
                                type="button"
                                onClick={handleClose}
                                aria-label="Close support chat"
                                className="rounded-sm p-1 text-xl text-stone-400 hover:text-amber-400"
                            >
                                &times;
                            </button>
                        </div>
                    </div>
                    {status === "ready" && error && (
                        <div role="alert" className="bg-red-50 px-4 py-2 text-xs text-red-600">
                            {error}
                        </div>
                    )}
                    {/* Chat content */}
                    {status === "idle" || status === "initializing" || isCreatingConversation ? (
                        <div className="flex flex-1 items-center justify-center text-sm text-stone-500">
                            {isCreatingConversation ? "Starting new chat..." : "Initializing chat..."}{" "}
                        </div>
                    ) : status === "error" ? (
                        <div className="flex flex-1 flex-col items-center justify-center gap-3 p-4 text-center">
                            <p className="text-sm text-red-600">{error ?? "Unable to initialize chat."}</p>

                            <button
                                type="button"
                                onClick={() => void initialize()}
                                className="rounded-sm bg-black px-4 py-2 text-xs uppercase tracking-[0.2em] text-amber-400 hover:bg-stone-900"
                            >
                                Try again
                            </button>
                        </div>
                    ) : messageStatus === "loading" || messageStatus === "idle" ? (
                        <div className="flex flex-1 items-center justify-center text-sm text-stone-500">
                            Loading conversation...
                        </div>
                    ) : messageStatus === "error" ? (
                        <div className="flex flex-1 flex-col items-center justify-center gap-3 p-4 text-center">
                            <p className="text-sm text-red-600">{messageError}</p>

                            <button
                                type="button"
                                onClick={reload}
                                className="rounded-sm bg-black px-4 py-2 text-xs uppercase tracking-[0.2em] text-amber-400 hover:bg-stone-900"
                            >
                                Retry
                            </button>
                        </div>
                    ) : (
                        <>
                            <MessageList
                                messages={messages}
                                onRetry={(messageId) => void retryMessage(messageId)}
                                retryDisabled={isSending || isConversationEnded}
                            />
                            {isSending && conversation?.status === "ai_active" && !isStreaming && (
                                <div role="status" className="px-4 py-2 text-xs text-stone-500">
                                    {statusSteps.length === 0 ? (
                                        "Sending..."
                                    ) : (
                                        <ul className="space-y-1">
                                            {statusSteps.map((step) => (
                                                <li key={step.stage} className="flex items-center gap-2">
                                                    <span
                                                        aria-hidden="true"
                                                        className={
                                                            step.done ? "text-amber-600" : "animate-pulse"
                                                        }
                                                    >
                                                        {step.done ? "✓" : "•"}
                                                    </span>
                                                    <span>{step.label}</span>
                                                </li>
                                            ))}
                                        </ul>
                                    )}
                                </div>
                            )}
                            {conversation?.status === "resolved" || conversation?.status === "closed" ? (
                                <div className="border-t p-3 text-center text-sm text-stone-500">
                                    This chat has ended. You can start a new chat anytime.
                                </div>
                            ) : (
                                <MessageInput
                                    onSend={handleSend}
                                    isSending={isSending}
                                    isStreaming={isStreaming}
                                />
                            )}{" "}
                        </>
                    )}
                </div>
            )}
        </>
    );
}
