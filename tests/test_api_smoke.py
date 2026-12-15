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


def test_delete_document_endpoint_removes_index_and_metadata(monkeypatch):
    rows = [{"filename": "notes.pdf", "status": "indexed", "sha256": "abc"}]
    class FakeStore:
        def delete_document(self, filename):
            assert filename == "notes.pdf"
            return 7
    class FakeMonitor:
        def record(self, **kwargs):
            assert kwargs["operation"] == "delete_pdf"
    monkeypatch.setattr(api, "_load_documents", lambda: list(rows))
    monkeypatch.setattr(api, "_save_documents", lambda new_rows: rows.__setitem__(slice(None), new_rows))
    monkeypatch.setattr(api, "_components", lambda: (None, FakeStore(), None, FakeMonitor(), None))
    response = client.delete("/api/documents/notes.pdf")
    assert response.status_code == 200
    assert response.json() == {"status": "deleted", "filename": "notes.pdf", "deleted_chunks": 7}
    assert rows == []


def test_delete_document_endpoint_rejects_path_traversal():
    response = client.delete("/api/documents/%2E%2E%2Fsecret.pdf")
    assert response.status_code == 400


def test_delete_document_endpoint_returns_404_for_unknown_file(monkeypatch):
    monkeypatch.setattr(api, "_load_documents", lambda: [])
    response = client.delete("/api/documents/missing.pdf")
    assert response.status_code == 404
