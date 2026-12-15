"""Pydantic v2 request/response schemas."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class RegisterRequest(BaseModel):
    email: EmailStr
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=6, max_length=200)


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    username: str

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Workspaces ---
class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class WorkspaceOut(BaseModel):
    id: int
    name: str
    owner_id: int

    model_config = {"from_attributes": True}


# --- Documents ---
class DocumentOut(BaseModel):
    id: int
    workspace_id: int
    original_filename: str
    mime: str
    size: int
    sha256: str
    status: str
    error: str | None = None
    page_count: int | None = None
    sheet_count: int | None = None

    model_config = {"from_attributes": True}


class UploadResponse(BaseModel):
    document: DocumentOut
    job_id: int


class LocationOut(BaseModel):
    page_number: int | None = None
    sheet_name: str | None = None
    row: int | None = None
    section: str | None = None


class BlockOut(BaseModel):
    kind: str
    text: str
    location: LocationOut


class DocumentDetail(BaseModel):
    id: int
    workspace_id: int
    original_filename: str
    mime: str
    size: int
    sha256: str
    status: str
    error: str | None = None
    metadata: dict
    pages: list[dict]
    sections: list[dict]
    tables: list[dict]
    sheets: list[dict]
    ai_summary: str | None = None
    entities: dict | None = None


# --- Search ---
class SearchRequest(BaseModel):
    query: str
    mode: str = "semantic"  # semantic | keyword | hybrid
    top_k: int = 5


class SearchHit(BaseModel):
    chunk_id: int
    document_id: int
    filename: str
    page_number: int | None = None
    sheet_name: str | None = None
    section: str | None = None
    text: str
    score: float


class SearchResponse(BaseModel):
    results: list[SearchHit]


# --- Conversations ---
class ConversationCreate(BaseModel):
    title: str = "New conversation"
    document_ids: list[int] = []


class ConversationOut(BaseModel):
    id: int
    workspace_id: int
    title: str

    model_config = {"from_attributes": True}


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1)


class SourceOut(BaseModel):
    document_id: int
    filename: str
    page_number: int | None = None
    sheet_name: str | None = None
    section: str | None = None
    excerpt: str


class AnswerResponse(BaseModel):
    answer: str
    sources: list[SourceOut]


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    sources: dict | None = None

    model_config = {"from_attributes": True}


class ConversationDetail(BaseModel):
    id: int
    workspace_id: int
    title: str
    document_ids: list[int]
    messages: list[MessageOut]


# --- Compare ---
class CompareRequest(BaseModel):
    document_id_a: int
    document_id_b: int


# --- Extract ---
class SchemaField(BaseModel):
    name: str
    type: str = "string"
    description: str = ""


class ExtractRequest(BaseModel):
    schema: list[SchemaField]


# --- Stats ---
class RecentItem(BaseModel):
    document_id: int
    filename: str
    status: str
    created_at: str


class StatsOut(BaseModel):
    total: int
    processed: int
    processing: int
    failed: int
    storage_bytes: int
    recent: list[RecentItem]
