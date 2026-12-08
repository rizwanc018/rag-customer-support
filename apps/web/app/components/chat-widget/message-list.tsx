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

    useEffect(() => {
        const container = containerRef.current;

        if (container) {
            container.scrollTop = container.scrollHeight;
        }
    }, [messages]);

    return (
        <div ref={containerRef} role="log" aria-label="Conversation" className="flex-1 overflow-y-auto p-4">
            {messages.length === 0 ? (
                <div>Your conversation will appear here.</div>
            ) : (
                <ul className="space-y-3">
                    {messages.map((message) => (
                        <MessageItem
                            key={message.id}
                            message={message}
                            onRetry={onRetry}
                            retryDisabled={retryDisabled}
                        />
                    ))}
                </ul>
            )}
        </div>
    );
}
