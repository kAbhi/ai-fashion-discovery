"""Tests for the intent extraction API endpoints."""

from fastapi.testclient import TestClient


def test_extract_intent_endpoint(client: TestClient, clean_db) -> None:
    """POST /api/v1/intent/extract returns structured intent."""
    response = client.post(
        "/api/v1/intent/extract",
        json={"prompt": "I need something elegant for my friend's wedding under ₹5,000"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "session_id" in body
    assert "intent" in body
    assert body["intent"]["original_prompt"] == (
        "I need something elegant for my friend's wedding under ₹5,000"
    )
    assert body["intent"]["occasion"] == "wedding"
    assert "elegant" in body["intent"]["preferred_styles"]
    assert body["intent"]["budget"]["max_inr"] == 5000


def test_extract_intent_empty_prompt(client: TestClient) -> None:
    """Empty prompt returns 422 validation error."""
    response = client.post(
        "/api/v1/intent/extract",
        json={"prompt": ""},
    )
    assert response.status_code == 422


def test_extract_intent_missing_prompt(client: TestClient) -> None:
    """Missing prompt field returns 422 validation error."""
    response = client.post(
        "/api/v1/intent/extract",
        json={},
    )
    assert response.status_code == 422


def test_get_session_intent_not_found(client: TestClient) -> None:
    """GET /api/v1/intent/sessions/{id} returns 404 for non-existent session."""
    import uuid

    response = client.get(f"/api/v1/intent/sessions/{uuid.uuid4()}")
    assert response.status_code == 404


def test_intent_flow_create_then_retrieve(client: TestClient, clean_db) -> None:
    """Extract intent then retrieve it by session ID."""
    # Extract intent
    extract_response = client.post(
        "/api/v1/intent/extract",
        json={"prompt": "Show me casual sneakers under ₹3,000"},
    )
    assert extract_response.status_code == 200
    session_id = extract_response.json()["session_id"]

    # Retrieve intent
    get_response = client.get(f"/api/v1/intent/sessions/{session_id}")
    assert get_response.status_code == 200
    body = get_response.json()
    assert body["session_id"] == session_id
    assert body["intent"]["product_categories"] == ["sneakers"]
    assert body["intent"]["budget"]["max_inr"] == 3000
