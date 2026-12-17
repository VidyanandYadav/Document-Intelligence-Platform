"use client";
import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { api, Workspace, Document } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Upload, Trash2, FileText, CheckCircle, XCircle, Clock, FolderOpen, AlertCircle, Loader2 } from "lucide-react";
import { formatFileSize, formatDate, fileIcon } from "@/lib/utils";

export default function DocumentsPage() {
  const router = useRouter();
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedWs, setSelectedWs] = useState<Workspace | null>(null);
  const [documents, setDocuments]   = useState<Document[]>([]);
  const [uploading, setUploading]   = useState(false);
  const [uploadStatus, setUploadStatus] = useState<{ type: "success" | "error"; message: string } | null>(null);
  const [summaries, setSummaries]   = useState<Record<number, string>>({});
  const [sumLoading, setSumLoading] = useState<Record<number, boolean>>({});
  const [dragOver, setDragOver]     = useState(false);
  const [loading, setLoading]       = useState(true);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setLoading(true);
    api.getWorkspaces()
      .then(ws => {
        setWorkspaces(ws);
        if (ws.length) setSelectedWs(ws[0]);
      })
      .catch(err => console.error("Failed to load workspaces:", err))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedWs) { setDocuments([]); return; }
    api.getDocuments(selectedWs.id)
      .then(r => setDocuments(r.documents))
      .catch(err => console.error("Failed to load documents:", err));
  }, [selectedWs]);

  const handleFile = async (file: File) => {
    if (!selectedWs) {
      setUploadStatus({ type: "error", message: "Please select a workspace first." });
      return;
    }

    // Validate file type
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (!["pdf", "docx", "txt"].includes(ext || "")) {
      setUploadStatus({ type: "error", message: `File type ".${ext}" is not supported. Use PDF, DOCX, or TXT.` });
      return;
    }

    // Validate file size (50 MB)
    if (file.size > 50 * 1024 * 1024) {
      setUploadStatus({ type: "error", message: `File is too large (${formatFileSize(file.size)}). Max allowed: 50 MB.` });
      return;
    }

    setUploading(true);
    setUploadStatus(null);

    try {
      const doc = await api.uploadDocument(selectedWs.id, file) as any;
      const r = await api.getDocuments(selectedWs.id);
      setDocuments(r.documents);

      if (doc.is_processed) {
        setUploadStatus({ type: "success", message: `✅ "${file.name}" uploaded and processed successfully!` });
      } else {
        setUploadStatus({ type: "error", message: `⚠️ "${file.name}" uploaded but processing failed: ${doc.processing_error || "Unknown error"}` });
      }
    } catch (err: any) {
      setUploadStatus({ type: "error", message: `Upload failed: ${err.message}` });
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const onFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleFile(file);
  };

  const deleteDoc = async (id: number, name: string) => {
    if (!confirm(`Delete "${name}" and all its processed data?`)) return;
    try {
      await api.deleteDocument(id);
      setDocuments(d => d.filter(x => x.id !== id));
    } catch (err: any) {
      setUploadStatus({ type: "error", message: `Delete failed: ${err.message}` });
    }
  };

  const summarise = async (doc: Document) => {
    setSumLoading(s => ({ ...s, [doc.id]: true }));
    try {
      const r = await api.summariseDocument(doc.id) as any;
      setSummaries(s => ({ ...s, [doc.id]: r.summary }));
    } catch (err: any) {
      setUploadStatus({ type: "error", message: `Summary failed: ${err.message}` });
    } finally {
      setSumLoading(s => ({ ...s, [doc.id]: false })); }
  };

  const processed = documents.filter(d => d.is_processed).length;
  const totalSize = documents.reduce((a, d) => a + (d.file_size_bytes || 0), 0);

  // ── Loading state ──────────────────────────────────────────────
  if (loading) {
    return (
      <div className="flex items-center justify-center py-32">
        <Loader2 className="w-8 h-8 text-indigo-400 animate-spin" />
      </div>
    );
  }

  // ── No workspaces ─────────────────────────────────────────────
  if (workspaces.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-32 text-center">
        <div className="w-20 h-20 rounded-3xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center mb-6">
          <FolderOpen className="w-9 h-9 text-indigo-400" />
        </div>
        <h2 className="text-xl font-bold text-white mb-2">No Workspaces Found</h2>
        <p className="text-gray-500 text-sm mb-6 max-w-sm">
          You need to create a workspace before uploading documents. Workspaces keep your documents organised.
        </p>
        <Button onClick={() => router.push("/dashboard/workspaces")}>
          <FolderOpen className="w-4 h-4" /> Create a Workspace First
        </Button>
      </div>
    );
  }

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Documents</h1>
          <p className="text-gray-500 text-sm mt-1">Upload and manage your document library</p>
        </div>
        <div className="flex items-center gap-3">
          {/* Workspace selector */}
          <div className="flex flex-col">
            <label className="text-xs text-gray-600 mb-1 ml-1">Workspace</label>
            <select
              value={selectedWs?.id || ""}
              onChange={e => {
                const ws = workspaces.find(w => w.id === Number(e.target.value));
                setSelectedWs(ws || null);
                setUploadStatus(null);
              }}
              className="bg-gray-800 border border-gray-700 rounded-xl px-3 py-2.5 text-sm text-gray-200 focus:outline-none focus:border-indigo-500 min-w-[180px]"
            >
              {workspaces.map(w => (
                <option key={w.id} value={w.id}>{w.name}</option>
              ))}
            </select>
          </div>
          <div className="mt-5">
            <Button onClick={() => fileRef.current?.click()} loading={uploading} disabled={!selectedWs}>
              <Upload className="w-4 h-4" />
              {uploading ? "Uploading..." : "Upload"}
            </Button>
          </div>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.docx,.txt"
            className="hidden"
            onChange={onFileChange}
          />
        </div>
      </div>

      {/* Upload status banner */}
      {uploadStatus && (
        <div className={`flex items-start gap-3 px-4 py-3 rounded-xl mb-5 border text-sm ${
          uploadStatus.type === "success"
            ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
            : "bg-red-500/10 border-red-500/30 text-red-300"
        }`}>
          {uploadStatus.type === "success"
            ? <CheckCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
            : <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />}
          <span>{uploadStatus.message}</span>
          <button
            onClick={() => setUploadStatus(null)}
            className="ml-auto text-gray-500 hover:text-gray-300"
          >✕</button>
        </div>
      )}

      {/* Stats row */}
      {documents.length > 0 && (
        <div className="grid grid-cols-3 gap-4 mb-6">
          {[
            { label: "Total Documents", value: String(documents.length) },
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

      {/* Drop zone */}
      <div
        onClick={() => !uploading && fileRef.current?.click()}
        onDrop={onDrop}
        onDragOver={e => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        className={`border-2 border-dashed rounded-2xl p-10 text-center transition-all mb-6 ${
          uploading
            ? "border-indigo-500/50 bg-indigo-500/5 cursor-wait"
            : dragOver
              ? "border-indigo-400 bg-indigo-500/10 cursor-copy scale-[1.01]"
              : selectedWs
                ? "border-gray-700 hover:border-indigo-500/50 hover:bg-indigo-500/5 cursor-pointer"
                : "border-gray-800 opacity-50 cursor-not-allowed"
        }`}
      >
        {uploading ? (
          <div className="flex flex-col items-center gap-3">
            <Loader2 className="w-10 h-10 text-indigo-400 animate-spin" />
            <p className="text-indigo-300 font-semibold">Processing document...</p>
            <p className="text-gray-500 text-sm">Extracting text, generating embeddings. This may take 10–30 seconds.</p>
          </div>
        ) : (
          <>
            <div className={`w-12 h-12 rounded-xl flex items-center justify-center mx-auto mb-3 transition-colors ${
              dragOver ? "bg-indigo-500/20 border border-indigo-500/40" : "bg-gray-800 border border-gray-700"
            }`}>
              <Upload className={`w-5 h-5 transition-colors ${dragOver ? "text-indigo-400" : "text-gray-500"}`} />
            </div>
            <p className="text-sm font-semibold text-gray-300 mb-1">
              {dragOver ? "Release to upload" : "Drop a file here or click to browse"}
            </p>
            <p className="text-xs text-gray-600">PDF, DOCX, TXT — max 50 MB</p>
            {!selectedWs && (
              <p className="text-xs text-amber-400 mt-2">⚠️ Select a workspace above first</p>
            )}
          </>
        )}
      </div>

      {/* Document list */}
      {documents.length === 0 ? (
        <div className="text-center py-16">
          <FileText className="w-10 h-10 text-gray-700 mx-auto mb-3" />
          <p className="text-gray-500 font-medium">No documents in <span className="text-indigo-400">{selectedWs?.name}</span> yet.</p>
          <p className="text-gray-600 text-sm mt-1">Upload a PDF, DOCX, or TXT file above.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {documents.map(doc => (
            <Card key={doc.id}>
              <CardBody className="py-4">
                <div className="flex items-center gap-4">
                  <div className="text-3xl flex-shrink-0">{fileIcon(doc.file_type)}</div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap mb-1">
                      <span className="font-semibold text-white text-sm">{doc.filename}</span>
                      {doc.is_processed ? (
                        <Badge variant="success"><CheckCircle className="w-3 h-3" /> Ready</Badge>
                      ) : doc.processing_error ? (
                        <Badge variant="danger"><XCircle className="w-3 h-3" /> Failed</Badge>
                      ) : (
                        <Badge variant="warning"><Clock className="w-3 h-3" /> Processing</Badge>
                      )}
                    </div>
                    <p className="text-xs text-gray-500">
                      {doc.file_type?.toUpperCase()} · {formatFileSize(doc.file_size_bytes)} · {doc.page_count || "?"} pages · {formatDate(doc.created_at)}
                    </p>
                    {doc.processing_error && (
                      <p className="text-xs text-red-400 mt-1">{doc.processing_error.slice(0, 100)}</p>
                    )}
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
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
                    <Button size="sm" variant="danger" onClick={() => deleteDoc(doc.id, doc.filename)}>
                      <Trash2 className="w-3.5 h-3.5" />
                    </Button>
                  </div>
                </div>

                {/* Summary panel */}
                {summaries[doc.id] && (
                  <div className="mt-4 p-4 bg-indigo-500/8 border border-indigo-500/20 rounded-xl">
                    <p className="text-xs font-semibold text-indigo-400 mb-2 uppercase tracking-wider">📋 Executive Summary</p>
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
