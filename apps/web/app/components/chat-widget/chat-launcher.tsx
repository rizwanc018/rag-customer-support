"use client";

interface ChatLauncherProps {
    onClick: () => void;
}

export function ChatLauncher({ onClick }: ChatLauncherProps) {
    return (
        <button
            type="button"
            onClick={onClick}
            aria-label="Open support chat"
            className="fixed bottom-6 right-6 z-50 flex h-14 w-14 items-center justify-center rounded-full bg-black text-amber-500 shadow-lg ring-1 ring-amber-500/60 transition hover:bg-stone-900 hover:text-amber-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-500"
        >
            <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                className="h-6 w-6"
                aria-hidden="true"
            >
                <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    d="M8 10h8M8 14h5m-8 6 3.5-3H17a3 3 0 0 0 3-3V7a3 3 0 0 0-3-3H7a3 3 0 0 0-3 3v10l1 3Z"
                />
            </svg>
        </button>
    );
}
