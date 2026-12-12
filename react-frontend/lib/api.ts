/**
 * EKIS API client — all backend calls go through here.
 */

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getToken(): string {
  if (typeof window === "undefined") return "";
  return localStorage.getItem("ekis_token") || "";
}

function authHeaders(): HeadersInit {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(options.headers || {}),
    },
  });

  if (res.status === 401) {
    localStorage.removeItem("ekis_token");
    window.location.href = "/login";
    throw new Error("Unauthorized");
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }

  if (res.status === 204) return {} as T;
  return res.json();
}

// ── Auth ──────────────────────────────────────────────────────────
export const api = {
  login: (email: string, password: string) => {
    const form = new URLSearchParams();
    form.append("username", email);
    form.append("password", password);
    return request<{ access_token: string }>("/api/v1/auth/login", {
      method: "POST",
      body: form.toString(),
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
  },

  register: (email: string, full_name: string, password: string) =>
    request("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, full_name, password }),
    }),

  me: () => request<User>("/api/v1/auth/me"),

  // ── Workspaces ────────────────────────────────────────────────
  getWorkspaces: () => request<Workspace[]>("/api/v1/workspaces"),

  createWorkspace: (name: string, description: string, is_public: boolean) =>
    request<Workspace>("/api/v1/workspaces", {
      method: "POST",
      body: JSON.stringify({ name, description, is_public }),
    }),

  deleteWorkspace: (id: number) =>
    request(`/api/v1/workspaces/${id}`, { method: "DELETE" }),

  // ── Documents ─────────────────────────────────────────────────
  getDocuments: (workspace_id: number) =>
    request<{ total: number; documents: Document[] }>(
      `/api/v1/documents?workspace_id=${workspace_id}`
    ),

  uploadDocument: async (workspace_id: number, file: File) => {
    const form = new FormData();
    form.append("workspace_id", String(workspace_id));
    form.append("file", file);
    const res = await fetch(`${BASE}/api/v1/documents/upload`, {
      method: "POST",
      headers: authHeaders(),
      body: form,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "Upload failed");
    }
    return res.json();
  },

  deleteDocument: (id: number) =>
    request(`/api/v1/documents/${id}`, { method: "DELETE" }),

  summariseDocument: (id: number, summary_type = "executive") =>
    request(`/api/v1/documents/${id}/summary`, {
      method: "POST",
      body: JSON.stringify({ summary_type }),
    }),

  // ── Conversations ─────────────────────────────────────────────
  getConversations: (workspace_id: number) =>
    request<Conversation[]>(`/api/v1/conversations?workspace_id=${workspace_id}`),

  getConversation: (id: number) =>
    request<ConversationDetail>(`/api/v1/conversations/${id}`),

  deleteConversation: (id: number) =>
    request(`/api/v1/conversations/${id}`, { method: "DELETE" }),

  // ── Query ─────────────────────────────────────────────────────
  query: (payload: QueryPayload) =>
    request<QueryResponse>("/api/v1/query", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // ── Compare ───────────────────────────────────────────────────
  compare: (workspace_id: number, document_ids: number[], question: string) =>
    request(`/api/v1/workspaces/${workspace_id}/compare`, {
      method: "POST",
      body: JSON.stringify({ document_ids, question }),
    }),

  health: () => request<{ status: string; version: string }>("/health"),
};

// ── Types ─────────────────────────────────────────────────────────
export interface User {
  id: number; email: string; full_name: string;
  role: string; is_active: boolean; created_at: string;
}
export interface Workspace {
  id: number; name: string; description?: string;
  is_public: boolean; owner_id: number; created_at: string;
}
export interface Document {
  id: number; filename: string; file_type: string;
  file_size_bytes?: number; page_count?: number;
  is_processed: boolean; processing_error?: string;
  workspace_id: number; created_at: string;
}
export interface Conversation {
  id: number; title?: string; workspace_id: number;
  user_id: number; created_at: string; updated_at: string;
}
export interface Message {
  id: number; role: "user" | "assistant";
  content: string; sources?: Source[]; created_at: string;
}
export interface ConversationDetail extends Conversation {
  messages: Message[];
}
export interface Source {
  document_id: number; filename: string;
  page_number?: number; chunk_index: number;
  relevance_score: number; excerpt?: string;
}
export interface QueryPayload {
  question: string; workspace_id: number;
  conversation_id?: number; top_k?: number;
}
export interface QueryResponse {
  answer: string; conversation_id: number;
  message_id: number; sources: Source[];
  total_chunks_searched: number;
}
