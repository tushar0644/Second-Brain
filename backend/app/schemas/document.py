import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import DocumentType

MAX_TAGS = 20


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    content: str | None = None
    type: DocumentType = DocumentType.NOTE
    summary: str | None = None
    source_url: str | None = Field(default=None, max_length=2048)
    tags: list[str] = Field(default_factory=list, max_length=MAX_TAGS)


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    content: str | None = None
    type: DocumentType | None = None
    summary: str | None = None
    source_url: str | None = Field(default=None, max_length=2048)
    tags: list[str] | None = Field(default=None, max_length=MAX_TAGS)


class DocumentRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    type: DocumentType
    content: str | None
    source_url: str | None
    file_path: str | None
    summary: str | None
    tags: list[str]
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    items: list[DocumentRead]
    total: int
    page: int
    page_size: int
    pages: int
