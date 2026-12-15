// Shared API types for the DocuMind backend contract.
// The backend is FastAPI-style under /api/* (see apps/api).

export type User = {
  id: string;
  email: string;
  name: string;
};

export type AuthResponse = {
  access_token: string;
  token_type?: string;
  user: User;
};

export type DocumentStatus = "pending" | "processing" | "processed" | "failed";

export type DocumentSummary = {
  id: string;
  filename: string;
  title?: string;
  status: DocumentStatus;
  mime_type?: string;
  size_bytes?: number;
  page_count?: number;
  created_at: string;
  updated_at?: string;
};

export type Entity = {
  type: string;
  text: string;
  value?: string;
  confidence?: number;
};

export type Citation = {
  document_id: string;
  document_name?: string;
  page?: number;
  snippet?: string;
};

export type DocumentDetail = DocumentSummary & {
  error_message?: string;
  extracted_text?: string;
  summary?: string | null;
  entities?: Entity[];
};

export type RecentUpload = DocumentSummary;

export type WorkspaceStats = {
  total_documents: number;
  processed: number;
  processing: number;
  pending: number;
  failed: number;
  storage_bytes: number;
  recent_uploads?: RecentUpload[];
};

export type DocumentList = {
  items: DocumentSummary[];
  total: number;
};

export type AskResponse = {
  answer: string;
  citations?: Citation[];
};

export type SearchMode = "semantic" | "keyword" | "hybrid";

export type SearchHit = {
  document_id: string;
  document_name?: string;
  chunk_id?: string;
  page?: number;
  excerpt: string;
  score: number;
};

export type SearchResponse = {
  mode: SearchMode;
  query: string;
  results: SearchHit[];
};

export type Conversation = {
  id: string;
  title: string;
  document_ids?: string[];
  created_at: string;
  updated_at?: string;
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  created_at?: string;
};

export type CompareChange = {
  type: "added" | "removed" | "modified";
  location?: string;
  page_a?: number;
  page_b?: number;
  old_text?: string;
  new_text?: string;
  detail?: string;
};

export type CompareResponse = {
  summary?: string | null;
  added: CompareChange[];
  removed: CompareChange[];
  modified: CompareChange[];
};

export type ExtractField = {
  name: string;
  value: string | number | boolean | null;
  source: {
    page?: number;
    snippet?: string;
  } | null;
};

export type ExtractResponse = {
  document_id: string;
  fields: ExtractField[];
};

export type ProviderStatus = {
  provider: string;
  configured: boolean;
  model?: string;
};

export type HealthResponse = {
  status: string;
  version?: string;
  database?: string;
  storage?: string;
  providers?: {
    llm?: ProviderStatus;
    embedding?: ProviderStatus;
  };
};

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}
