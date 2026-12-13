import type { Metadata } from "next";
import { Geist, Geist_Mono, Cormorant_Garamond } from "next/font/google";
import "./globals.css";
import { CartProvider } from "./components/cart/cart-provider";
import { ChatWidgetProvider } from "./components/chat-widget/chat-widget-provider";

const geistSans = Geist({
    variable: "--font-geist-sans",
    subsets: ["latin"],
});

const geistMono = Geist_Mono({
    variable: "--font-geist-mono",
    subsets: ["latin"],
});

const serif = Cormorant_Garamond({
    variable: "--font-serif-display",
    subsets: ["latin"],
    weight: ["400", "500", "600"],
});

export const metadata: Metadata = {
    title: "RAG Customer Support",
    description: "AI-powered customer support",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
    return (
        <html lang="en" className={`${geistSans.variable} ${geistMono.variable} ${serif.variable} h-full antialiased`}>
            <body className="min-h-full flex flex-col">
                <CartProvider>{children}</CartProvider>
                <ChatWidgetProvider />
            </body>
        </html>
    );
}
