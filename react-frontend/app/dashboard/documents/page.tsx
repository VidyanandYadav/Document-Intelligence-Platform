"use client";
import { useState, useEffect, useRef } from "react";
import { api, Workspace, Document } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Upload, Trash2, FileText, CheckCircle, XCircle, Clock } from "lucide-react";
import { formatFileSize, formatDate, fileIcon } from "@/lib/utils";

export default function DocumentsPage() {
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedWs, setSelectedWs] = useState<Workspace | null>(null);
  const [documents, setDocuments]   = useState<Document[]>([]);
  const [uploading, setUploading]   = useState(false);
  const [summaries, setSummaries]   = useState<Record<number, string>>({});
  const [sumLoading, setSumLoading] = useState<Record<number, boolean>>({});
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.getWorkspaces().then(ws => { setWorkspaces(ws); if (ws.length) setSelectedWs(ws[0]); });
  }, []);

  useEffect(() => {
    if (selectedWs) api.getDocuments(selectedWs.id).then(r => setDocuments(r.documents));
  }, [selectedWs]);

  const upload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !selectedWs) return;
    setUploading(true);
    try {
      await api.uploadDocument(selectedWs.id, file);
      const r = await api.getDocuments(selectedWs.id);
      setDocuments(r.documents);
    } catch (err: any) { alert(err.message); }
    finally { setUploading(false); if (fileRef.current) fileRef.current.value = ""; }
  };

  const deleteDoc = async (id: number) => {
    if (!confirm("Delete this document and its vectors?")) return;
    await api.deleteDocument(id);
    if (selectedWs) api.getDocuments(selectedWs.id).then(r => setDocuments(r.documents));
  };

  const summarise = async (doc: Document) => {
    setSumLoading(s => ({ ...s, [doc.id]: true }));
    try {
      const r = await api.summariseDocument(doc.id) as any;
      setSummaries(s => ({ ...s, [doc.id]: r.summary }));
    } finally { setSumLoading(s => ({ ...s, [doc.id]: false })); }
  };

  const processed = documents.filter(d => d.is_processed).length;
  const totalSize = documents.reduce((a, d) => a + (d.file_size_bytes || 0), 0);

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-white">Documents</h1>
          <p className="text-gray-500 text-sm mt-1">Upload and manage your document library</p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={selectedWs?.id || ""}
            onChange={e => setSelectedWs(workspaces.find(w => w.id === Number(e.target.value)) || null)}
            className="bg-gray-800 border border-gray-700 rounded-xl px-3 py-2.5 text-sm text-gray-200 focus:outline-none focus:border-indigo-500"
          >
            {workspaces.map(w => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
          <Button onClick={() => fileRef.current?.click()} loading={uploading}>
            <Upload className="w-4 h-4" /> Upload
          </Button>
          <input ref={fileRef} type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={upload} />
        </div>
      </div>

      {/* Stats */}
      {documents.length > 0 && (
        <div className="grid grid-cols-3 gap-4 mb-6">
          {[
            { label: "Total Documents", value: documents.length },
            { label: "Processed",       value: `${processed} / ${documents.length}` },
            { label: "Total Size",      value: formatFileSize(totalSize) },
          ].map(({ label, value }) => (
            <div key={label} className="bg-gray-900/60 border border-gray-800 rounded-2xl px-5 py-4">
              <p className="text-xs text-gray-500 font-medium mb-1">{label}</p>
              <p className="text-2xl font-bold text-white">{value}</p>
            </div>
          ))}
        </div>
      )}

      {/* Upload dropzone */}
      <div
        onClick={() => fileRef.current?.click()}
        className="border-2 border-dashed border-gray-700 hover:border-indigo-500/50 rounded-2xl p-10 text-center cursor-pointer transition-colors mb-6 group"
      >
        <div className="w-12 h-12 rounded-xl bg-gray-800 group-hover:bg-indigo-500/10 border border-gray-700 group-hover:border-indigo-500/30 flex items-center justify-center mx-auto mb-3 transition-colors">
          <Upload className="w-5 h-5 text-gray-500 group-hover:text-indigo-400 transition-colors" />
        </div>
        <p className="text-sm font-medium text-gray-400 group-hover:text-gray-300">
          Drop a file here or click to browse
        </p>
        <p className="text-xs text-gray-600 mt-1">PDF, DOCX, TXT — max 50 MB</p>
      </div>

      {/* Document list */}
      {documents.length === 0 ? (
        <div className="text-center py-16">
          <FileText className="w-10 h-10 text-gray-700 mx-auto mb-3" />
          <p className="text-gray-500">No documents yet. Upload one above.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {documents.map(doc => (
            <Card key={doc.id}>
              <CardBody className="py-4">
                <div className="flex items-center gap-4">
                  <div className="text-2xl">{fileIcon(doc.file_type)}</div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="font-semibold text-white text-sm truncate">{doc.filename}</span>
                      {doc.is_processed
                        ? <Badge variant="success"><CheckCircle className="w-3 h-3" /> Ready</Badge>
                        : doc.processing_error
                          ? <Badge variant="danger"><XCircle className="w-3 h-3" /> Failed</Badge>
                          : <Badge variant="warning"><Clock className="w-3 h-3" /> Processing</Badge>}
                    </div>
                    <p className="text-xs text-gray-500">
                      {doc.file_type?.toUpperCase()} · {formatFileSize(doc.file_size_bytes)} · {doc.page_count || "?"} pages · {formatDate(doc.created_at)}
                    </p>
                    {doc.processing_error && (
                      <p className="text-xs text-red-400 mt-1 truncate">{doc.processing_error}</p>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    {doc.is_processed && (
                      <Button
                        size="sm" variant="secondary"
                        loading={sumLoading[doc.id]}
                        onClick={() => summaries[doc.id]
                          ? setSummaries(s => { const n = { ...s }; delete n[doc.id]; return n; })
                          : summarise(doc)
                        }
                      >
                        {summaries[doc.id] ? "Hide" : "📋 Summary"}
                      </Button>
                    )}
                    <Button size="sm" variant="danger" onClick={() => deleteDoc(doc.id)}>
                      <Trash2 className="w-3.5 h-3.5" />
                    </Button>
                  </div>
                </div>
                {summaries[doc.id] && (
                  <div className="mt-4 p-4 bg-indigo-500/8 border border-indigo-500/20 rounded-xl">
                    <p className="text-xs font-semibold text-indigo-400 mb-2">📋 Executive Summary</p>
                    <p className="text-sm text-gray-300 leading-relaxed whitespace-pre-wrap">{summaries[doc.id]}</p>
                  </div>
                )}
              </CardBody>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
