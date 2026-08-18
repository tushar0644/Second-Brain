import math
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Document, DocumentType, Tag, User
from app.schemas.document import (
    DocumentCreate,
    DocumentListResponse,
    DocumentRead,
    DocumentUpdate,
)

router = APIRouter(prefix="/documents", tags=["documents"])


def _to_read(document: Document) -> DocumentRead:
    return DocumentRead(
        id=document.id,
        user_id=document.user_id,
        title=document.title,
        type=document.type,
        content=document.content,
        source_url=document.source_url,
        file_path=document.file_path,
        summary=document.summary,
        tags=sorted(tag.name for tag in document.tags),
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


async def _get_owned_document(document_id: uuid.UUID, user: User, db: AsyncSession) -> Document:
    """Fetches a document only if it belongs to `user`.

    Returns 404 (not 403) for another user's document, so existence of
    another user's data is never revealed to a non-owner.
    """
    result = await db.execute(
        select(Document)
        .options(selectinload(Document.tags))
        .where(Document.id == document_id, Document.user_id == user.id)
    )
    document = result.scalar_one_or_none()
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document


async def _resolve_tags(names: list[str], db: AsyncSession) -> list[Tag]:
    """Finds-or-creates Tag rows for the given names. Names are normalized
    (trimmed, lowercased) so "Work" and "work" reuse the same tag."""
    cleaned = sorted({name.strip().lower() for name in names if name.strip()})
    if not cleaned:
        return []

    result = await db.execute(select(Tag).where(Tag.name.in_(cleaned)))
    existing = {tag.name: tag for tag in result.scalars().all()}

    tags = []
    for name in cleaned:
        tag = existing.get(name)
        if tag is None:
            tag = Tag(name=name)
            db.add(tag)
            await db.flush()
        tags.append(tag)
    return tags


@router.post("", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def create_document(
    payload: DocumentCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentRead:
    tags = await _resolve_tags(payload.tags, db)
    document = Document(
        user_id=user.id,
        title=payload.title,
        type=payload.type,
        content=payload.content,
        source_url=payload.source_url,
        summary=payload.summary,
        tags=tags,
    )
    db.add(document)
    await db.commit()
    document = await _get_owned_document(document.id, user, db)
    return _to_read(document)


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    q: str | None = Query(default=None, max_length=200, description="Search title/content"),
    type: DocumentType | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentListResponse:
    filters = [Document.user_id == user.id]
    if type is not None:
        filters.append(Document.type == type)
    if q:
        like = f"%{q}%"
        filters.append(or_(Document.title.ilike(like), Document.content.ilike(like)))

    total = (
        await db.execute(select(func.count()).select_from(Document).where(*filters))
    ).scalar_one()

    result = await db.execute(
        select(Document)
        .options(selectinload(Document.tags))
        .where(*filters)
        .order_by(Document.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    documents = result.scalars().all()

    return DocumentListResponse(
        items=[_to_read(d) for d in documents],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/{document_id}", response_model=DocumentRead)
async def get_document(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentRead:
    document = await _get_owned_document(document_id, user, db)
    return _to_read(document)


@router.put("/{document_id}", response_model=DocumentRead)
async def update_document(
    document_id: uuid.UUID,
    payload: DocumentUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentRead:
    document = await _get_owned_document(document_id, user, db)

    if payload.title is not None:
        document.title = payload.title
    if payload.content is not None:
        document.content = payload.content
    if payload.type is not None:
        document.type = payload.type
    if payload.summary is not None:
        document.summary = payload.summary
    if payload.source_url is not None:
        document.source_url = payload.source_url
    if payload.tags is not None:
        document.tags = await _resolve_tags(payload.tags, db)

    await db.commit()
    document = await _get_owned_document(document_id, user, db)
    return _to_read(document)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    document = await _get_owned_document(document_id, user, db)
    await db.delete(document)
    await db.commit()
