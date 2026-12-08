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

    const { conversation, status, error, initialize, updateConversationStatus } = useChatSession();
    const {
        messages,
        status: messageStatus,
        error: messageError,
        reload,
        sendMessage,
        isSending,
        retryMessage,
    } = useChatMessages({
        conversationId: conversation?.id ?? null,
        enabled: isOpen && status === "ready",
        conversationStatus: conversation?.status,
        onConversationStatusChange: updateConversationStatus,
    });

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
                <div className="fixed bottom-6 right-6 z-50 flex h-[500px] w-[350px] flex-col overflow-hidden rounded-xl border bg-white shadow-2xl">
                    {/* Header */}
                    <div className="flex items-center justify-between bg-blue-600 px-4 py-3 text-white">
                        <div>
                            <h2 className="font-semibold">Customer Support</h2>
                            <p className="text-xs text-blue-100">
                                {conversation
                                    ? CONVERSATION_STATUS_LABELS[conversation.status]
                                    : "We're here to help"}
                            </p>
                        </div>

                        <button
                            type="button"
                            onClick={handleClose}
                            aria-label="Close support chat"
                            className="rounded-md p-1 text-xl hover:bg-blue-700"
                        >
                            &times;
                        </button>
                    </div>

                    {/* Chat content */}
                    {status === "idle" || status === "initializing" ? (
                        <div className="flex flex-1 items-center justify-center text-sm text-gray-500">
                            Initializing chat...
                        </div>
                    ) : status === "error" ? (
                        <div className="flex flex-1 flex-col items-center justify-center gap-3 p-4 text-center">
                            <p className="text-sm text-red-600">{error ?? "Unable to initialize chat."}</p>

                            <button
                                type="button"
                                onClick={() => void initialize()}
                                className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white"
                            >
                                Try again
                            </button>
                        </div>
                    ) : messageStatus === "loading" || messageStatus === "idle" ? (
                        <div className="flex flex-1 items-center justify-center text-sm text-gray-500">
                            Loading conversation...
                        </div>
                    ) : messageStatus === "error" ? (
                        <div className="flex flex-1 flex-col items-center justify-center gap-3 p-4 text-center">
                            <p className="text-sm text-red-600">{messageError}</p>

                            <button
                                type="button"
                                onClick={reload}
                                className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white"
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
                            {isSending && conversation?.status === "ai_active" && (
                                <div role="status" className="px-4 py-2 text-xs text-gray-500">
                                    AI is responding...
                                </div>
                            )}
                            {conversation?.status === "resolved" || conversation?.status === "closed" ? (
                                <div className="border-t p-3 text-center text-sm text-gray-500">
                                    This conversation is no longer accepting messages.
                                </div>
                            ) : (
                                <MessageInput onSend={handleSend} isSending={isSending} />
                            )}{" "}
                        </>
                    )}
                </div>
            )}
        </>
    );
}
