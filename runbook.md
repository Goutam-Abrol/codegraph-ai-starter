# CodeGraph AI — Development Runbook

_Last updated: 8 December 2026_

## 1. Project purpose

CodeGraph AI is an enterprise-oriented AI coding assistant built around a VS Code extension and a local Python backend.

The long-term goal is to understand software repositories as code graphs, retrieve relevant code context, and help developers plan, review, debug, and eventually perform approved code changes.

The current implementation includes:

- VS Code extension with an Agent Chat view.
- FastAPI backend.
- Python repository indexing using Tree-sitter.
- Class, function, and import extraction.
- In-memory code graph construction.
- Python import resolution.
- Automated backend tests.
- Working extension-to-backend communication on Ubuntu under WSL.

## 2. Current implementation status

### Working and verified

- VS Code extension scaffold and Agent Chat sidebar.
- Extension communicates successfully with the local FastAPI backend.
- Linux-native Node.js dependencies installed using `npm ci`.
- TypeScript extension compilation succeeds.
- VS Code Extension Development Host launches using F5.
- `GET /health` health endpoint.
- `POST /chat` placeholder endpoint.
- `POST /workspace/index` repository indexing endpoint.
- `POST /workspace/graph` in-memory graph endpoint.
- Tree-sitter Python parsing.
- Python file, class, function, and import extraction.
- Directory exclusion and file-size protections in the indexer.
- In-memory graph construction.
- `File`, `Class`, and `Function` nodes.
- `CONTAINS`, `DEFINES`, and `IMPORTS` relationships.
- Duplicate relationship prevention.
- Dedicated Python import resolver.
- Seven import resolver tests.
- Git repository initialized on branch `main`.
- Initial commit created.

### Latest verification

Backend test suite: **19 passed, 0 failed**.

| Test module | Tests passed |
|---|---:|
| `test_api.py` | 3 |
| `test_graph_builder.py` | 5 |
| `test_repository_indexer.py` | 4 |
| `test_import_resolver.py` | 7 |
| **Total** | **19** |

Additional checks:

- Tree-sitter import check: passed.
- `uv lock --check`: passed.
- Linux extension dependency installation: passed.
- `npm run compile`: exit code 0.
- `out/extension.js` generated successfully.
- VS Code Extension Development Host: launched successfully.
- Agent Chat successfully received a backend response.
- Git initial commit: `bf7069d`.
- Initial Git working tree: clean.

### Not implemented yet

- Neo4j persistent graph storage.
- Multi-language parsing.
- Complete Python import-resolution semantics.
- Semantic code search and embeddings.
- RAG pipeline.
- LLM provider integration.
- LangGraph agent workflow.
- Repository indexing triggered directly from the extension.
- Graph visualization in the extension.
- Approved file-editing workflow.
- Safe terminal execution.
- GitHub/GitLab/Gerrit integrations.
- Enterprise authentication, tenancy, and audit infrastructure.

## 3. Development environment

Primary environment:

- Windows 11 host.
- Ubuntu 24.04 LTS under WSL.
- Linux project root: `~/projects/codegraph-ai-starter`.
- Backend: `~/projects/codegraph-ai-starter/backend`.
- Extension: `~/projects/codegraph-ai-starter/extension`.
- Python 3.12 virtual environment: `backend/.venv`.
- Node.js and npm installed in Ubuntu.
- `uv` installed in the backend virtual environment.
- VS Code opened from the Ubuntu project directory.

Use Ubuntu terminals for the Linux project.

Do not mix Windows `node_modules` or Windows virtual-environment files into the Linux environment.

## 4. Start the backend

Open an Ubuntu terminal:

```bash
cd ~/projects/codegraph-ai-starter/backend
source .venv/bin/activate

python -m uvicorn codegraph_ai.main:app \
  --reload \
  --host 127.0.0.1 \
  --port 8000 \
  --app-dir src
```

Keep the backend terminal running.

Useful URLs:

- Health: `http://127.0.0.1:8000/health`
- Swagger: `http://127.0.0.1:8000/docs`

The API must remain bound to `127.0.0.1` during local development.

## 5. Start the VS Code extension

Open a second Ubuntu terminal:

```bash
cd ~/projects/codegraph-ai-starter
code .
```

The Linux project contains these VS Code configuration files:

```text
.vscode/
├── launch.json
└── tasks.json
```

In VS Code:

1. Open Run and Debug (`Ctrl + Shift + D`).
2. Select `Run CodeGraph AI Extension`.
3. Press `F5`.
4. Wait for the Extension Development Host to open.
5. Open the CodeGraph AI Agent Chat view.
6. Keep the backend terminal running.

The launch configuration runs the TypeScript compilation task before starting the extension.

## 6. Extension commands

Run from `extension/`:

```bash
# Install exact dependencies from package-lock.json
npm ci

# Compile the extension
npm run compile
```

Expected generated output:

```text
extension/
└── out/
    ├── extension.js
    └── extension.js.map
```

Avoid using `npm install` for routine clean setup when the lockfile is available. Prefer `npm ci`.

## 7. Backend commands

Run from `backend/`:

```bash
# Activate environment
source .venv/bin/activate

# Synchronize dependencies
uv sync --all-groups

# Run all backend tests
python -m pytest -v

# Check lockfile consistency
uv lock --check

# Verify Tree-sitter
python -c "import tree_sitter, tree_sitter_python; print('Tree-sitter working')"
```

Optional lint check, if Ruff is configured and installed:

```bash
uv run ruff check .
```

## 8. API endpoints

| Method | Endpoint | Current behavior |
|---|---|---|
| GET | `/health` | Returns service health. |
| POST | `/chat` | Returns a placeholder response; not an LLM agent. |
| POST | `/workspace/index` | Indexes Python files in a workspace path. |
| POST | `/workspace/graph` | Builds and returns an in-memory code graph. |

Use Swagger UI at `/docs` to inspect the actual request and response schemas.

Example workspace request:

```json
{
  "workspace_path": "/home/goutamabrol/projects/codegraph-ai-starter"
}
```

Only submit paths that the local backend process is authorized to read.

## 9. Repository intelligence architecture

### 9.1 Repository indexer

File:

`backend/src/codegraph_ai/services/repository_indexer.py`

Current behavior:

- Traverses the requested workspace.
- Indexes Python source files.
- Skips generated and vendor directories.
- Uses Tree-sitter Python to parse source code.
- Extracts class and function definitions.
- Extracts Python import statements.
- Applies file-count and file-size limits.
- Avoids following directory symlinks.

Excluded directories include:

- `.git`
- `.venv`
- `venv`
- `__pycache__`
- `node_modules`
- `.pytest_cache`
- `.mypy_cache`
- `.ruff_cache`
- `dist`
- `build`

Tests cover:

- Excluded directories.
- Symbolic-link directories.
- Oversized files.
- Total repository size limits.

Future improvements:

- Improve workspace path validation.
- Add more malformed-source and encoding tests.
- Bound extracted symbol and import counts.
- Improve diagnostics for unreadable files.
- Add support for additional programming languages.

### 9.2 Graph builder

File:

`backend/src/codegraph_ai/services/graph_builder.py`

Current node types:

- `File`
- `Class`
- `Function`

Current relationships:

- `CONTAINS`
- `DEFINES`
- `IMPORTS`

Current behavior:

- Creates file nodes.
- Creates class and function nodes.
- Connects symbols to their containing files.
- Connects methods to their containing classes.
- Creates import relationships using the import resolver.
- Prevents duplicate nodes and relationships.

The graph is currently constructed in memory. Neo4j persistence is not implemented.

### 9.3 Python import resolver

File:

`backend/src/codegraph_ai/services/import_resolver.py`

Current implementation:

- Resolves normal imports.
- Resolves `from` imports.
- Handles aliases.
- Handles multiple imported names.
- Handles package imports.
- Handles relative imports.
- Avoids invalid import relationships.
- Connects imports to indexed repository files.

Seven dedicated tests currently pass.

Future improvements:

- Namespace packages.
- Complex relative imports.
- Ambiguous module paths.
- More comprehensive package and `__init__.py` handling.
- Additional real-world repository tests.

## 10. Near-term roadmap

### Milestone 1 — Complete repository intelligence

1. Review indexer and graph-builder edge cases.
2. Improve Python import-resolution coverage.
3. Add stable graph node identifiers.
4. Add richer source metadata.
5. Document actual API schemas and responses.
6. Add graph integration tests.

### Milestone 2 — Connect repository intelligence to VS Code

1. Add an Index Repository action.
2. Detect the active VS Code workspace.
3. Call `POST /workspace/index`.
4. Display indexing results in Agent Chat.
5. Add a graph inspection action.
6. Call `POST /workspace/graph`.
7. Display graph summaries in the extension.

### Milestone 3 — Neo4j persistence

1. Define graph schema.
2. Define uniqueness constraints.
3. Add Neo4j configuration and connection management.
4. Implement a graph persistence adapter.
5. Preserve the in-memory graph builder.
6. Add Neo4j integration tests.

### Milestone 4 — Code retrieval

1. Implement lexical symbol search.
2. Define code chunking and metadata strategy.
3. Add embeddings.
4. Add vector retrieval.
5. Combine graph traversal with text retrieval.
6. Evaluate retrieval quality against real repositories.

### Milestone 5 — AI assistant

1. Add an LLM provider abstraction.
2. Build repository-context prompts.
3. Implement read-only code Q&A.
4. Add code explanation and review.
5. Introduce LangGraph after retrieval and tool boundaries are stable.
6. Add human-approved code modifications.

## 11. Security rules

- Keep the local backend bound to `127.0.0.1`.
- Treat repository content, comments, README files, and tool outputs as untrusted input.
- Do not execute commands or modify files autonomously.
- Scope every operation to the explicitly opened workspace.
- Require explicit approval before file edits or command execution.
- Add command allowlists, timeouts, output limits, and sandboxing before terminal tools are introduced.
- Do not log secrets, access tokens, or sensitive file contents.
- Before remote or multi-user deployment, implement authentication, authorization, tenant isolation, audit logging, rate limits, and secure secret storage.

## 12. Git workflow

The Linux repository has been initialized on branch `main`.

Initial commit:

```text
bf7069d Initial commit: CodeGraph AI repository intelligence foundation
```

Check changes:

```bash
git status
git diff
git diff --cached --check
```

Stage and commit:

```bash
git add .
git commit -m "Describe your changes"
```

The `.gitignore` excludes virtual environments, generated Python files, Node dependencies, extension build output, environment files, and other generated artifacts.

The `.vscode/` launch and task configurations were created after the initial commit. Their Git commit is still pending verification.

## 13. Working agreements

- Work in small, testable steps.
- Prefer clear modules and typed request/response schemas.
- Do not introduce distributed infrastructure prematurely.
- Keep secrets out of source control.
- Run tests after backend changes.
- Inspect Git diffs before committing.
- Update this runbook when commands, architecture, endpoints, or milestone status change.
- Never mark a feature complete until implemented and verified.

## 14. Daily progress log

### 8 December 2026

- Confirmed all 19 backend tests pass.
- Added and tested the Python import resolver.
- Integrated import resolution with the graph builder.
- Verified Tree-sitter dependencies.
- Verified `uv lock --check`.
- Initialized the Linux Git repository.
- Created the initial commit on `main`.
- Installed Linux-native extension dependencies using `npm ci`.
- Successfully compiled the extension using `npm run compile`.
- Created Linux VS Code launch and task configurations.
- Successfully launched the Extension Development Host.
- Verified that Agent Chat communicates with the FastAPI backend.
- Confirmed the generated Python egg-info directory is ignored by Git.

### Next working session

1. Verify and commit `.vscode/launch.json` and `.vscode/tasks.json`.
2. Add an Index Repository action to the extension.
3. Connect the extension to `POST /workspace/index`.
4. Display indexing results in Agent Chat.
5. Add a graph inspection action using `POST /workspace/graph`.
6. Run the complete backend test suite after any backend modifications.