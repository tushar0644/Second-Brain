import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.models import Document, DocumentChunk, DocumentType, Tag, User


def unique_email() -> str:
    return f"test-{uuid.uuid4().hex[:12]}@example.com"


async def make_user(db_session) -> User:
    user = User(email=unique_email(), hashed_password="not-a-real-hash")
    db_session.add(user)
    await db_session.flush()
    return user


async def make_document(db_session, user: User, **overrides) -> Document:
    defaults = dict(
        user_id=user.id,
        title="Test document",
        type=DocumentType.NOTE,
        content="Some content",
    )
    defaults.update(overrides)
    document = Document(**defaults)
    db_session.add(document)
    await db_session.flush()
    return document


@pytest.mark.asyncio
async def test_document_creation(db_session):
    user = await make_user(db_session)
    document = await make_document(
        db_session,
        user,
        title="My first note",
        type=DocumentType.NOTE,
        content="Hello, second brain.",
    )

    assert isinstance(document.id, uuid.UUID)
    assert document.title == "My first note"
    assert document.type == DocumentType.NOTE
    assert document.created_at is not None
    assert document.updated_at is not None


@pytest.mark.asyncio
async def test_document_type_covers_all_required_kinds(db_session):
    user = await make_user(db_session)
    for doc_type in DocumentType:
        document = await make_document(db_session, user, type=doc_type)
        assert document.type == doc_type


@pytest.mark.asyncio
async def test_document_ownership(db_session):
    owner = await make_user(db_session)
    other = await make_user(db_session)
    document = await make_document(db_session, owner, title="Owned by owner")

    result = await db_session.execute(select(Document).where(Document.user_id == owner.id))
    owner_docs = result.scalars().all()
    assert [d.id for d in owner_docs] == [document.id]

    result = await db_session.execute(select(Document).where(Document.user_id == other.id))
    assert result.scalars().all() == []


@pytest.mark.asyncio
async def test_deleting_user_cascades_to_documents(db_session):
    user = await make_user(db_session)
    document = await make_document(db_session, user)
    document_id = document.id

    await db_session.delete(user)
    await db_session.flush()

    result = await db_session.execute(select(Document).where(Document.id == document_id))
    assert result.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_tags_attach_to_document(db_session):
    user = await make_user(db_session)
    document = await make_document(db_session, user)
    tag = Tag(name=f"tag-{uuid.uuid4().hex[:8]}")
    db_session.add(tag)
    await db_session.refresh(document, attribute_names=["tags"])
    document.tags.append(tag)
    await db_session.flush()

    result = await db_session.execute(
        select(Document)
        .options(selectinload(Document.tags))
        .where(Document.id == document.id)
    )
    loaded_document = result.scalar_one()
    assert [t.name for t in loaded_document.tags] == [tag.name]

    result = await db_session.execute(
        select(Tag).options(selectinload(Tag.documents)).where(Tag.id == tag.id)
    )
    loaded_tag = result.scalar_one()
    assert [d.id for d in loaded_tag.documents] == [document.id]


@pytest.mark.asyncio
async def test_tag_name_is_unique(db_session):
    name = f"unique-tag-{uuid.uuid4().hex[:8]}"
    db_session.add(Tag(name=name))
    await db_session.flush()

    db_session.add(Tag(name=name))
    with pytest.raises(IntegrityError):
        await db_session.flush()


@pytest.mark.asyncio
async def test_document_chunks_creation_and_embedding(db_session):
    user = await make_user(db_session)
    document = await make_document(db_session, user)

    embedding = [0.1] * 768
    chunk = DocumentChunk(
        document_id=document.id,
        content="First chunk of the document",
        chunk_index=0,
        embedding=embedding,
        chunk_metadata={"page": 1},
    )
    db_session.add(chunk)
    await db_session.flush()

    result = await db_session.execute(
        select(DocumentChunk).where(DocumentChunk.document_id == document.id)
    )
    loaded_chunk = result.scalar_one()
    assert loaded_chunk.chunk_index == 0
    assert loaded_chunk.content == "First chunk of the document"
    assert loaded_chunk.chunk_metadata == {"page": 1}
    assert len(loaded_chunk.embedding) == 768


@pytest.mark.asyncio
async def test_document_chunk_index_must_be_unique_per_document(db_session):
    user = await make_user(db_session)
    document = await make_document(db_session, user)

    db_session.add(DocumentChunk(document_id=document.id, content="chunk a", chunk_index=0))
    await db_session.flush()

    db_session.add(DocumentChunk(document_id=document.id, content="chunk b", chunk_index=0))
    with pytest.raises(IntegrityError):
        await db_session.flush()


@pytest.mark.asyncio
async def test_deleting_document_cascades_to_chunks(db_session):
    user = await make_user(db_session)
    document = await make_document(db_session, user)
    db_session.add(DocumentChunk(document_id=document.id, content="chunk a", chunk_index=0))
    await db_session.flush()

    await db_session.delete(document)
    await db_session.flush()

    result = await db_session.execute(
        select(DocumentChunk).where(DocumentChunk.document_id == document.id)
    )
    assert result.scalars().all() == []


@pytest.mark.asyncio
async def test_full_relationship_graph(db_session):
    user = await make_user(db_session)
    document = await make_document(db_session, user, type=DocumentType.MEETING)
    tag = Tag(name=f"graph-{uuid.uuid4().hex[:8]}")
    db_session.add(tag)
    await db_session.refresh(document, attribute_names=["tags"])
    document.tags.append(tag)
    db_session.add(DocumentChunk(document_id=document.id, content="note", chunk_index=0))
    await db_session.flush()

    result = await db_session.execute(
        select(User)
        .options(
            selectinload(User.documents).selectinload(Document.chunks),
            selectinload(User.documents).selectinload(Document.tags),
        )
        .where(User.id == user.id)
    )
    loaded_user = result.scalar_one()

    assert len(loaded_user.documents) == 1
    loaded_document = loaded_user.documents[0]
    assert loaded_document.user_id == user.id
    assert len(loaded_document.chunks) == 1
    assert loaded_document.chunks[0].chunk_index == 0
    assert [t.name for t in loaded_document.tags] == [tag.name]
