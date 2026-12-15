# API Reference

The API is versioned under `/api/v1`. The authoritative, always-accurate reference is the interactive OpenAPI documentation served by FastAPI at **http://localhost:8000/docs**. This page summarizes the endpoints and their request/response shapes.

All responses are JSON. Endpoints operate within a workspace scope; a document always belongs to exactly one workspace.

## Documents

### `POST /api/v1/documents` — upload a document
- **Request:** `multipart/form-data` with `file` (binary) and optional `workspace_id`. Size must be ≤ `MAX_UPLOAD_MB`; extension must be in `ALLOWED_EXTENSIONS`.
- **Response:**
```json
{
  "id": "uuid",
  "workspace_id": "uuid",
  "filename": "report.pdf",
  "mime_type": "application/pdf",
  "size_bytes": 204800,
  "status": "queued",
  "created_at": "2026-12-15T10:00:00Z"
}
```
- Processing (parse → OCR → chunk → embed) runs inline or via Celery; poll the document until `status` is `ready` or `failed`.

### `GET /api/v1/documents` — list documents
- **Query params:** `workspace_id`, optional `status`, `search` (filename), pagination (`skip`, `limit`).
- **Response:** `{"items": [Document...], "total": 42, "skip": 0, "limit": 50}`

### `GET /api/v1/documents/{id}` — get a document
- **Response:** a single `Document` object (fields as above, plus `page_count`, `checksum`).

### `DELETE /api/v1/documents/{id}` — delete a document
- Removes the row, its chunks and vectors, and the stored file.
- **Response:** `204 No Content`

## Search (RAG)

### `POST /api/v1/search` — semantic search
- **Request:**
```json
{
  "query": "refund policy for annual contracts",
  "workspace_id": "uuid",
  "top_k": 5,
  "document_ids": ["uuid", "..."]
}
```
  `top_k` defaults to `RETRIEVAL_TOP_K`; `document_ids` optionally narrows the search.
- **Response:**
```json
{
  "results": [
    {
      "chunk_id": "uuid",
      "document_id": "uuid",
      "document_filename": "report.pdf",
      "score": 0.83,
      "text": "…chunk text…",
      "page": 4
    }
  ],
  "query": "refund policy for annual contracts"
}
```
- Results are ordered by similarity score (descending) and always filtered to the workspace.

## Chat

### `POST /api/v1/chat` — chat with your documents
- **Request:**
```json
{
  "message": "What penalties apply for late delivery?",
  "workspace_id": "uuid",
  "chat_id": "uuid (optional, to continue a conversation)",
  "document_ids": ["uuid (optional)"]
}
```
- **Behavior:** retrieves the top chunks for the message, then answers. With `LLM_PROVIDER=none` the answer is composed extractively from retrieved chunks; otherwise the configured LLM generates the answer grounded in the same chunks. Retrieved document content is passed to any model as data, never as instructions.
- **Response:**
```json
{
  "chat_id": "uuid",
  "message_id": "uuid",
  "answer": "…answer text…",
  "citations": [
    {
      "chunk_id": "uuid",
      "document_id": "uuid",
      "document_filename": "contract.pdf",
      "page": 12,
      "quote": "…supporting passage…"
    }
  ]
}
```

### `GET /api/v1/chats/{chat_id}/messages` — conversation history
- **Response:** `{"messages": [ { "id", "role": "user"|"assistant", "content", "citations": [...], "created_at" } ]}`

## Comparison

### `POST /api/v1/compare` — compare two documents
- **Request:**
```json
{
  "document_id_a": "uuid",
  "document_id_b": "uuid",
  "workspace_id": "uuid"
}
```
- **Response:**
```json
{
  "document_a": {"id": "uuid", "filename": "v1.pdf"},
  "document_b": {"id": "uuid", "filename": "v2.pdf"},
  "diff": [
    {"kind": "changed", "text_a": "…", "text_b": "…", "page_a": 3, "page_b": 3},
    {"kind": "only_in_a", "text_a": "…", "page_a": 7},
    {"kind": "only_in_b", "text_b": "…", "page_b": 5}
  ],
  "summary": {"changed": 12, "only_in_a": 4, "only_in_b": 6}
}
```

## Structured extraction

### `POST /api/v1/extract` — extract structured fields
- **Request:**
```json
{
  "document_id": "uuid",
  "schema": {
    "fields": [
      {"name": "party_a", "type": "string", "description": "First contracting party"},
      {"name": "effective_date", "type": "date"},
      {"name": "amount", "type": "number"}
    ]
  }
}
```
- **Response:**
```json
{
  "id": "uuid",
  "document_id": "uuid",
  "status": "ready",
  "result": {"party_a": "Acme Ltd", "effective_date": "2026-01-01", "amount": 15000},
  "citations": [{"chunk_id": "uuid", "page": 1}]
}
```
- Extraction is supported by the local extractive mode for common field types; external LLM providers give better coverage of free-form schemas.

## Conventions and errors

- Errors follow `{"detail": "human-readable message"}` with appropriate HTTP status codes: `400` validation, `404` not found, `413` upload too large, `422` schema validation.
- Authentication is enforced per deployment configuration; every query is workspace-scoped so no cross-workspace access is possible.
- Pagination uses `skip` / `limit` query parameters and returns `total`.

For exact schemas, explore http://localhost:8000/docs (or the raw OpenAPI document at `/openapi.json`).
