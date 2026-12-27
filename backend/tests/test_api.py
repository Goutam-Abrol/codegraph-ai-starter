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


def test_workspace_index_response_shape_is_stable(tmp_path):
    (tmp_path / "sample.py").write_text(
        "def hello():\n"
        "    return 'Hello'\n",
        encoding="utf-8",
    )

    response = client.post(
        "/workspace/index",
        json={"workspace_path": str(tmp_path)},
    )

    assert response.status_code == 200
    assert set(response.json()) == {
        "workspace",
        "summary",
        "files",
        "symbols",
        "imports",
        "calls",
        "inheritance",
        "instantiations",
        "assignments",
    }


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


def test_workspace_graph_serializes_aggregated_call_locations(tmp_path):
    from pathlib import Path

    workspace = Path(tmp_path)
    (workspace / "sample.py").write_text(
        "def helper():\n    pass\n\ndef main():\n    helper()\n    helper()\n",
        encoding="utf-8",
    )

    response = client.post(
        "/workspace/graph",
        json={"workspace_path": str(workspace)},
    )

    assert response.status_code == 200
    data = response.json()
    calls = [
        relationship
        for relationship in data["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert calls == [{
        "source": "symbol:sample.py:main",
        "target": "symbol:sample.py:helper",
        "type": "CALLS",
        "file": "sample.py",
        "line": 5,
        "span": {
            "start_byte": 40,
            "end_byte": 48,
            "start_line": 5,
            "start_column": 5,
            "end_line": 5,
            "end_column": 13,
        },
        "locations": [
            {
                "file": "sample.py",
                "line": 5,
                "span": {
                    "start_byte": 40,
                    "end_byte": 48,
                    "start_line": 5,
                    "start_column": 5,
                    "end_line": 5,
                    "end_column": 13,
                },
            },
            {
                "file": "sample.py",
                "line": 6,
                "span": {
                    "start_byte": 53,
                    "end_byte": 61,
                    "start_line": 6,
                    "start_column": 5,
                    "end_line": 6,
                    "end_column": 13,
                },
            },
        ],
    }]
    assert data["summary"]["relationships"] == 3


def test_workspace_graph_serializes_aggregated_call_spans(tmp_path):
    from pathlib import Path

    workspace = Path(tmp_path)
    (workspace / "sample.py").write_text(
        "def helper():\n    pass\n\ndef main():\n    helper(); helper()\n",
        encoding="utf-8",
    )

    response = client.post(
        "/workspace/graph",
        json={"workspace_path": str(workspace)},
    )

    assert response.status_code == 200
    data = response.json()
    calls = [
        relationship
        for relationship in data["relationships"]
        if relationship["type"] == "CALLS"
    ]

    assert data["schema_version"] == 1
    assert set(data) == {
        "schema_version", "summary", "nodes", "relationships"
    }
    assert calls == [{
        "source": "symbol:sample.py:main",
        "target": "symbol:sample.py:helper",
        "type": "CALLS",
        "file": "sample.py",
        "line": 5,
        "span": {
            "start_byte": 40,
            "end_byte": 48,
            "start_line": 5,
            "start_column": 5,
            "end_line": 5,
            "end_column": 13,
        },
        "locations": [
            {
                "file": "sample.py",
                "line": 5,
                "span": {
                    "start_byte": 40,
                    "end_byte": 48,
                    "start_line": 5,
                    "start_column": 5,
                    "end_line": 5,
                    "end_column": 13,
                },
            },
            {
                "file": "sample.py",
                "line": 5,
                "span": {
                    "start_byte": 50,
                    "end_byte": 58,
                    "start_line": 5,
                    "start_column": 15,
                    "end_line": 5,
                    "end_column": 23,
                },
            },
        ],
    }]
    assert data["summary"]["relationships"] == 3
