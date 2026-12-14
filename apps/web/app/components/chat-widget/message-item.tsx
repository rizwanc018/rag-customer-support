import type { ChatMessageView, ChatProduct } from "@/lib/chat/types";
import { formatPrice } from "@/lib/products";
import ReactMarkdown from "react-markdown";
import { ProductIcon } from "../product-icon";

const CARD_REVEAL_DELAY_MS = 150;

function ProductCard({
    product,
    revealDelayMs,
}: {
    product: ChatProduct;
    /** Delay before the card appears; undefined shows it immediately, without animation. */
    revealDelayMs?: number;
}) {
    return (
        <li
            style={revealDelayMs === undefined ? undefined : { animationDelay: `${revealDelayMs}ms` }}
            className={`flex w-32 flex-col overflow-hidden rounded-sm border border-stone-200 bg-white ${
                revealDelayMs === undefined ? "" : "product-card-in"
            }`}
        >
            <div className="flex h-24 w-full items-center justify-center bg-stone-100 text-4xl">
                <ProductIcon name={product.name} category={product.category} fill />
            </div>
            <div className="px-2 py-1.5">
                <p className="line-clamp-2 text-xs font-medium leading-snug text-stone-900">{product.name}</p>
                <p className="mt-0.5 text-xs text-stone-600">
                    {formatPrice(product.price_paise, product.currency)}
                </p>
            </div>
        </li>
    );
}

interface MessageItemProps {
    message: ChatMessageView;
    onRetry: (messageId: string) => void;
    retryDisabled: boolean;
    isStreaming?: boolean;
}

export function MessageItem({ message, onRetry, retryDisabled, isStreaming = false }: MessageItemProps) {
    const isCustomer = message.sender_type === "customer";
    const isAssistant = message.sender_type === "assistant";

    return (
        <li className={`flex ${isCustomer ? "justify-end" : "justify-start"}`}>
            <div
                className={`max-w-[80%] rounded-sm px-3 py-2 text-sm leading-relaxed ${
                    isCustomer
                        ? "bg-black text-stone-100"
                        : "border border-stone-200 border-l-2 border-l-amber-500 bg-stone-50 text-stone-900"
                }`}
            >
                {isAssistant ? (
                    <div className="break-words">
                        <ReactMarkdown
                            skipHtml
                            components={{
                                p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
                                ul: ({ children }) => (
                                    <ul className="mb-2 list-disc space-y-1 pl-5 last:mb-0">{children}</ul>
                                ),
                                ol: ({ children }) => (
                                    <ol className="mb-2 list-decimal space-y-1 pl-5 last:mb-0">{children}</ol>
                                ),
                                h1: ({ children }) => (
                                    <h3 className="mb-2 font-serif text-base font-medium uppercase">
                                        {children}
                                    </h3>
                                ),
                                h2: ({ children }) => (
                                    <h3 className="mb-2 font-serif text-base font-medium uppercase">
                                        {children}
                                    </h3>
                                ),
                                h3: ({ children }) => (
                                    <h4 className="mb-1 font-serif text-sm font-medium uppercase">
                                        {children}
                                    </h4>
                                ),
                                code: ({ children }) => (
                                    <code className="rounded-sm bg-stone-200 px-1 py-0.5 font-mono text-xs">
                                        {children}
                                    </code>
                                ),
                                blockquote: ({ children }) => (
                                    <blockquote className="mb-2 border-l-2 border-stone-400 pl-3 text-stone-600 last:mb-0">
                                        {children}
                                    </blockquote>
                                ),
                                strong: ({ children }) => (
                                    <strong className="font-semibold">{children}</strong>
                                ),
                                a: ({ children, href }) => (
                                    <a
                                        href={href}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="font-medium text-amber-700 underline underline-offset-2 hover:text-amber-600"
                                    >
                                        {children}
                                    </a>
                                ),
                            }}
                        >
                            {message.content}
                        </ReactMarkdown>
                    </div>
                ) : (
                    <p className="whitespace-pre-wrap break-words">{message.content}</p>
                )}

                {isAssistant && message.products && message.products.length > 0 && (
                    <ul className="mt-2 flex flex-wrap gap-2">
                        {message.products.map((product, index) => (
                            <ProductCard
                                key={product.id}
                                product={product}
                                revealDelayMs={
                                    message.animateProducts ? index * CARD_REVEAL_DELAY_MS : undefined
                                }
                            />
                        ))}
                    </ul>
                )}

                {isCustomer && (
                    <div className="mt-0 flex items-center justify-end gap-1 text-[10px]">
                        {/* {message.delivery_status === "sending" && !isStreaming && (
                            <span className="opacity-70">Sending...</span>
                        )} */}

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
