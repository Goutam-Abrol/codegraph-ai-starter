from fastapi.testclient import TestClient

from codegraph_ai.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "codegraph-ai",
    }


def test_chat():
    response = client.post(
        "/chat",
        json={"message": "Hello"},
    )

    assert response.status_code == 200
    assert "agent backend is connected" in response.json()["reply"]


def test_workspace_graph(tmp_path):
    from pathlib import Path

    workspace = Path(tmp_path)
    (workspace / "sample.py").write_text(
        "def hello():\n    return 'Hello'\n",
        encoding="utf-8",
    )

    response = client.post(
        "/workspace/graph",
        json={"workspace_path": str(workspace)},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["summary"]["files"] == 1
    assert data["summary"]["functions"] == 1
    assert data["summary"]["nodes"] == 2
    assert data["summary"]["relationships"] == 1