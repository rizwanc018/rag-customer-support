"use client";

import { useEffect, useRef } from "react";
import { MessageItem } from "./message-item";
import type { ChatMessageView } from "@/lib/chat/types";

interface MessageListProps {
    messages: ChatMessageView[];
    onRetry: (messageId: string) => void;
    retryDisabled: boolean;
}

export function MessageList({ messages, onRetry, retryDisabled }: MessageListProps) {
    const containerRef = useRef<HTMLDivElement>(null);
    const isStreaming = messages.some(
        (message) => message.sender_type === "assistant" && message.delivery_status === "sending",
    );

    const stickToBottomRef = useRef(true);

    const handleScroll = () => {
        const container = containerRef.current;

        if (container) {
            stickToBottomRef.current =
                container.scrollHeight - container.scrollTop - container.clientHeight < 80;
        }
    };

    useEffect(() => {
        const container = containerRef.current;

        if (container && stickToBottomRef.current) {
            container.scrollTop = container.scrollHeight;
        }
    }, [messages]);

    return (
        <div ref={containerRef} onScroll={handleScroll} role="log" aria-label="Conversation" className="flex-1 overflow-y-auto p-4">
            {messages.length === 0 ? (
                <div className="flex h-full flex-col items-center justify-center gap-2 text-center">
                    <h3 className="font-serif text-xl font-medium uppercase ">
                        Hi! I&apos;m your AI shopping assistant
                    </h3>

                    <p className="text-sm text-stone-500">
                        Ask us about products, orders, returns, or anything else related to our store.
                    </p>
                </div>
            ) : (
                <ul className="space-y-3">
                    {messages.map((message) => (
                        <MessageItem
                            key={message.clientKey ?? message.id}
                            message={message}
                            onRetry={onRetry}
                            retryDisabled={retryDisabled}
                            isStreaming={isStreaming}
                        />
                    ))}
                </ul>
            )}
        </div>
    );
}
