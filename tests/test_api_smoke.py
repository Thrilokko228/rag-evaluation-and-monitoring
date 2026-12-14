from fastapi.testclient import TestClient
import api

client = TestClient(api.app)

def test_root_identifies_api():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "RAG Evaluation API"

def test_health_reports_component_state():
    response = client.get("/health")
    assert response.status_code in (200, 503)
    assert "status" in response.json()

def test_chat_requires_question():
    response = client.post("/api/chat", json={"question": ""})
    assert response.status_code == 422
