import type { ChatMessageView } from "@/lib/chat/types";

interface MessageItemProps {
    message: ChatMessageView;
    onRetry: (messageId: string) => void;
    retryDisabled: boolean;
}

export function MessageItem({ message, onRetry, retryDisabled }: MessageItemProps) {
    const isCustomer = message.sender_type === "customer";

    return (
        <li className={`flex ${isCustomer ? "justify-end" : "justify-start"}`}>
            <div
                className={`max-w-[80%] rounded-sm px-3 py-2 ${
                    isCustomer ? "bg-black text-stone-100" : "bg-stone-100 text-stone-900"
                }`}
            >
                <p className="whitespace-pre-wrap break-words">{message.content}</p>

                {isCustomer && (
                    <div className="mt-0 flex items-center justify-end gap-1 text-[10px]">
                        {message.delivery_status === "sending" && (
                            <span className="opacity-70">Sending...</span>
                        )}

                        {/* {message.delivery_status === "sent" && <span className="opacity-70">Sent</span>} */}

                        {message.delivery_status === "failed" && (
                            <>
                                <span className="text-red-200">Retry</span>

                                <button
                                    type="button"
                                    disabled={retryDisabled}
                                    onClick={() => onRetry(message.id)}
                                    aria-label="Retry sending message"
                                    title="Retry sending message"
                                    className="rounded p-1 hover:bg-stone-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white"
                                >
                                    <span aria-hidden="true">↻</span>
                                </button>
                            </>
                        )}
                    </div>
                )}
            </div>
        </li>
    );
}
