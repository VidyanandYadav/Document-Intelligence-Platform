"use client";
import { useState, useEffect } from "react";
import { api, Workspace, Document } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { GitCompare, CheckSquare, Square } from "lucide-react";
import { fileIcon } from "@/lib/utils";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function ComparePage() {
  const [workspaces, setWorkspaces]   = useState<Workspace[]>([]);
  const [selectedWs, setSelectedWs]   = useState<Workspace | null>(null);
  const [documents, setDocuments]     = useState<Document[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [question, setQuestion]       = useState("Compare the main topics, findings, and conclusions of these documents.");
  const [result, setResult]           = useState<any>(null);
  const [loading, setLoading]         = useState(false);

  useEffect(() => { api.getWorkspaces().then(ws => { setWorkspaces(ws); if (ws.length) setSelectedWs(ws[0]); }); }, []);
  useEffect(() => {
    if (selectedWs) {
      api.getDocuments(selectedWs.id).then(r => setDocuments(r.documents.filter(d => d.is_processed)));
      setSelectedIds([]); setResult(null);
    }
  }, [selectedWs]);

  const toggle = (id: number) =>
    setSelectedIds(ids => ids.includes(id) ? ids.filter(i => i !== id) : [...ids, id]);

  const run = async () => {
    if (!selectedWs || selectedIds.length < 2) return;
    setLoading(true); setResult(null);
    try { setResult(await api.compare(selectedWs.id, selectedIds, question)); }
    catch (err: any) { alert(err.message); }
    finally { setLoading(false); }
  };

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-white">Compare Documents</h1>
        <p className="text-gray-500 text-sm mt-1">Select 2+ documents and let Gemini analyse differences and similarities</p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Controls */}
        <div className="xl:col-span-1 space-y-4">
          <Card>
            <CardBody>
              <label className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2 block">Workspace</label>
              <select
                value={selectedWs?.id || ""}
                onChange={e => setSelectedWs(workspaces.find(w => w.id === Number(e.target.value)) || null)}
                className="w-full bg-gray-800 border border-gray-700 rounded-xl px-3 py-2.5 text-sm text-gray-200 focus:outline-none focus:border-indigo-500 mb-4"
              >
                {workspaces.map(w => <option key={w.id} value={w.id}>{w.name}</option>)}
              </select>

              <label className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2 block">
                Select Documents <span className="text-indigo-400">({selectedIds.length} selected)</span>
              </label>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {documents.length === 0 && (
                  <p className="text-xs text-gray-600 py-4 text-center">No processed documents</p>
                )}
                {documents.map(doc => {
                  const selected = selectedIds.includes(doc.id);
                  return (
                    <button
                      key={doc.id}
                      onClick={() => toggle(doc.id)}
                      className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-left transition-all border ${
                        selected
                          ? "bg-indigo-600/15 border-indigo-500/30 text-indigo-200"
                          : "bg-gray-800/40 border-gray-700/50 text-gray-400 hover:border-gray-600"
                      }`}
                    >
                      {selected ? <CheckSquare className="w-4 h-4 text-indigo-400 flex-shrink-0" /> : <Square className="w-4 h-4 flex-shrink-0" />}
                      <span className="text-xs truncate">{fileIcon(doc.file_type)} {doc.filename}</span>
                    </button>
                  );
                })}
              </div>

              <div className="mt-4">
                <label className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2 block">Question</label>
                <textarea
                  value={question}
                  onChange={e => setQuestion(e.target.value)}
                  rows={3}
                  className="w-full bg-gray-800 border border-gray-700 rounded-xl px-3 py-2.5 text-sm text-gray-200 resize-none focus:outline-none focus:border-indigo-500"
                />
              </div>

              <Button
                className="w-full mt-4"
                onClick={run}
                loading={loading}
                disabled={selectedIds.length < 2}
              >
                <GitCompare className="w-4 h-4" />
                {selectedIds.length < 2 ? "Select 2+ documents" : `Compare ${selectedIds.length} Documents`}
              </Button>
            </CardBody>
          </Card>
        </div>

        {/* Results */}
        <div className="xl:col-span-2">
          {!result && !loading && (
            <div className="flex flex-col items-center justify-center h-full py-24 text-center">
              <div className="w-16 h-16 rounded-2xl bg-gray-800 border border-gray-700 flex items-center justify-center mb-4">
                <GitCompare className="w-7 h-7 text-gray-600" />
              </div>
              <h3 className="text-gray-400 font-semibold mb-2">No comparison yet</h3>
              <p className="text-gray-600 text-sm">Select at least 2 documents and click Compare</p>
            </div>
          )}
          {result && (
            <Card>
              <CardBody>
                <div className="flex items-center gap-3 mb-4 pb-4 border-b border-gray-800">
                  <div className="w-9 h-9 rounded-xl bg-indigo-500/15 border border-indigo-500/20 flex items-center justify-center">
                    <GitCompare className="w-4 h-4 text-indigo-400" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-white text-sm">Comparison Results</h3>
                    <p className="text-xs text-gray-500">{result.documents_compared?.join(" vs ")}</p>
                  </div>
                </div>
                <div className="prose prose-sm prose-invert max-w-none">
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                      p:      ({ children }) => <p className="mb-3 last:mb-0 leading-relaxed text-gray-300">{children}</p>,
                      strong: ({ children }) => <strong className="font-bold text-white">{children}</strong>,
                      h1:     ({ children }) => <h1 className="text-lg font-bold text-white mt-4 mb-2">{children}</h1>,
                      h2:     ({ children }) => <h2 className="text-base font-bold text-white mt-4 mb-2">{children}</h2>,
                      h3:     ({ children }) => <h3 className="text-sm font-semibold text-gray-100 mt-3 mb-1">{children}</h3>,
                      ul:     ({ children }) => <ul className="list-disc list-inside space-y-1.5 my-2 ml-2">{children}</ul>,
                      ol:     ({ children }) => <ol className="list-decimal list-inside space-y-1.5 my-2 ml-2">{children}</ol>,
                      li:     ({ children }) => <li className="text-gray-300 leading-relaxed">{children}</li>,
                      hr:     () => <hr className="border-gray-700 my-4" />,
                      blockquote: ({ children }) => <blockquote className="border-l-2 border-indigo-500/40 pl-3 my-2 text-gray-400 italic">{children}</blockquote>,
                    }}
                  >
                    {result.comparison}
                  </ReactMarkdown>
                </div>
              </CardBody>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
