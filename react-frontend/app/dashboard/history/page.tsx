"use client";
import { useState, useEffect } from "react";
import { api, Workspace, Conversation, Message } from "@/lib/api";
import { Card, CardBody } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { History, Trash2, ChevronDown, ChevronUp, FileText } from "lucide-react";
import { formatDate } from "@/lib/utils";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function HistoryPage() {
  const [workspaces, setWorkspaces]       = useState<Workspace[]>([]);
  const [selectedWs, setSelectedWs]       = useState<Workspace | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [expanded, setExpanded]           = useState<Record<number, Message[]>>({});
  const [loading, setLoading]             = useState<Record<number, boolean>>({});

  useEffect(() => { api.getWorkspaces().then(ws => { setWorkspaces(ws); if (ws.length) setSelectedWs(ws[0]); }); }, []);
  useEffect(() => {
    if (selectedWs) api.getConversations(selectedWs.id).then(setConversations);
  }, [selectedWs]);

  const toggle = async (conv: Conversation) => {
    if (expanded[conv.id]) { setExpanded(e => { const n = { ...e }; delete n[conv.id]; return n; }); return; }
    setLoading(l => ({ ...l, [conv.id]: true }));
    const data = await api.getConversation(conv.id);
    setExpanded(e => ({ ...e, [conv.id]: data.messages }));
    setLoading(l => ({ ...l, [conv.id]: false }));
  };

  const deleteConv = async (id: number) => {
    await api.deleteConversation(id);
    setConversations(c => c.filter(x => x.id !== id));
    setExpanded(e => { const n = { ...e }; delete n[id]; return n; });
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-white">Conversation History</h1>
          <p className="text-gray-500 text-sm mt-1">Browse your past Q&A sessions</p>
        </div>
        <select
          value={selectedWs?.id || ""}
          onChange={e => setSelectedWs(workspaces.find(w => w.id === Number(e.target.value)) || null)}
          className="bg-gray-800 border border-gray-700 rounded-xl px-3 py-2.5 text-sm text-gray-200 focus:outline-none focus:border-indigo-500"
        >
          {workspaces.map(w => <option key={w.id} value={w.id}>{w.name}</option>)}
        </select>
      </div>

      {conversations.length === 0 ? (
        <div className="text-center py-24">
          <History className="w-10 h-10 text-gray-700 mx-auto mb-3" />
          <p className="text-gray-500">No conversations yet in this workspace.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {conversations.map(conv => (
            <Card key={conv.id}>
              <div
                className="flex items-center justify-between px-6 py-4 cursor-pointer hover:bg-gray-800/30 transition-colors rounded-2xl"
                onClick={() => toggle(conv)}
              >
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-indigo-500/10 border border-indigo-500/15 flex items-center justify-center">
                    <span className="text-sm">💬</span>
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-gray-200">{conv.title || "Untitled Conversation"}</p>
                    <p className="text-xs text-gray-600 mt-0.5">Updated {formatDate(conv.updated_at)}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <button
                    onClick={e => { e.stopPropagation(); deleteConv(conv.id); }}
                    className="text-gray-600 hover:text-red-400 transition-colors p-1.5 rounded-lg hover:bg-red-500/10"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                  {loading[conv.id]
                    ? <div className="w-4 h-4 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
                    : expanded[conv.id]
                      ? <ChevronUp className="w-4 h-4 text-gray-500" />
                      : <ChevronDown className="w-4 h-4 text-gray-500" />}
                </div>
              </div>

              {expanded[conv.id] && (
                <div className="px-6 pb-5 space-y-3 border-t border-gray-800 pt-4">
                  {expanded[conv.id].map(msg => (
                    <div key={msg.id} className={`flex gap-3 ${msg.role === "user" ? "flex-row-reverse" : ""}`}>
                      <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs flex-shrink-0 ${
                        msg.role === "user" ? "bg-indigo-600/30 border border-indigo-500/30" : "bg-gray-800 border border-gray-700"
                      }`}>
                        {msg.role === "user" ? "🧑" : "🤖"}
                      </div>
                      <div className={`max-w-[85%] px-4 py-3 rounded-2xl text-sm ${
                        msg.role === "user"
                          ? "bg-indigo-600/15 border border-indigo-500/20 text-indigo-100 rounded-tr-sm"
                          : "bg-gray-800/60 border border-gray-700 text-gray-300 rounded-tl-sm"
                      }`}>
                        {msg.role === "user" ? (
                          <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                        ) : (
                          <ReactMarkdown
                            remarkPlugins={[remarkGfm]}
                            components={{
                              p:      ({ children }) => <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>,
                              strong: ({ children }) => <strong className="font-bold text-white">{children}</strong>,
                              ul:     ({ children }) => <ul className="list-disc list-inside space-y-1 my-2 ml-2">{children}</ul>,
                              ol:     ({ children }) => <ol className="list-decimal list-inside space-y-1 my-2 ml-2">{children}</ol>,
                              li:     ({ children }) => <li className="leading-relaxed">{children}</li>,
                              code:   ({ children }) => <code className="bg-gray-900 text-indigo-300 px-1 py-0.5 rounded text-xs font-mono">{children}</code>,
                            }}
                          >
                            {msg.content}
                          </ReactMarkdown>
                        )}
                        {msg.role === "assistant" && msg.sources && msg.sources.length > 0 && (
                          <div className="mt-2 flex items-center gap-1 text-xs text-indigo-400">
                            <FileText className="w-3 h-3" />
                            {msg.sources.length} source{msg.sources.length > 1 ? "s" : ""} cited
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
