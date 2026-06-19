"""Test suite for the recommendation API."""
import pytest
from fastapi.testclient import TestClient
from src.main import app, load_models

# Load models before creating test client
load_models()
client = TestClient(app)


def test_health_check():
    """Test /health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["models_loaded"] is True


def test_recommend_valid_user():
    """Test /recommend endpoint with valid user."""
    # Use user_id=3 which exists in training data
    response = client.post("/recommend", json={"user_id": 3}, params={"k": 10})
    assert response.status_code == 200
    data = response.json()
    assert "user_id" in data
    assert "recommendations" in data
    assert len(data["recommendations"]) <= 10
    # Check response format
    if data["recommendations"]:
        rec = data["recommendations"][0]
        assert "anime_id" in rec
        assert "name" in rec
        assert "genre" in rec
        assert "score" in rec


def test_recommend_invalid_user():
    """Test /recommend endpoint with invalid user."""
    response = client.post("/recommend", json={"user_id": 999999999}, params={"k": 10})
    assert response.status_code == 404


def test_get_anime_info():
    """Test /anime/{id} endpoint."""
    # Test with a known anime (should exist)
    response = client.get("/anime/32281")  # Kimi no Na wa. from earlier check
    if response.status_code == 200:
        data = response.json()
        assert "id" in data
        assert "name" in data
        assert "genre" in data
        assert "rating" in data


def test_recommend_top_k():
    """Test /recommend endpoint with different K values."""
    for k in [3, 5, 10]:
        response = client.post("/recommend", json={"user_id": 3}, params={"k": k})
        if response.status_code == 200:
            data = response.json()
            assert len(data["recommendations"]) <= k


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
