"use client";

import { usePathname } from "next/navigation";
import { ChatWidget } from "./chat-widget";

export function ChatWidgetProvider() {
    const pathname = usePathname();

    if (pathname === "/agent" || pathname.startsWith("/agent/")) {
        return null;
    }

    return <ChatWidget />;
}
