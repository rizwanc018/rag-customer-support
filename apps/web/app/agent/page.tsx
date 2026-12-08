"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { getCurrentAgent, getWaitingConversations, getAssignedConversations } from "@/lib/agent/api";

import type { Agent, AgentConversation } from "@/lib/agent/types";

import { ApiError } from "@/lib/chat/api";
import { supabase } from "@/lib/supabase/client";
import { ConversationList } from "./components/conversation-list";
import { ConversationPanel } from "./components/conversation-panel";

type ConversationTab = "waiting" | "assigned";
const DASHBOARD_POLL_INTERVAL_MS = 5000;

export default function AgentDashboardPage() {
    const router = useRouter();

    const [agent, setAgent] = useState<Agent | null>(null);
    const [waiting, setWaiting] = useState<AgentConversation[]>([]);
    const [assigned, setAssigned] = useState<AgentConversation[]>([]);
    const [activeTab, setActiveTab] = useState<ConversationTab>("waiting");
    const [selectedConversationId, setSelectedConversationId] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const loadingRef = useRef(false);

    const loadDashboard = useCallback(async () => {
        if (loadingRef.current) return;

        loadingRef.current = true;

        try {
            const currentAgent = await getCurrentAgent();

            const [waitingConversations, assignedConversations] = await Promise.all([
                getWaitingConversations(),
                getAssignedConversations(),
            ]);

            setAgent(currentAgent);
            setWaiting(waitingConversations);
            setAssigned(assignedConversations);
            setError(null);
        } catch (error) {
            if (error instanceof ApiError && (error.status === 401 || error.status === 403)) {
                setAgent(null);
                setWaiting([]);
                setAssigned([]);

                await supabase.auth.signOut();
                router.replace("/agent/login");
                return;
            }

            setError("Unable to load the dashboard.");
        } finally {
            loadingRef.current = false;
            setIsLoading(false);
        }
    }, [router]);

    const handleRefresh = () => {
        if (loadingRef.current) return;

        setIsLoading(true);
        setError(null);

        void loadDashboard();
    };

    useEffect(() => {
        const timeoutId = window.setTimeout(() => {
            void loadDashboard();
        }, 0);

        return () => window.clearTimeout(timeoutId);
    }, [loadDashboard]);

    const agentId = agent?.id;

    useEffect(() => {
        if (!agentId) return;

        const intervalId = window.setInterval(() => {
            void loadDashboard();
        }, DASHBOARD_POLL_INTERVAL_MS);

        return () => window.clearInterval(intervalId);
    }, [agentId, loadDashboard]);

    const handleLogout = async () => {
        const { error } = await supabase.auth.signOut();

        if (error) {
            setError("Unable to sign out.");
            return;
        }

        router.replace("/agent/login");
    };

    const selectedConversation =
        [...waiting, ...assigned].find((conversation) => conversation.id === selectedConversationId) ?? null;

    const conversations = activeTab === "waiting" ? waiting : assigned;

    if (!agent) {
        return (
            <main className="flex min-h-screen flex-col items-center justify-center gap-4">
                <p>{error ?? (isLoading ? "Loading dashboard..." : "Redirecting...")}</p>

                {error && (
                    <button
                        onClick={handleRefresh}
                        disabled={isLoading}
                        className="rounded border px-4 py-2 disabled:opacity-50"
                    >
                        Retry
                    </button>
                )}
            </main>
        );
    }

    const handleConversationUpdated = (conversation: AgentConversation) => {
        setWaiting((previous) => previous.filter((item) => item.id !== conversation.id));

        setAssigned((previous) => [conversation, ...previous.filter((item) => item.id !== conversation.id)]);

        setActiveTab("assigned");
    };

    return (
        <main className="flex h-screen flex-col bg-white text-gray-900">
            <header className="flex items-center justify-between border-b p-4">
                <h1 className="text-xl font-semibold">Support Dashboard</h1>

                <div className="flex items-center gap-4">
                    <span className="text-sm">{agent.name}</span>

                    <button
                        onClick={handleRefresh}
                        disabled={isLoading}
                        className="rounded border px-3 py-2 disabled:opacity-50"
                    >
                        {isLoading ? "Refreshing..." : "Refresh"}
                    </button>

                    <button onClick={handleLogout} className="rounded border px-3 py-2">
                        Logout
                    </button>
                </div>
            </header>

            {error && (
                <p role="alert" className="bg-red-50 p-3 text-red-600">
                    {error}
                </p>
            )}

            <div className="flex min-h-0 flex-1">
                <aside className="flex w-80 shrink-0 flex-col border-r">
                    <div className="flex border-b">
                        <button
                            onClick={() => setActiveTab("waiting")}
                            className={`flex-1 p-3 ${
                                activeTab === "waiting" ? "border-b-2 border-blue-600" : ""
                            }`}
                        >
                            Waiting ({waiting.length})
                        </button>

                        <button
                            onClick={() => setActiveTab("assigned")}
                            className={`flex-1 p-3 ${
                                activeTab === "assigned" ? "border-b-2 border-blue-600" : ""
                            }`}
                        >
                            Assigned ({assigned.length})
                        </button>
                    </div>

                    <div className="flex-1 overflow-y-auto">
                        <ConversationList
                            conversations={conversations}
                            selectedConversationId={selectedConversationId}
                            onSelect={(conversation) => setSelectedConversationId(conversation.id)}
                        />
                    </div>
                </aside>

                <section className="flex min-w-0 flex-1">
                    {selectedConversation ? (
                        <ConversationPanel
                            key={selectedConversation.id}
                            conversation={selectedConversation}
                            agentId={agent.id}
                            onConversationUpdated={handleConversationUpdated}
                        />
                    ) : (
                        <div className="flex flex-1 items-center justify-center">
                            <p className="text-gray-500">Select a conversation</p>
                        </div>
                    )}
                </section>
            </div>
        </main>
    );
}
