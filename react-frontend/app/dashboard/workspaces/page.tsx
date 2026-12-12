"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { api, Workspace } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card, CardBody } from "@/components/ui/Card";
import { Plus, FolderOpen, MessageSquare, FileText, Globe, Lock } from "lucide-react";
import { formatDate } from "@/lib/utils";

export default function WorkspacesPage() {
  const router = useRouter();
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [creating, setCreating]     = useState(false);
  const [name, setName]             = useState("");
  const [desc, setDesc]             = useState("");
  const [isPublic, setIsPublic]     = useState(false);
  const [loading, setLoading]       = useState(false);

  useEffect(() => { api.getWorkspaces().then(setWorkspaces); }, []);

  const create = async () => {
    if (!name.trim()) return;
    setLoading(true);
    try {
      await api.createWorkspace(name.trim(), desc.trim(), isPublic);
      const ws = await api.getWorkspaces();
      setWorkspaces(ws);
      setCreating(false); setName(""); setDesc("");
    } finally { setLoading(false); }
  };

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-white">Workspaces</h1>
          <p className="text-gray-500 text-sm mt-1">Organise your documents into collections</p>
        </div>
        <Button onClick={() => setCreating(c => !c)}>
          <Plus className="w-4 h-4" /> New Workspace
        </Button>
      </div>

      {/* Create form */}
      {creating && (
        <Card className="mb-6">
          <CardBody>
            <h3 className="text-base font-semibold text-white mb-4">Create Workspace</h3>
            <div className="grid grid-cols-2 gap-4 mb-4">
              <Input label="Name" placeholder="e.g. Q4 Research Papers" value={name} onChange={e => setName(e.target.value)} />
              <Input label="Description (optional)" placeholder="Purpose of this workspace" value={desc} onChange={e => setDesc(e.target.value)} />
            </div>
            <div className="flex items-center gap-3 mb-5">
              <input type="checkbox" id="public" checked={isPublic} onChange={e => setIsPublic(e.target.checked)}
                     className="w-4 h-4 accent-indigo-500" />
              <label htmlFor="public" className="text-sm text-gray-400">Make workspace public (visible to all users)</label>
            </div>
            <div className="flex gap-3">
              <Button onClick={create} loading={loading}>Create Workspace</Button>
              <Button variant="secondary" onClick={() => setCreating(false)}>Cancel</Button>
            </div>
          </CardBody>
        </Card>
      )}

      {/* Grid */}
      {workspaces.length === 0 ? (
        <div className="text-center py-24">
          <div className="w-16 h-16 rounded-2xl bg-gray-800 border border-gray-700 flex items-center justify-center mx-auto mb-4">
            <FolderOpen className="w-7 h-7 text-gray-600" />
          </div>
          <h3 className="text-gray-400 font-semibold mb-2">No workspaces yet</h3>
          <p className="text-gray-600 text-sm">Create your first workspace to get started</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {workspaces.map(ws => (
            <Card key={ws.id} className="hover:border-indigo-500/30 transition-colors group">
              <CardBody>
                <div className="flex items-start justify-between mb-4">
                  <div className="w-11 h-11 rounded-xl bg-indigo-500/15 border border-indigo-500/20 flex items-center justify-center">
                    <FolderOpen className="w-5 h-5 text-indigo-400" />
                  </div>
                  <span className="flex items-center gap-1 text-xs text-gray-600">
                    {ws.is_public
                      ? <><Globe className="w-3 h-3" /> Public</>
                      : <><Lock className="w-3 h-3" /> Private</>}
                  </span>
                </div>
                <h3 className="font-semibold text-white text-base mb-1 group-hover:text-indigo-300 transition-colors">{ws.name}</h3>
                <p className="text-sm text-gray-500 mb-4 line-clamp-2 min-h-[2.5rem]">
                  {ws.description || "No description"}
                </p>
                <p className="text-xs text-gray-700 mb-4">Created {formatDate(ws.created_at)}</p>
                <div className="flex gap-2">
                  <Button size="sm" className="flex-1" onClick={() => router.push(`/dashboard/documents?ws=${ws.id}`)}>
                    <FileText className="w-3.5 h-3.5" /> Documents
                  </Button>
                  <Button size="sm" variant="secondary" className="flex-1"
                          onClick={() => { localStorage.setItem("ekis_ws", String(ws.id)); router.push("/dashboard/chat"); }}>
                    <MessageSquare className="w-3.5 h-3.5" /> Chat
                  </Button>
                </div>
              </CardBody>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
