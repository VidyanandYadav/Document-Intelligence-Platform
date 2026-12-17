"use client";
import { useState, useEffect, useRef } from "react";
import { api, Workspace, Conversation, Message, Source } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Send, Plus, Trash2, FileText, ChevronDown, ChevronUp } from "lucide-react";
import { cn } from "@/lib/utils";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function ChatPage() {
  const [workspaces, setWorkspaces]       = useState<Workspace[]>([]);
  const [selectedWs, setSelectedWs]       = useState<Workspace | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConv, setCurrentConv]     = useState<number | null>(null);
  const [messages, setMessages]           = useState<Message[]>([]);
  const [question, setQuestion]           = useState("");
  const [loading, setLoading]             = useState(false);
  const [topK, setTopK]                   = useState(5);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.getWorkspaces().then(ws => {
      setWorkspaces(ws);
      if (ws.length) setSelectedWs(ws[0]);
    });
  }, []);

  useEffect(() => {
    if (!selectedWs) return;
    api.getConversations(selectedWs.id).then(setConversations);
    setCurrentConv(null); setMessages([]);
  }, [selectedWs]);

  useEffect(() => {
    if (!currentConv) return;
    api.getConversation(currentConv).then(c => setMessages(c.messages));
  }, [currentConv]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = async () => {
    if (!question.trim() || !selectedWs || loading) return;
    const q = question.trim();
    setQuestion(""); setLoading(true);
    setMessages(m => [...m, { id: Date.now(), role: "user", content: q, created_at: new Date().toISOString() }]);
    try {
      const res = await api.query({ question: q, workspace_id: selectedWs.id, conversation_id: currentConv ?? undefined, top_k: topK });
      setCurrentConv(res.conversation_id);
      const updated = await api.getConversation(res.conversation_id);
      setMessages(updated.messages);
      const convs = await api.getConversations(selectedWs.id);
      setConversations(convs);
    } catch (err: any) {
      setMessages(m => [...m, { id: Date.now() + 1, role: "assistant", content: `Error: ${err.message}`, created_at: new Date().toISOString() }]);
    } finally {
      setLoading(false);
    }
  };

  const deleteConv = async (id: number) => {
    await api.deleteConversation(id);
    if (currentConv === id) { setCurrentConv(null); setMessages([]); }
    if (selectedWs) api.getConversations(selectedWs.id).then(setConversations);
  };

  return (
    <div className="flex gap-6 h-[calc(100vh-64px)]">
      {/* Conversation list */}
      <div className="w-64 flex flex-col gap-3 flex-shrink-0">
        {/* Workspace selector */}
        <div>
          <label className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5 block">Workspace</label>
          <select
            value={selectedWs?.id || ""}
            onChange={e => setSelectedWs(workspaces.find(w => w.id === Number(e.target.value)) || null)}
            className="w-full bg-gray-800 border border-gray-700 rounded-xl px-3 py-2.5 text-sm text-gray-200 focus:outline-none focus:border-indigo-500"
          >
            {workspaces.map(w => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
        </div>

        <Button onClick={() => { setCurrentConv(null); setMessages([]); }} size="sm" className="w-full">
          <Plus className="w-4 h-4" /> New Chat
        </Button>

        <div className="flex-1 overflow-y-auto space-y-1">
          <p className="text-[10px] font-semibold text-gray-600 uppercase tracking-widest px-1 mb-2">Recent</p>
          {conversations.map(conv => (
            <div
              key={conv.id}
              className={cn(
                "group flex items-center gap-2 px-3 py-2.5 rounded-xl cursor-pointer transition-all",
                currentConv === conv.id
                  ? "bg-indigo-600/20 border border-indigo-500/25 text-indigo-300"
                  : "hover:bg-gray-800/60 text-gray-400 hover:text-gray-200 border border-transparent"
              )}
              onClick={() => setCurrentConv(conv.id)}
            >
              <span className="flex-1 text-xs truncate">{conv.title || "Untitled"}</span>
              <button
                onClick={e => { e.stopPropagation(); deleteConv(conv.id); }}
                className="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400 transition-all"
              >
                <Trash2 className="w-3 h-3" />
              </button>
            </div>
          ))}
          {conversations.length === 0 && (
            <p className="text-xs text-gray-600 text-center py-4">No conversations yet</p>
          )}
        </div>
      </div>

      {/* Chat area */}
      <div className="flex-1 flex flex-col">
        <Card className="flex-1 flex flex-col overflow-hidden">
          {/* Header */}
          <div className="flex items-center justify-between px-6 py-4 border-b border-gray-800">
            <div>
              <h1 className="text-lg font-bold text-white">Ask Questions</h1>
              <p className="text-xs text-gray-500 mt-0.5">
                {selectedWs ? `Searching in: ${selectedWs.name}` : "Select a workspace to begin"}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <label className="text-xs text-gray-500">Sources:</label>
              <input
                type="number" min={1} max={10} value={topK}
                onChange={e => setTopK(Number(e.target.value))}
                className="w-14 bg-gray-800 border border-gray-700 rounded-lg px-2 py-1 text-sm text-gray-200 text-center focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
            {messages.length === 0 && (
              <div className="flex flex-col items-center justify-center h-full text-center">
                <div className="w-16 h-16 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center mb-4">
                  <span className="text-3xl">💡</span>
                </div>
                <h3 className="text-gray-300 font-semibold mb-2">Start a conversation</h3>
                <p className="text-gray-600 text-sm max-w-sm">
                  Ask anything about your documents. Try:
                </p>
                {["What is the main contribution of this research?",
                  "What are the prohibited uses of AI tools?",
                  "Summarise the key findings."].map(ex => (
                  <button
                    key={ex}
                    onClick={() => setQuestion(ex)}
                    className="mt-2 text-xs text-indigo-400 hover:text-indigo-300 bg-indigo-500/8 hover:bg-indigo-500/15 border border-indigo-500/20 rounded-lg px-3 py-2 transition-colors"
                  >
                    &ldquo;{ex}&rdquo;
                  </button>
                ))}
              </div>
            )}

            {messages.map(msg => (
              <MessageBubble key={msg.id} message={msg} />
            ))}

            {loading && (
              <div className="flex gap-3">
                <div className="w-8 h-8 rounded-full bg-indigo-600/20 border border-indigo-500/20 flex items-center justify-center flex-shrink-0">
                  🤖
                </div>
                <div className="bg-gray-800/60 border border-gray-700 rounded-2xl rounded-tl-sm px-4 py-3">
                  <div className="flex gap-1">
                    {[0,1,2].map(i => (
                      <div key={i} className="w-2 h-2 rounded-full bg-indigo-400 animate-bounce" style={{ animationDelay: `${i * 0.15}s` }} />
                    ))}
                  </div>
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Input */}
          <div className="px-6 py-4 border-t border-gray-800">
            <div className="flex gap-3">
              <textarea
                value={question}
                onChange={e => setQuestion(e.target.value)}
                onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSend(); } }}
                placeholder="Ask a question about your documents... (Enter to send)"
                rows={2}
                className="flex-1 bg-gray-800/60 border border-gray-700 rounded-xl px-4 py-3 text-sm text-gray-200 placeholder:text-gray-500 resize-none focus:outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 transition-all"
              />
              <Button onClick={handleSend} loading={loading} disabled={!question.trim() || !selectedWs} className="self-end px-5">
                <Send className="w-4 h-4" />
              </Button>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}

function MessageBubble({ message }: { message: Message }) {
  const [showSources, setShowSources] = useState(false);
  const isUser = message.role === "user";

  return (
    <div className={cn("flex gap-3", isUser && "flex-row-reverse")}>
      <div className={cn(
        "w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 text-sm",
        isUser ? "bg-indigo-600/30 border border-indigo-500/30" : "bg-gray-800 border border-gray-700"
      )}>
        {isUser ? "🧑" : "🤖"}
      </div>
      <div className={cn("max-w-[80%]", isUser && "items-end flex flex-col")}>
        <div className={cn(
          "px-4 py-3 rounded-2xl text-sm leading-relaxed",
          isUser
            ? "bg-indigo-600/20 border border-indigo-500/25 text-indigo-100 rounded-tr-sm"
            : "bg-gray-800/60 border border-gray-700 text-gray-200 rounded-tl-sm"
        )}>
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="markdown-body">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  p:      ({ children }) => <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>,
                  strong: ({ children }) => <strong className="font-bold text-white">{children}</strong>,
                  em:     ({ children }) => <em className="italic text-gray-300">{children}</em>,
                  h1:     ({ children }) => <h1 className="text-lg font-bold text-white mt-3 mb-2">{children}</h1>,
                  h2:     ({ children }) => <h2 className="text-base font-bold text-white mt-3 mb-2">{children}</h2>,
                  h3:     ({ children }) => <h3 className="text-sm font-bold text-gray-100 mt-2 mb-1">{children}</h3>,
                  ul:     ({ children }) => <ul className="list-disc list-inside space-y-1 my-2 ml-2">{children}</ul>,
                  ol:     ({ children }) => <ol className="list-decimal list-inside space-y-1 my-2 ml-2">{children}</ol>,
                  li:     ({ children }) => <li className="text-gray-200 leading-relaxed">{children}</li>,
                  code:   ({ children }) => <code className="bg-gray-900 text-indigo-300 px-1.5 py-0.5 rounded text-xs font-mono">{children}</code>,
                  pre:    ({ children }) => <pre className="bg-gray-900 border border-gray-700 rounded-xl p-3 my-2 overflow-x-auto text-xs font-mono text-gray-300">{children}</pre>,
                  blockquote: ({ children }) => <blockquote className="border-l-2 border-indigo-500/40 pl-3 my-2 text-gray-400 italic">{children}</blockquote>,
                  a:      ({ href, children }) => <a href={href} target="_blank" rel="noopener noreferrer" className="text-indigo-400 hover:text-indigo-300 underline underline-offset-2">{children}</a>,
                  hr:     () => <hr className="border-gray-700 my-3" />,
                  table:  ({ children }) => <table className="w-full border-collapse my-2 text-xs">{children}</table>,
                  th:     ({ children }) => <th className="border border-gray-700 px-3 py-1.5 bg-gray-800 text-gray-200 font-semibold text-left">{children}</th>,
                  td:     ({ children }) => <td className="border border-gray-700 px-3 py-1.5 text-gray-300">{children}</td>,
                }}
              >
                {message.content}
              </ReactMarkdown>
            </div>
          )}
        </div>
        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="mt-2">
            <button
              onClick={() => setShowSources(s => !s)}
              className="flex items-center gap-1.5 text-xs text-indigo-400 hover:text-indigo-300 transition-colors"
            >
              <FileText className="w-3 h-3" />
              {message.sources.length} source{message.sources.length > 1 ? "s" : ""} cited
              {showSources ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </button>
            {showSources && (
              <div className="mt-2 space-y-2">
                {message.sources.map((src, i) => (
                  <SourceCard key={i} source={src} />
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function SourceCard({ source }: { source: Source }) {
  const pct = Math.round(source.relevance_score * 100);
  const color = pct >= 70 ? "success" : pct >= 40 ? "warning" : "danger";
  const ext = source.filename.split(".").pop()?.toUpperCase() || "";
  const icon = ({ PDF: "📕", DOCX: "📘", TXT: "📄" }[ext] || "📄");

  return (
    <div className="bg-gray-900/80 border border-gray-800 rounded-xl px-4 py-3">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <span>{icon}</span>
          <span className="text-xs font-semibold text-gray-300">{source.filename}</span>
          <span className="text-xs text-gray-600">— Page {source.page_number ?? "?"}</span>
        </div>
        <Badge variant={color}>{pct}% match</Badge>
      </div>
      {source.excerpt && (
        <p className="text-xs text-gray-500 leading-relaxed border-l-2 border-indigo-500/30 pl-3 italic">
          {source.excerpt}
        </p>
      )}
    </div>
  );
}
