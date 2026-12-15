"use client";

import { ApiError } from "./types";
import { getToken, getWorkspaceId } from "./auth";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class UnauthorizedError extends Error {}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && options.body) {
    if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(0, "Backend unreachable");
  }

  if (res.status === 401) throw new UnauthorizedError(res.statusText);

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      message = data?.detail || data?.message || message;
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, message);
  }

  if (res.status === 204) return undefined as T;
  const text = await res.text();
  if (!text) return undefined as T;
  try {
    return JSON.parse(text) as T;
  } catch {
    return text as unknown as T;
  }
}

function qs(params: Record<string, string | number | undefined>): string {
  const usp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== "") usp.set(k, String(v));
  }
  const s = usp.toString();
  return s ? `?${s}` : "";
}

// ---------- auth ----------

export const api = {
  register: (body: { email: string; password: string; name?: string }) =>
    request<{ access_token: string; user: import("./types").User }>(
      "/api/auth/register",
      { method: "POST", body: JSON.stringify(body) }
    ),

  login: (body: { email: string; password: string }) =>
    request<{ access_token: string; user: import("./types").User }>(
      "/api/auth/login",
      { method: "POST", body: JSON.stringify(body) }
    ),

  me: () => request<import("./types").User>("/api/auth/me"),

  health: () => request<import("./types").HealthResponse>("/api/health"),

  // ---------- workspace ----------

  stats: (workspaceId?: string) =>
    request<import("./types").WorkspaceStats>(
      `/api/workspaces/${workspaceId ?? getWorkspaceId()}/stats`
    ),

  // ---------- documents ----------

  listDocuments: (params: {
    status?: string;
    q?: string;
    page?: number;
    page_size?: number;
  }) =>
    request<import("./types").DocumentList>(
      `/api/documents${qs(params)}`
    ),

  getDocument: (id: string) =>
    request<import("./types").DocumentDetail>(`/api/documents/${id}`),

  uploadDocuments: (files: File[]) => {
    const fd = new FormData();
    for (const f of files) fd.append("files", f);
    return request<import("./types").DocumentSummary[]>("/api/documents/upload", {
      method: "POST",
      body: fd,
    });
  },

  deleteDocument: (id: string) =>
    request<void>(`/api/documents/${id}`, { method: "DELETE" }),

  askDocument: (id: string, question: string) =>
    request<import("./types").AskResponse>(`/api/documents/${id}/ask`, {
      method: "POST",
      body: JSON.stringify({ question }),
    }),

  // ---------- chat ----------

  listConversations: () =>
    request<import("./types").Conversation[]>(`/api/conversations`),

  createConversation: (body: { title: string; document_ids?: string[] }) =>
    request<import("./types").Conversation>(`/api/conversations`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  deleteConversation: (id: string) =>
    request<void>(`/api/conversations/${id}`, { method: "DELETE" }),

  listMessages: (conversationId: string) =>
    request<import("./types").ChatMessage[]>(
      `/api/conversations/${conversationId}/messages`
    ),

  sendMessage: (
    conversationId: string,
    content: string,
    documentIds?: string[]
  ) =>
    request<import("./types").ChatMessage>(
      `/api/conversations/${conversationId}/messages`,
      {
        method: "POST",
        body: JSON.stringify({ content, document_ids: documentIds }),
      }
    ),

  // ---------- search ----------

  search: (query: string, mode: import("./types").SearchMode) =>
    request<import("./types").SearchResponse>(
      `/api/search${qs({ q: query, mode })}`
    ),

  // ---------- compare ----------

  compare: (documentIdA: string, documentIdB: string) =>
    request<import("./types").CompareResponse>(`/api/compare`, {
      method: "POST",
      body: JSON.stringify({
        document_id_a: documentIdA,
        document_id_b: documentIdB,
      }),
    }),

  // ---------- extract ----------

  extract: (documentId: string, schema: unknown) =>
    request<import("./types").ExtractResponse>(`/api/extract`, {
      method: "POST",
      body: JSON.stringify({ document_id: documentId, schema }),
    }),
};
