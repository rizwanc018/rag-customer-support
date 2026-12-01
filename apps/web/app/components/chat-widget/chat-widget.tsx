"use client";

import { useState } from "react";
import { ChatLauncher } from "./chat-launcher";
import { MessageInput } from "./message-input";
import { MessageList } from "./message-list";
import { useChatSession } from "@/lib/chat/use-chat-session";
import type { ChatMessage } from "@/lib/chat/types";
import { useChatMessages } from "@/lib/chat/use-chat-messages";

export function ChatWidget() {
    const [isOpen, setIsOpen] = useState(false);

    const { conversation, status, error, initialize } = useChatSession();
    const {
        messages,
        status: messageStatus,
        error: messageError,
        reload,
        sendMessage,
        isSending,
        retryMessage,
    } = useChatMessages(conversation?.id ?? null, isOpen && status === "ready");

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

    console.log({ messages });

    return (
        <>
            {!isOpen && <ChatLauncher onClick={handleOpen} />}

            {isOpen && (
                <div className="fixed bottom-6 right-6 z-50 flex h-[500px] w-[350px] flex-col overflow-hidden rounded-xl border bg-white shadow-2xl">
                    {/* Header */}
                    <div className="flex items-center justify-between bg-blue-600 px-4 py-3 text-white">
                        <div>
                            <h2 className="font-semibold">Customer Support</h2>
                            <p className="text-xs text-blue-100">We're here to help</p>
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
                            />
                            <MessageInput onSend={handleSend} isSending={isSending} />
                        </>
                    )}
                </div>
            )}
        </>
    );
}
