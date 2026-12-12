"use client";

import { useRef, useState, type KeyboardEvent, type SubmitEvent } from "react";

const MAX_MESSAGE_LENGTH = 5000;

interface MessageInputProps {
    onSend: (content: string) => Promise<void>;
    isSending: boolean;
}
export function MessageInput({ onSend, isSending }: MessageInputProps) {
    const [value, setValue] = useState("");
    const content = value.trim();
    const sendingRef = useRef(false);

    const submit = async () => {
        if (!content || isSending || sendingRef.current) return;
        sendingRef.current = true;
        try {
            await onSend(content);
            setValue("");
        } catch {
            // Keep the input value so the customer can retry.
            // The parent displays the error.
        } finally {
            sendingRef.current = false;
        }
    };

    const handleSubmit = (event: SubmitEvent<HTMLFormElement>) => {
        event.preventDefault();
        void submit();
    };

    const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
        if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault();
            void submit();
        }
    };

    return (
        <form onSubmit={handleSubmit} className="flex items-end gap-2 border-t border-stone-200 p-3">
            <textarea
                value={value}
                onChange={(event) => setValue(event.target.value)}
                onKeyDown={handleKeyDown}
                rows={1}
                maxLength={MAX_MESSAGE_LENGTH}
                placeholder="Type your message..."
                aria-label="Message"
                disabled={isSending}
                autoFocus
                className="field-sizing-content max-h-24 flex-1 resize-none rounded-sm border border-stone-300 px-3 py-2 text-sm text-stone-900 placeholder:text-stone-400 focus:border-amber-600 focus:outline-none"
            />
            <button
                type="submit"
                disabled={!content || isSending}
                className="rounded-sm bg-black px-3 py-2 text-xs font-medium uppercase tracking-[0.15em] text-amber-400 transition hover:bg-stone-900 disabled:cursor-not-allowed disabled:opacity-50"
            >
                {isSending ? "Sending..." : "Send"}
            </button>
        </form>
    );
}
