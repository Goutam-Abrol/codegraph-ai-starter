# CodeGraph AI — Development Runbook

_Last updated: 10 December 2026_

## 1. Project Purpose

CodeGraph AI is an enterprise-oriented AI engineering platform built around a VS Code extension, a local Python backend, and repository intelligence.

The long-term objective is to understand software repositories as structured code knowledge graphs, retrieve relevant code context, analyze dependencies, and assist developers with planning, reviewing, debugging, and eventually performing approved code changes.

The platform is being designed for enterprise engineering environments, with an emphasis on:

- Repository understanding.
- Knowledge graph-based code intelligence.
- Dependency and impact analysis.
- Graph-based retrieval-augmented generation.
- AI-assisted development workflows.
- Human approval and governance.
- Private cloud and on-premises deployment.

The current development milestone is **Phase 1: Repository Intelligence**.

The immediate priority is to make repository indexing, symbol extraction, import resolution, and graph construction reliable before introducing persistent graph storage and AI agents.

---

## 2. Current Implementation Status

### 2.1 Working and implemented

**VS Code extension**

- VS Code extension scaffold.
- CodeGraph AI sidebar and Agent Chat view.
- Extension-to-backend communication.
- Local FastAPI service integration.
- VS Code Extension Development Host.
- TypeScript compilation.
- Linux-native Node.js dependencies.

**Backend**

- FastAPI application.
- `GET /health`.
- `POST /chat` placeholder.
- `POST /workspace/index`.
- `POST /workspace/graph`.

**Repository indexer**

- Python repository scanning.
- Python file discovery.
- Tree-sitter Python parsing.
- Class extraction.
- Function extraction.
- Import extraction.
- Function-call extraction.
- Directory exclusions.
- File-size and repository-size protections.
- Symbol and source-location metadata.

**Import resolver**

- Python AST-based import resolution.
- Normal imports.
- Multiple imports.
- Aliased imports.
- `from` imports.
- Package imports.
- Relative imports.
- Submodule resolution.

**Graph builder**

- In-memory graph construction.
- `File`, `Class`, and `Function` nodes.
- `CONTAINS` relationships.
- `DEFINES` relationships.
- `IMPORTS` relationships.
- `CALLS` relationships.
- Duplicate relationship prevention.
- Same-class `self.method()` resolution.
- Cross-file function-call resolution.
- Direct imported function resolution.
- Imported function alias resolution.
- Module alias resolution.

### 2.2 Latest verified test status

The latest complete backend test run reported:

**22 passed, 1 warning.**

After that complete run, three additional graph-builder tests were added and verified individually.

Latest graph-builder test result:

**10 passed.**

The full backend suite must be rerun to verify the combined updated test count.

The existing warning concerns the Starlette TestClient integration with `httpx`. It has not caused test failures.

### 2.3 Not implemented yet

- `INHERITS` relationships.
- `INSTANTIATES` relationships.
- Complete Python call-resolution semantics.
- Complete ambiguity handling.
- Neo4j persistent graph storage.
- Multi-language parsing.
- Semantic code search.
- Embeddings and vector retrieval.
- Graph RAG.
- LLM provider integration.
- LangGraph agent orchestration.
- Autonomous or human-approved code modification.
- Safe terminal execution.
- Enterprise authentication and authorization.
- Tenant isolation and audit infrastructure.
- GitHub, GitLab, and Gerrit integrations.

---

## 3. Development Environment

### 3.1 Primary environment

- Host OS: Windows 11.
- Development environment: Ubuntu 24.04 LTS under WSL.
- Python: 3.12.3.
- Node.js and npm installed in Ubuntu.
- Python dependency management: `uv`.
- IDE: Visual Studio Code.
- Backend framework: FastAPI.

### 3.2 Project paths

Linux repository root:

```bash
/home/goutamabrol/projects/codegraph-ai-starter
```

Backend:

```bash
/home/goutamabrol/projects/codegraph-ai-starter/backend
```

Extension:

```bash
/home/goutamabrol/projects/codegraph-ai-starter/extension
```

Python virtual environment:

```bash
backend/.venv
```

### 3.3 Important environment rules

- Run Linux project commands from Ubuntu/WSL terminals.
- Use the Linux project copy.
- Do not mix Windows `node_modules` with Linux dependencies.
- Do not mix Windows Python virtual environments with Linux virtual environments.
- Use the VS Code Remote - WSL environment when working with the Linux project.

To list WSL distributions, run the following command from Windows PowerShell:

```powershell
wsl -l -q
```

This Windows command is not available directly inside an Ubuntu shell.

---

## 4. Start the Backend

Open an Ubuntu terminal.

Navigate to the backend:

```bash
cd ~/projects/codegraph-ai-starter/backend
```

Activate the virtual environment:

```bash
source .venv/bin/activate
```

Start the FastAPI service:

```bash
uv run uvicorn codegraph_ai.main:app \
    --reload \
    --host 127.0.0.1 \
    --port 8000 \
    --app-dir src
```

Keep this terminal running.

### Useful URLs

| Resource | URL |
|---|---|
| Health endpoint | http://127.0.0.1:8000/health |
| Swagger documentation | http://127.0.0.1:8000/docs |
| OpenAPI schema | http://127.0.0.1:8000/openapi.json |

The backend must remain bound to `127.0.0.1` during local development.

---

## 5. Start the VS Code Extension

Open a second Ubuntu terminal.

Navigate to the repository:

```bash
cd ~/projects/codegraph-ai-starter
```

Open VS Code:

```bash
code .
```

The repository contains:

```text
.vscode/
├── launch.json
└── tasks.json
```

In VS Code:

1. Open Run and Debug using `Ctrl + Shift + D`.
2. Select `Run CodeGraph AI Extension`.
3. Press `F5`.
4. Wait for the Extension Development Host.
5. Open the CodeGraph AI Agent Chat view.
6. Ensure the backend is running.

The launch configuration runs the extension compilation task before launching the Extension Development Host.

The extension can be moved to the Secondary Side Bar.

---

## 6. Extension Commands

Run commands from the `extension/` directory.

### Install dependencies

For a clean installation using the lockfile:

```bash
npm ci
```

### Compile the extension

```bash
npm run compile
```

Expected generated output:

```text
extension/
└── out/
    ├── extension.js
    └── extension.js.map
```

Use `npm ci` for routine clean installations when `package-lock.json` is available.

---

## 7. Backend Commands

Run commands from the `backend/` directory.

### Activate virtual environment

```bash
source .venv/bin/activate
```

### Synchronize dependencies

```bash
uv sync --all-groups
```

### Run the complete test suite

```bash
uv run pytest -v
```

### Run individual test modules

```bash
uv run pytest tests/test_api.py -v
```

```bash
uv run pytest tests/test_repository_indexer.py -v
```

```bash
uv run pytest tests/test_import_resolver.py -v
```

```bash
uv run pytest tests/test_graph_builder.py -v
```

### Check dependency lock

```bash
uv lock --check
```

### Verify Tree-sitter

```bash
python -c "import tree_sitter, tree_sitter_python; print('Tree-sitter working')"
```

### Optional lint check

If Ruff is configured and installed:

```bash
uv run ruff check .
```

---

## 8. Backend API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Checks backend availability. |
| POST | `/chat` | Placeholder chat response. |
| POST | `/workspace/index` | Indexes Python files in a workspace. |
| POST | `/workspace/graph` | Builds and returns an in-memory code graph. |

### Example workspace request

```json
{
    "workspace_path": "/home/goutamabrol/projects/codegraph-ai-starter"
}
```

### Health check

```bash
curl http://127.0.0.1:8000/health
```

### Index a repository

```bash
curl -X POST http://127.0.0.1:8000/workspace/index \
    -H "Content-Type: application/json" \
    -d '{
        "workspace_path": "/home/goutamabrol/projects/codegraph-ai-starter"
    }'
```

### Build a repository graph

```bash
curl -X POST http://127.0.0.1:8000/workspace/graph \
    -H "Content-Type: application/json" \
    -d '{
        "workspace_path": "/home/goutamabrol/projects/codegraph-ai-starter"
    }' \
    | python -m json.tool
```

Use Swagger UI at `/docs` to inspect the actual request and response schemas.

Only submit workspace paths that the local backend process is authorized to read.

---

## 9. Repository Intelligence Architecture

The current repository intelligence pipeline has three primary stages.

```text
                  VS Code Extension
                         |
                         v
                   FastAPI Backend
                         |
                         v
                  Repository Indexer
                     (Tree-sitter)
                         |
             +-----------+-----------+
             |           |           |
             v           v           v
           Files       Symbols     Imports
                         |
                         v
                  Import Resolver
                       (AST)
                         |
                         v
                  Code Graph Builder
                         |
             +-----------+-----------+
             |           |           |
             v           v           v
           Nodes    Relationships  Metadata
                         |
                         v
                 In-Memory Code Graph
                         |
                         v
                   FastAPI API
                         |
                         v
                   VS Code Extension
```

### 9.1 Repository Indexer

File:

```text
backend/src/codegraph_ai/services/repository_indexer.py
```

Responsibilities:

- Traverse the requested workspace.
- Discover Python source files.
- Parse Python source using Tree-sitter.
- Extract classes and functions.
- Extract imports.
- Extract function calls.
- Track source locations.
- Apply repository and file-size limits.
- Skip excluded directories.
- Avoid following directory symlinks.

Excluded directories include:

```text
.git
.venv
venv
__pycache__
node_modules
.pytest_cache
.mypy_cache
.ruff_cache
dist
build
```

The indexer produces structured data for the graph builder.

### 9.2 Import Resolver

File:

```text
backend/src/codegraph_ai/services/import_resolver.py
```

The resolver uses Python's built-in AST module.

Responsibilities:

- Parse import statements.
- Resolve normal imports.
- Resolve `from` imports.
- Handle aliases.
- Handle multiple imported names.
- Resolve package and submodule imports.
- Resolve relative imports.
- Map import statements to indexed repository files.
- Produce import bindings for graph construction.

The resolver is also used to identify imported functions and module aliases when creating cross-file `CALLS` relationships.

Seven dedicated import resolver tests were passing in the previously verified test suite.

### 9.3 Code Graph Builder

File:

```text
backend/src/codegraph_ai/services/graph_builder.py
```

Responsibilities:

- Create file nodes.
- Create class nodes.
- Create function nodes.
- Connect symbols to files.
- Connect methods to classes.
- Create file import relationships.
- Resolve function calls.
- Resolve same-class method calls.
- Resolve cross-file function calls using import bindings.
- Prevent duplicate nodes and relationships.
- Return graph nodes, relationships, and summary statistics.

The graph is currently constructed in memory. Neo4j persistence is not implemented.

---

## 10. Current Graph Data Model

### 10.1 Node types

| Node | Description |
|---|---|
| `File` | Represents an indexed source file. |
| `Class` | Represents a class definition. |
| `Function` | Represents a function or class method. |

### 10.2 Relationship types

| Relationship | Source | Target | Description |
|---|---|---|---|
| `CONTAINS` | File | Class / Function | A file contains a class or function. |
| `DEFINES` | Class | Function | A class defines a method. |
| `IMPORTS` | File | File | A file imports another indexed file. |
| `CALLS` | Function | Function | A function calls another resolved function. |

### 10.3 Example graph

Consider:

```python
# utils.py

def helper():
    print("Helper function")
```

```python
# main.py

from utils import helper

def main():
    helper()
```

Expected graph relationships:

```text
main.py
  |
  | CONTAINS
  v
main()
  |
  | CALLS
  v
helper()
  ^
  |
  | CONTAINS
  |
utils.py


main.py
  |
  | IMPORTS
  v
utils.py
```

The graph contains separate nodes for the files and functions.

### 10.4 Current call-resolution scenarios

The graph builder has been tested with these patterns.

**Same-file function call**

```python
def helper():
    pass

def main():
    helper()
```

**Same-class method call**

```python
class PaymentService:
    def save(self):
        self.save()
```

**Cross-file direct import**

```python
from utils import helper

def main():
    helper()
```

**Cross-file imported function alias**

```python
from utils import helper as h

def main():
    h()
```

**Cross-file module alias**

```python
import utils as u

def main():
    u.helper()
```

These tested scenarios create `CALLS` relationships when the target is resolved unambiguously.

This is not yet a complete Python call-resolution engine. Dynamic dispatch, all import patterns, inheritance-based dispatch, and complex ambiguous references still require additional work.

---

## 11. Testing and Verification Status

### Latest verified results

| Test module | Latest known status |
|---|---|
| `test_api.py` | Included in previous full-suite run |
| `test_repository_indexer.py` | Included in previous full-suite run |
| `test_import_resolver.py` | 7 tests previously passing |
| `test_graph_builder.py` | 10 tests passing |

### Full backend suite

Previously verified:

```text
22 passed, 1 warning
```

### Latest graph-builder suite

```text
10 passed
```

Three graph-builder tests were added after the previous full-suite run:

1. `test_cross_file_function_call_relationship`
2. `test_cross_file_function_call_with_import_alias`
3. `test_cross_file_function_call_with_module_alias`

Therefore, the expected full-suite count is 25 if the other test modules remain unchanged.

**Important:** The complete suite has not yet been rerun after these additions. Do not report 25 full-suite tests as verified until the command below succeeds.

```bash
uv run pytest -v
```

The existing Starlette deprecation warning concerning `httpx` and `starlette.testclient` is non-blocking, but should be reviewed separately.

---

## 12. Current Limitations

### Repository intelligence

- Python is the currently indexed language.
- The graph is in memory.
- Neo4j persistence is not implemented.
- Inheritance relationships are not implemented.
- Object-instantiation relationships are not implemented.
- Complete Python import semantics are not supported.
- Complex call resolution remains incomplete.
- Ambiguous function resolution requires more testing.
- Graph validation and end-to-end coverage need improvement.

### AI capabilities

- `/chat` is a placeholder.
- No LLM provider is connected.
- No LangGraph orchestration is implemented.
- No semantic search or embeddings are implemented.
- No Graph RAG pipeline is implemented.
- No autonomous code modification is implemented.

### Extension capabilities

- Sidebar chat interface is available.
- Backend communication is implemented.
- Advanced graph visualization remains future work.
- Indexing and graph-inspection UX still need further development.

---

## 13. Near-Term Development Plan

### Next working session: INHERITS relationships

**Objective:** Identify class inheritance and represent class hierarchies in the graph.

Example:

```python
class BaseService:
    def connect(self):
        pass


class PaymentService(BaseService):
    def pay(self):
        pass
```

Expected relationship:

```text
BaseService
     |
     | INHERITS
     v
PaymentService
```

Planned tasks:

1. Inspect the current `repository_indexer.py`.
2. Extract parent class names from Python class definitions.
3. Preserve source file and class metadata.
4. Update the graph builder.
5. Create `INHERITS` relationships.
6. Add same-file inheritance tests.
7. Add multiple inheritance tests.
8. Add cross-file inheritance tests.
9. Run the graph-builder suite.
10. Run the full backend suite.

### Following milestone: INSTANTIATES relationships

Example:

```python
payment = PaymentService()
```

Expected relationship:

```text
Function: main
      |
      | INSTANTIATES
      v
Class: PaymentService
```

Planned tasks:

1. Extract class instantiation expressions.
2. Identify instantiated class names.
3. Resolve class references within a file.
4. Resolve imported classes across files.
5. Support common aliases.
6. Add relationship tests.
7. Validate the graph.

### Additional Phase 1 work

- Improve ambiguous call resolution.
- Add more import edge-case tests.
- Add graph validation.
- Add end-to-end repository tests.
- Improve JSON graph export.
- Add graph visualization in VS Code.
- Improve indexing summaries.
- Update architecture and API documentation.

---

## 14. Long-Term Product Roadmap

### Phase 1 — Repository Intelligence

Build an accurate structural representation of source repositories.

### Phase 2 — Persistent Polyglot Code Graph

Planned:

- Neo4j integration.
- Graph schema and constraints.
- Python, Java, and JavaScript/TypeScript support.
- Language-independent intermediate representation.
- Cross-language dependencies.
- Persistent graph storage.

### Phase 3 — Graph RAG

Planned:

- Code chunking.
- Embedding generation.
- Vector search.
- Graph traversal.
- Hybrid retrieval.
- Context construction.
- Repository question answering.

### Phase 4 — LLM Gateway and Agent Orchestration

Planned:

- LLM provider abstraction.
- Self-hosted and approved external models.
- LangGraph orchestration.
- Repository-aware coding agents.
- Tool integration.
- Agent planning and traceability.

### Phase 5 — Human Approval and Controlled Execution

Planned:

- Code change proposals.
- Diff generation.
- Human approval.
- Sandboxed execution.
- Test execution.
- Validation.
- Audit trails.

### Phase 6 — Enterprise Governance and Deployment

Planned:

- Private cloud deployment.
- On-premises deployment.
- Enterprise authentication.
- Role-based access control.
- Tenant isolation.
- Audit and compliance.
- Policy management.
- Monitoring and observability.

---

## 15. Security Rules

CodeGraph AI is intended for enterprise repositories, which may contain sensitive source code, credentials, and business logic.

Follow these rules:

1. Keep the local backend bound to `127.0.0.1`.
2. Treat repository content and tool outputs as untrusted input.
3. Restrict operations to explicitly selected workspaces.
4. Do not execute arbitrary commands.
5. Do not modify files autonomously.
6. Require explicit human approval before file modifications.
7. Introduce sandboxing before command execution.
8. Add audit logging for future agent operations.
9. Do not expose credentials or secrets in logs.
10. Implement authentication, authorization, tenant isolation, and secure secret management before remote enterprise deployment.

The current milestone remains read-only repository intelligence.

---

## 16. Git Workflow

The Linux repository is initialized on branch:

```text
main
```

Known commits:

```text
bf7069d Initial commit: CodeGraph AI repository intelligence foundation

949c62c Add Linux VS Code configuration and update development runbook
```

Always verify the current repository state before committing.

### Check status

```bash
git status
```

### Review changes

```bash
git diff
```

### Check staged changes

```bash
git diff --cached
```

### Stage changes

```bash
git add .
```

### Commit

```bash
git commit -m "Describe the changes"
```

Review the working tree after every commit:

```bash
git status
```

Do not use destructive Git commands such as `git reset --hard` or force-push unless the consequences are understood and explicitly intended.

---

## 17. Working Agreements

- Work in small, testable steps.
- Make one focused change at a time.
- Inspect existing files before replacing their contents.
- Preserve existing working functionality.
- Add tests for new graph relationships.
- Run the relevant tests after every change.
- Run the complete backend suite before considering a milestone verified.
- Compile the extension after extension changes.
- Review `git diff` before committing.
- Keep the README and runbook synchronized.
- Do not introduce distributed infrastructure prematurely.
- Do not mark a feature complete until it is implemented and tested.

---

## 18. Development Progress Log

### 8 December 2026

- Verified the backend test suite: 19 passed.
- Added and tested the Python import resolver.
- Integrated import resolution with the graph builder.
- Verified Tree-sitter dependencies.
- Verified `uv lock --check`.
- Initialized the Linux Git repository.
- Created the initial commit on `main`.
- Installed Linux-native extension dependencies using `npm ci`.
- Compiled the extension successfully.
- Created Linux VS Code launch and task configurations.
- Launched the Extension Development Host.
- Verified Agent Chat communication with the FastAPI backend.

### 9–10 December 2026

- Improved the Python import resolver.
- Added import binding resolution.
- Updated the graph builder for cross-file function calls.
- Added same-class method-call resolution.
- Verified duplicate relationship prevention.
- Added cross-file direct function-call tests.
- Added imported function alias tests.
- Added module alias tests.
- Verified the graph-builder suite: 10 passed.
- Verified a complete backend suite before the latest three graph-builder tests: 22 passed, 1 warning.

### Next working session

1. Start with `INHERITS` relationships.
2. Inspect the current repository indexer.
3. Extract parent class metadata.
4. Update graph construction.
5. Add inheritance tests.
6. Implement `INSTANTIATES` relationships after inheritance.
7. Run the complete backend suite.
8. Inspect actual graph output.
9. Update the README and this runbook.
10. Commit verified changes.

---

## 19. Current Development Objective

The immediate objective is to complete Phase 1 repository intelligence.

CodeGraph AI should eventually understand:

- What each file contains.
- Which classes inherit from other classes.
- Which functions call other functions.
- Which classes instantiate other classes.
- Which modules depend on one another.
- How dependencies propagate through a repository.
- What could be affected by a proposed code change.

This structural understanding will form the foundation for persistent code knowledge graphs, Graph RAG, and governed enterprise AI engineering workflows.

---

**CodeGraph AI — Building the knowledge graph foundation for enterprise AI engineering.**