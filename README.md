# CodeGraph AI

CodeGraph AI is a VS Code extension backed by a local FastAPI service. Its current foundation includes a sidebar chat interface, a Python repository indexer, an AST-based import resolver, and an in-memory code graph builder.

> **Current status:** Repository intelligence foundation. The `/chat` endpoint is a placeholder, and the graph is currently built in memory. This is not yet an LLM coding agent or a persistent graph database.

## Current capabilities

- VS Code sidebar chat view.
- Extension-to-backend communication with a local FastAPI service.
- Backend health endpoint: `GET /health`.
- Placeholder chat endpoint: `POST /chat`.
- Python source indexing with Tree-sitter.
- Extraction of Python files, imports, classes, and functions.
- Python import resolution using the built-in AST module.
- Support for normal, multiple, aliased, package, relative, and `from` imports.
- In-memory graph construction with `File`, `Class`, and `Function` nodes.
- Graph relationships:
  - `CONTAINS`: file to class/function.
  - `DEFINES`: class to method.
  - `IMPORTS`: file to imported file, where the resolver can identify the target.
- Unit and API tests using pytest.

## Technology

- **Extension:** VS Code Extension API, TypeScript, webview.
- **Backend:** Python, FastAPI, Uvicorn, Pydantic.
- **Parsing:** Tree-sitter and Tree-sitter Python.
- **Import resolution:** Python AST.
- **Testing:** pytest and FastAPI TestClient.
- **Environment:** Ubuntu 24.04 / WSL, Python 3.12+, Node.js, npm, and `uv`.

## Repository layout

```text
codegraph-ai-starter/
├── backend/
│   ├── src/codegraph_ai/
│   │   ├── main.py
│   │   └── services/
│   │       ├── repository_indexer.py
│   │       ├── import_resolver.py
│   │       └── graph_builder.py
│   ├── tests/
│   │   ├── test_api.py
│   │   ├── test_graph_builder.py
│   │   ├── test_repository_indexer.py
│   │   └── test_import_resolver.py
│   ├── pyproject.toml
│   └── uv.lock
├── extension/
│   ├── src/
│   ├── package.json
│   └── ...
└── README.md
```

## Prerequisites

- VS Code
- Node.js and npm
- Python 3.12+
- `uv`

On Ubuntu, install the prerequisites using your preferred package manager or official installation instructions. Run the extension and backend from the Ubuntu/WSL environment when working in the Linux project copy.

## Run the backend

Open an Ubuntu terminal:

```bash
cd ~/projects/codegraph-ai-starter/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install uv
uv sync --all-groups
```

Start the API:

```bash
uv run uvicorn codegraph_ai.main:app --reload --host 127.0.0.1 --port 8000 --app-dir src
```

Useful URLs:

- Health: http://127.0.0.1:8000/health
- Interactive API docs: http://127.0.0.1:8000/docs

Keep the backend running while using the extension.

## Run the VS Code extension

In a second Ubuntu terminal:

```bash
cd ~/projects/codegraph-ai-starter/extension
npm install
npm run compile
code ..
```

In VS Code, open the project and press `F5` to launch an Extension Development Host. Open the CodeGraph AI view from the Activity Bar. The view can be moved to the Secondary Side Bar.

If the project is already open in VS Code, use **Run and Debug → Run CodeGraph AI Extension**.

## Backend API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Confirms that the API is running. |
| `POST` | `/chat` | Placeholder response used to verify extension/backend connectivity. |
| `POST` | `/workspace/index` | Indexes Python files in the supplied workspace path. |
| `POST` | `/workspace/graph` | Builds an in-memory graph from the workspace index. |

Use `/docs` to inspect the request schemas and try the endpoints. For workspace endpoints, provide a workspace path that is accessible to the backend process, for example:

```json
{
  "workspace_path": "/home/goutamabrol/projects/codegraph-ai-starter"
}
```

The indexer currently focuses on Python files. The graph is returned by the API; it is not yet stored in Neo4j or another persistent database.

## Repository graph architecture

The current repository intelligence pipeline has three main stages:

1. **Repository indexing:** Tree-sitter identifies Python files, imports, classes, and functions.
2. **Import resolution:** `ImportResolver` uses Python AST to resolve imports to indexed repository files.
3. **Graph construction:** `CodeGraphBuilder` creates nodes and relationships from the indexed repository data.

The graph currently uses:

- `File` nodes
- `Class` nodes
- `Function` nodes
- `CONTAINS` relationships
- `DEFINES` relationships
- `IMPORTS` relationships

The graph is currently constructed in memory and returned through the backend API.

## Run tests

From `backend/`, with the virtual environment active:

```bash
uv run pytest -v
```

Check the dependency lock:

```bash
uv lock --check
```

Verify Tree-sitter imports:

```bash
python -c "import tree_sitter, tree_sitter_python; print('Tree-sitter working')"
```

### Latest verified test status

**19 tests passed.**

| Test module | Tests |
|---|---:|
| `test_api.py` | 3 |
| `test_graph_builder.py` | 5 |
| `test_repository_indexer.py` | 4 |
| `test_import_resolver.py` | 7 |
| **Total** | **19** |

## Current limitations

- `/chat` is a placeholder; no LLM or agent orchestration is connected.
- Python is the currently indexed language.
- Import resolution supports the tested import patterns but does not yet cover every Python packaging and import edge case.
- The graph is in memory and is not persisted to Neo4j.
- Semantic search, embeddings, RAG, and autonomous code changes are not implemented.
- Do not expose the local API to an untrusted network.

## Safety principles

The initial product milestone is read-only. Keep the backend bound to `127.0.0.1`. Do not add autonomous file edits or shell execution until workspace scoping, explicit user approval, command restrictions, sandboxing, audit logging, and appropriate authentication/authorization are implemented.

## Development workflow

1. Make a focused change.
2. Run the relevant tests.
3. Run the full backend suite: `uv run pytest -v`.
4. Check formatting/linting when configured: `uv run ruff check .`.
5. Review `git diff` before committing.
6. Update this README and `runbook.md` when the architecture, commands, endpoints, or project status changes.

## Next development milestones

1. Improve import-resolution edge-case coverage.
2. Add end-to-end repository graph tests.
3. Integrate Neo4j for persistent graph storage.
4. Implement repository code search.
5. Introduce embeddings and retrieval-augmented generation.
6. Integrate an LLM and agent orchestration.
7. Implement controlled code modifications with human approval.