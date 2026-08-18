import uuid

import pytest


@pytest.mark.asyncio
async def test_create_document_requires_auth(api_client):
    response = await api_client.post("/api/documents", json={"title": "No auth"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_note_success(api_client):
    _, headers = await api_client.register_user()
    response = await api_client.post(
        "/api/documents",
        headers=headers,
        json={
            "title": "My first note",
            "content": "Hello, second brain.",
            "summary": "A short summary",
            "tags": ["Work", "idea", "work"],
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "My first note"
    assert body["type"] == "note"
    assert body["content"] == "Hello, second brain."
    assert body["summary"] == "A short summary"
    assert body["tags"] == ["idea", "work"]  # normalized + deduped
    assert body["created_at"] and body["updated_at"]


@pytest.mark.asyncio
async def test_create_note_rejects_empty_title(api_client):
    _, headers = await api_client.register_user()
    response = await api_client.post("/api/documents", headers=headers, json={"title": ""})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_note_rejects_invalid_type(api_client):
    _, headers = await api_client.register_user()
    response = await api_client.post(
        "/api/documents", headers=headers, json={"title": "x", "type": "not-a-real-type"}
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_document_by_id(api_client):
    _, headers = await api_client.register_user()
    create = await api_client.post("/api/documents", headers=headers, json={"title": "Note A"})
    doc_id = create.json()["id"]

    response = await api_client.get(f"/api/documents/{doc_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == doc_id


@pytest.mark.asyncio
async def test_get_nonexistent_document_returns_404(api_client):
    _, headers = await api_client.register_user()
    response = await api_client.get(f"/api/documents/{uuid.uuid4()}", headers=headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_document(api_client):
    _, headers = await api_client.register_user()
    create = await api_client.post(
        "/api/documents", headers=headers, json={"title": "Before", "tags": ["a"]}
    )
    doc_id = create.json()["id"]

    response = await api_client.put(
        f"/api/documents/{doc_id}",
        headers=headers,
        json={"title": "After", "tags": ["b", "c"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "After"
    assert body["tags"] == ["b", "c"]

    refetched = await api_client.get(f"/api/documents/{doc_id}", headers=headers)
    assert refetched.json()["title"] == "After"


@pytest.mark.asyncio
async def test_delete_document(api_client):
    _, headers = await api_client.register_user()
    create = await api_client.post("/api/documents", headers=headers, json={"title": "Delete me"})
    doc_id = create.json()["id"]

    delete_response = await api_client.delete(f"/api/documents/{doc_id}", headers=headers)
    assert delete_response.status_code == 204

    get_response = await api_client.get(f"/api/documents/{doc_id}", headers=headers)
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_list_documents_pagination(api_client):
    _, headers = await api_client.register_user()
    for i in range(5):
        await api_client.post(
            "/api/documents", headers=headers, json={"title": f"Paginated note {i}"}
        )

    page1 = await api_client.get("/api/documents?page=1&page_size=2", headers=headers)
    assert page1.status_code == 200
    body1 = page1.json()
    assert len(body1["items"]) == 2
    assert body1["total"] == 5
    assert body1["page"] == 1
    assert body1["pages"] == 3

    page2 = await api_client.get("/api/documents?page=2&page_size=2", headers=headers)
    body2 = page2.json()
    assert len(body2["items"]) == 2
    ids_page1 = {d["id"] for d in body1["items"]}
    ids_page2 = {d["id"] for d in body2["items"]}
    assert ids_page1.isdisjoint(ids_page2)


@pytest.mark.asyncio
async def test_search_by_title_and_content(api_client):
    _, headers = await api_client.register_user()
    await api_client.post(
        "/api/documents",
        headers=headers,
        json={"title": "Quarterly planning", "content": "roadmap notes"},
    )
    await api_client.post(
        "/api/documents",
        headers=headers,
        json={"title": "Grocery list", "content": "milk, eggs, quarterly review of pantry"},
    )
    await api_client.post(
        "/api/documents", headers=headers, json={"title": "Unrelated", "content": "nothing here"}
    )

    response = await api_client.get("/api/documents?q=quarterly", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    titles = {d["title"] for d in body["items"]}
    assert titles == {"Quarterly planning", "Grocery list"}


@pytest.mark.asyncio
async def test_unauthorized_user_cannot_access_others_document(api_client):
    _, owner_headers = await api_client.register_user()
    _, other_headers = await api_client.register_user()

    create = await api_client.post(
        "/api/documents", headers=owner_headers, json={"title": "Owner only"}
    )
    doc_id = create.json()["id"]

    get_response = await api_client.get(f"/api/documents/{doc_id}", headers=other_headers)
    assert get_response.status_code == 404

    update_response = await api_client.put(
        f"/api/documents/{doc_id}", headers=other_headers, json={"title": "Hijacked"}
    )
    assert update_response.status_code == 404

    delete_response = await api_client.delete(f"/api/documents/{doc_id}", headers=other_headers)
    assert delete_response.status_code == 404

    # Still intact and unchanged for the real owner.
    owner_view = await api_client.get(f"/api/documents/{doc_id}", headers=owner_headers)
    assert owner_view.status_code == 200
    assert owner_view.json()["title"] == "Owner only"

    # Other user's own list never contains the owner's document.
    other_list = await api_client.get("/api/documents", headers=other_headers)
    other_ids = {d["id"] for d in other_list.json()["items"]}
    assert doc_id not in other_ids


@pytest.mark.asyncio
async def test_documents_require_auth_on_all_verbs(api_client):
    doc_id = uuid.uuid4()
    assert (await api_client.get("/api/documents")).status_code == 401
    assert (await api_client.get(f"/api/documents/{doc_id}")).status_code == 401
    assert (await api_client.put(f"/api/documents/{doc_id}", json={"title": "x"})).status_code == 401
    assert (await api_client.delete(f"/api/documents/{doc_id}")).status_code == 401
