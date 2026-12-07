# CodeGraph AI — Development Runbook

_Last updated: 8 December 2026_

## 1. Project purpose

CodeGraph AI is an enterprise-oriented AI coding assistant planned as a VS Code extension plus a local backend. The long-term goal is to understand a repository as a code graph, retrieve relevant code context, and help developers plan, review, debug, and eventually perform approved code changes.

The current implementation is an early foundation. It has a VS Code chat view, a FastAPI backend, Python repository indexing with Tree-sitter, and an in-memory graph builder.

## 2. Current implementation status

### Working

- VS Code extension scaffold and sidebar chat UI.
- Extension can communicate with the local FastAPI backend.
- `GET /health` health endpoint.
- `POST /chat` placeholder endpoint.
- `POST /workspace/index` Python repository indexing endpoint.
- `POST /workspace/graph` in-memory graph endpoint.
- Tree-sitter Python parser dependency configured in `pyproject.toml` and `uv.lock`.
- Indexer extracts Python files, class/function definitions, and import statements.
- Graph builder creates `File`, `Class`, and `Function` nodes.
- Graph builder creates `CONTAINS`, `DEFINES`, and resolvable `IMPORTS` relationships.
- Duplicate graph relationships are prevented.
- API tests and graph-builder unit tests.

### Latest verification

- Backend test suite: **8 passed, 0 failed**.
  - 3 API tests.
  - 5 graph-builder tests.
- Tree-sitter import check: passed.
- `uv lock --check`: passed; 33 packages resolved.
- One non-blocking Starlette deprecation warning appears through the FastAPI test-client integration.

### Not implemented yet

- Persistent Neo4j storage.
- Multi-language indexing.
- Robust Python import resolution for all import forms.
- Semantic code search and embeddings.
- RAG pipeline.
- LLM provider integration.
- LangGraph agent workflow.
- Approved file-editing workflow.
- Safe terminal execution.
- GitHub/GitLab/Gerrit integrations.
- Enterprise identity, tenancy, and audit infrastructure.

## 3. Development environment

Primary development environment:

- Windows 11 host with Ubuntu 24.04 under WSL.
- Linux project directory: `~/projects/codegraph-ai-starter`.
- Backend directory: `~/projects/codegraph-ai-starter/backend`.
- Extension directory: `~/projects/codegraph-ai-starter/extension`.
- Python 3.12 virtual environment: `backend/.venv`.
- Node.js and npm installed in Ubuntu.
- `uv` installed in the backend virtual environment.

Use Ubuntu terminals for the Linux project copy. Do not mix Windows `node_modules` or Windows virtual-environment files into the Linux environment.

## 4. Start the backend

```bash
cd ~/projects/codegraph-ai-starter/backend
source .venv/bin/activate
uv run uvicorn codegraph_ai.main:app --reload --host 127.0.0.1 --port 8000 --app-dir src
```

Check:

- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/docs`

The API should remain bound to `127.0.0.1` during local development.

## 5. Start the extension

Use a second Ubuntu terminal:

```bash
cd ~/projects/codegraph-ai-starter/extension
npm install
npm run compile
code ..
```

In VS Code:

1. Open **Run and Debug**.
2. Select **Run CodeGraph AI Extension**.
3. Press `F5`.
4. In the Extension Development Host, open the CodeGraph AI view.
5. Keep the backend terminal running.

If VS Code is already open on the repository, do not open a second workspace unnecessarily.

## 6. Backend commands

Run from `backend/`:

```bash
# Activate environment
source .venv/bin/activate

# Synchronize project and development dependencies
uv sync --all-groups

# Run all tests
uv run pytest -v

# Check lockfile consistency
uv lock --check

# Verify Tree-sitter dependencies
python -c "import tree_sitter, tree_sitter_python; print('Tree-sitter working')"

# Run lint checks (if the configured Ruff version is installed)
uv run ruff check .
```

## 7. API endpoints

| Method | Endpoint | Current behavior |
|---|---|---|
| GET | `/health` | Returns service health. |
| POST | `/chat` | Returns a placeholder reply; not an LLM agent. |
| POST | `/workspace/index` | Indexes Python files in a workspace path. |
| POST | `/workspace/graph` | Builds and returns an in-memory code graph. |

Use Swagger UI at `/docs` to inspect exact request/response schemas. Example workspace path in the current WSL environment:

```json
{
  "workspace_path": "/home/goutamabrol/projects/codegraph-ai-starter"
}
```

Only submit paths that the local backend process is authorized to read.

## 8. Repository intelligence design

### Indexer

File: `backend/src/codegraph_ai/services/repository_indexer.py`

Current behavior:

- Traverses Python files in the requested workspace.
- Skips common generated/vendor directories such as `.git`, `.venv`, `venv`, `__pycache__`, `node_modules`, build and cache directories.
- Applies file-count and size limits.
- Uses Tree-sitter Python to parse source.
- Extracts class and function definitions and import statements.

Known improvement areas:

- Prune excluded directories during traversal rather than only filtering discovered paths.
- Add robust encoding and unreadable-file handling.
- Bound extracted symbol/import counts as well as file and byte counts.
- Handle symlinks and workspace path validation safely.
- Add tests for syntax errors, large files, ignored folders, and malformed source.

### Graph builder

File: `backend/src/codegraph_ai/services/graph_builder.py`

Current node types:

- `File`
- `Class`
- `Function`

Current relationship types:

- `CONTAINS`
- `DEFINES`
- `IMPORTS`

Known improvement areas:

- Improve relative import and alias handling.
- Handle multiple imports and `__init__.py` resolution.
- Add stable node identifiers and richer source metadata.
- Add tests for nested classes/functions and ambiguous module paths.
- Separate graph construction from persistence so a Neo4j adapter can be added cleanly.

## 9. Near-term roadmap

### Milestone 1 — Stabilize repository intelligence

1. Review indexer and graph-builder code.
2. Add tests for ignored directories, syntax errors, size limits, and import edge cases.
3. Improve import resolution.
4. Add stable IDs and source locations to graph nodes.
5. Document endpoint schemas and example responses.

### Milestone 2 — Persist the graph

1. Define a graph schema and uniqueness constraints.
2. Add a Neo4j connection/configuration layer.
3. Implement graph persistence separately from graph construction.
4. Add integration tests using a disposable Neo4j instance.
5. Keep the in-memory builder usable for unit tests.

### Milestone 3 — Code retrieval

1. Add lexical symbol search.
2. Add chunking and metadata strategy.
3. Add embeddings and vector retrieval.
4. Combine graph traversal with text retrieval.
5. Evaluate retrieval quality on real repositories.

### Milestone 4 — AI assistant

1. Add an LLM provider abstraction.
2. Build repository-context prompts.
3. Add a LangGraph workflow only after the retrieval and tool boundaries are stable.
4. Start with read-only explanations, code Q&A, and review.
5. Add human-approved changes later.

## 10. Security rules

- Keep the local backend bound to `127.0.0.1`.
- Treat repository content, comments, README files, and tool output as untrusted input.
- Do not execute commands or modify files autonomously.
- Scope every operation to the explicitly opened workspace.
- Require explicit approval before edits or command execution.
- Add command allowlists, execution timeouts, output limits, and sandboxing before introducing terminal tools.
- Do not log secrets, access tokens, or full sensitive file contents.
- Before remote or multi-user deployment, design authentication, authorization, tenant isolation, audit logs, rate limits, and secure secret storage.

## 11. Working agreements

- Work in small, testable steps.
- Prefer clear modules and typed request/response schemas.
- Do not introduce distributed infrastructure prematurely.
- Keep secrets out of source control.
- Run tests after each backend change.
- Inspect `git diff` before committing.
- Update this runbook when commands, architecture, endpoints, or milestone status changes.
- Never mark a feature complete until it has been implemented and verified.

## 12. Daily progress log

### 8 December 2026

- Confirmed all 8 backend tests pass.
- Confirmed Tree-sitter packages import successfully.
- Confirmed `uv lock --check` succeeds.
- Documentation refresh prepared; copy the updated README and this runbook into the Linux project root.

### Next working session

1. Apply the updated root README and this runbook.
2. Inspect current `main.py`, indexer, and graph builder for documentation accuracy.
3. Add indexer edge-case tests.
4. Improve import resolution with focused tests.
5. Re-run the complete backend test suite.
