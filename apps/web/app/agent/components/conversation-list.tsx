import type { AgentConversation } from "@/lib/agent/types";

interface ConversationListProps {
    conversations: AgentConversation[];
    selectedConversationId: string | null;
    onSelect: (conversation: AgentConversation) => void;
}

export function ConversationList({ conversations, selectedConversationId, onSelect }: ConversationListProps) {
    if (conversations.length === 0) {
        return <p className="p-4 text-sm text-gray-500">No conversations found.</p>;
    }

    return (
        <div className="divide-y divide-[#D8DCDE]">
            {conversations.map((conversation) => (
                <button
                    key={conversation.id}
                    type="button"
                    onClick={() => onSelect(conversation)}
                    className={`w-full p-4 text-left hover:bg-[#E9EBED] ${
                        selectedConversationId === conversation.id ? "bg-white border-l-4 border-[#03363D]" : ""
                    }`}
                >
                    <p className="font-medium">Visitor #{conversation.id.slice(0, 8)}</p>

                    <p className="mt-1 text-sm text-gray-500">{conversation.status.replaceAll("_", " ")}</p>

                    <p className="mt-1 text-xs text-gray-400">
                        {new Date(conversation.updated_at).toLocaleString()}
                    </p>
                </button>
            ))}
        </div>
    );
}
