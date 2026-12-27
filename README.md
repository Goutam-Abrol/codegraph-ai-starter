# CodeGraph AI

**An enterprise-oriented AI engineering platform built around code intelligence, knowledge graphs, and AI-assisted software development.**

CodeGraph AI is a VS Code extension backed by a local FastAPI service. Its current foundation provides repository indexing, Python code analysis, import resolution, and in-memory code graph construction.

The long-term vision is to build an enterprise-aware coding agent that understands large software repositories, analyzes dependencies, identifies change impact, and assists engineering teams through governed AI workflows.

> **Current status:** Phase 1, Repository Intelligence, is in progress. The VS Code extension communicates with a local FastAPI backend. Python indexing extracts source spans, imports, calls, inheritance, and potential instantiations; the graph builder returns an in-memory graph with a versioned response envelope. Import and call resolution are partial, with bounded binding-flow support and documented unsupported cases. The latest recorded full backend suite reports **92 passed**. `/chat` remains a placeholder; graph persistence, LLM integration, RAG, and autonomous code modifications are not implemented.

---

## Table of Contents

1. [Project Vision](#project-vision)
2. [Current Capabilities](#current-capabilities)
3. [Technology Stack](#technology-stack)
4. [Repository Structure](#repository-structure)
5. [Prerequisites](#prerequisites)
6. [Installation and Setup](#installation-and-setup)
7. [Running the Backend](#running-the-backend)
8. [Running the VS Code Extension](#running-the-vs-code-extension)
9. [Backend API](#backend-api)
10. [Repository Intelligence Architecture](#repository-intelligence-architecture)
11. [Code Graph Data Model](#code-graph-data-model)
12. [Testing](#testing)
13. [Current Limitations](#current-limitations)
14. [Security and Development Principles](#security-and-development-principles)
15. [Development Workflow](#development-workflow)
16. [Roadmap](#roadmap)

---

## Project Vision

Modern enterprise software systems contain complex dependencies across files, modules, classes, functions, and services.

Traditional code search can identify matching text, but understanding how software components depend on each other requires deeper structural analysis.

CodeGraph AI aims to address this challenge by building a structured representation of software repositories using knowledge graph technology.

The platform is intended to help developers and engineering teams:

- Understand large and complex codebases.
- Explore relationships between files, classes, and functions.
- Analyze dependencies and function-call chains.
- Identify the impact of proposed code changes.
- Navigate unfamiliar repositories.
- Retrieve relevant code context for AI-assisted development.
- Generate traceable recommendations using repository knowledge.
- Support governed code modifications with human approval.

### Long-term product direction

CodeGraph AI is being designed as an enterprise AI engineering platform with:

- VS Code integration.
- Polyglot repository intelligence.
- Knowledge graph-based code representation.
- Graph-based retrieval-augmented generation.
- LLM-powered coding agents.
- Human approval workflows.
- Controlled code execution and modification.
- Enterprise governance and auditability.
- Private cloud and on-premises deployment options.

---

## Current Capabilities

### VS Code Extension

- VS Code sidebar interface.
- Chat interface through a webview.
- Communication with the local FastAPI backend.
- Workspace selection and repository indexing.
- Backend health and indexing integration.

### Python Repository Indexing

- Recursive Python file discovery.
- Repository file indexing.
- File-size and repository-size limits.
- Excluded directory handling.
- Symbol extraction using Tree-sitter.
- Python class and function extraction.
- Function-call extraction.
- Import statement extraction.
- Source spans for extracted symbols and relationships.
- Class inheritance and potential instantiation extraction.

### Import Resolution

The import resolver uses Python's built-in AST module to resolve imports against files indexed in the repository.

Implemented and tested import patterns include:

- Normal imports.
- Multiple imports.
- Aliased imports.
- Package imports.
- Relative imports.
- `from` imports.
- Submodule resolution.

### In-Memory Code Graph

The graph builder constructs an in-memory graph containing:

**Node types:**
- `File`
- `Class`
- `Function`

**Relationship types:**
- `CONTAINS`
- `DEFINES`
- `IMPORTS`
- `CALLS`
- `INHERITS`
- `INSTANTIATES`

`/workspace/graph` returns `schema_version: 1`, a summary, nodes, and relationships. Relationship locations may include source spans. This is a versioned API response, not yet a complete standalone export contract.

### Function Call Resolution

The current implementation supports:

- Same-file function calls.
- Class method calls using `self.method()`.
- Scope-aware resolution for same-class methods.
- Cross-file function calls.
- Direct imported function calls.
- Imported function aliases.
- Module aliases.
- Source-ordered module-level rebinding and bounded function-local binding-flow cases.

Examples:

```python
from utils import helper

def main():
    helper()
```

```python
from utils import helper as h

def main():
    h()
```

```python
import utils as u

def main():
    u.helper()
```

These patterns can produce cross-file `CALLS` relationships when the resolver identifies an unambiguous target.

Class inheritance and potential class instantiation relationships are also constructed for supported, resolved cases. These features do not imply full Python MRO, constructor, or dynamic-dispatch analysis.

---

## Technology Stack

| Component | Technology |
|---|---|
| IDE integration | VS Code Extension API |
| Extension language | TypeScript |
| Extension interface | VS Code Webview |
| Backend | Python |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| Data validation | Pydantic |
| Source parsing | Tree-sitter |
| Python grammar | Tree-sitter Python |
| Import resolution | Python AST |
| Graph representation | Python in-memory data structures |
| Testing | pytest |
| API testing | FastAPI TestClient |
| Python environment | uv |
| Development environment | Ubuntu 24.04 / WSL |
| JavaScript runtime | Node.js and npm |

---

## Repository Structure

```text
codegraph-ai-starter/
│
├── backend/
│   │
│   ├── src/
│   │   └── codegraph_ai/
│   │       │
│   │       ├── main.py
│   │       │
│   │       └── services/
│   │           ├── repository_indexer.py
│   │           ├── import_resolver.py
│   │           └── graph_builder.py
│   │
│   ├── tests/
│   │   ├── test_api.py
│   │   ├── test_graph_builder.py
│   │   ├── test_repository_indexer.py
│   │   └── test_import_resolver.py
│   │
│   ├── pyproject.toml
│   └── uv.lock
│
├── extension/
│   │
│   ├── src/
│   ├── out/
│   ├── package.json
│   ├── package-lock.json
│   └── tsconfig.json
│
├── .vscode/
│   ├── launch.json
│   └── tasks.json
│
├── README.md
└── runbook.md
```

---

## Prerequisites

Install the following tools:

- Visual Studio Code.
- Ubuntu 24.04 through WSL.
- Python 3.12 or later.
- Node.js and npm.
- uv package manager.
- Git.

The project is currently developed using Ubuntu inside WSL.

Use the Linux project directory when running backend and extension commands.

Example:

```bash
~/projects/codegraph-ai-starter
```

---

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Goutam-Abrol/codegraph-ai-starter.git

cd codegraph-ai-starter
```

### 2. Set up the backend

```bash
cd backend
```

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Install uv if it is not already installed:

```bash
python -m pip install uv
```

Install project dependencies:

```bash
uv sync --all-groups
```

### 3. Set up the VS Code extension

Open another Ubuntu terminal:

```bash
cd ~/projects/codegraph-ai-starter/extension
```

Install dependencies:

```bash
npm install
```

Compile the extension:

```bash
npm run compile
```

---

## Running the Backend

Navigate to the backend directory:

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

The backend will be available at:

| Resource | URL |
|---|---|
| Health endpoint | http://127.0.0.1:8000/health |
| API documentation | http://127.0.0.1:8000/docs |
| OpenAPI schema | http://127.0.0.1:8000/openapi.json |

Keep the backend terminal running while using the extension.

---

## Running the VS Code Extension

Open a second Ubuntu terminal:

```bash
cd ~/projects/codegraph-ai-starter/extension
```

Compile the extension:

```bash
npm run compile
```

Open the repository in VS Code:

```bash
code ..
```

Inside VS Code:

1. Open the CodeGraph AI project.
2. Navigate to **Run and Debug**.
3. Select **Run CodeGraph AI Extension**.
4. Press `F5`.
5. A new Extension Development Host window will open.
6. Open the CodeGraph AI view from the Activity Bar.
7. Use the indexing functionality to index the repository.

The extension can also be moved to the Secondary Side Bar.

---

## Backend API

The current backend exposes the following endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Checks backend availability. |
| `POST` | `/chat` | Placeholder chat endpoint. |
| `POST` | `/workspace/index` | Indexes a Python repository. |
| `POST` | `/workspace/graph` | Builds an in-memory repository graph. |

### Health check

```bash
curl http://127.0.0.1:8000/health
```

### Repository indexing

Example request:

```bash
curl -X POST http://127.0.0.1:8000/workspace/index \
    -H "Content-Type: application/json" \
    -d '{
        "workspace_path": "/home/goutamabrol/projects/codegraph-ai-starter"
    }'
```

### Build repository graph

```bash
curl -X POST http://127.0.0.1:8000/workspace/graph \
    -H "Content-Type: application/json" \
    -d '{
        "workspace_path": "/home/goutamabrol/projects/codegraph-ai-starter"
    }' \
    | python -m json.tool
```

The graph endpoint returns graph nodes, relationships, and summary information.

Use the interactive API documentation at:

http://127.0.0.1:8000/docs

to inspect request and response schemas.

---

## Repository Intelligence Architecture

The current repository intelligence pipeline consists of three main stages.

```text
             VS Code Extension
                    |
                    |
                    v
             FastAPI Backend
                    |
                    |
                    v
          Repository Indexer
             (Tree-sitter)
                    |
          +---------+---------+
          |         |         |
          v         v         v
        Files    Symbols   Imports
                   |
                   v
             Import Resolver
                (AST)
                   |
                   v
            Code Graph Builder
                   |
          +--------+--------+
          |        |        |
          v        v        v
        Nodes  Relationships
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

### Stage 1: Repository Indexing

The `RepositoryIndexer` scans the supplied workspace and identifies Python source files.

Tree-sitter is used to extract:

- Files.
- Classes.
- Functions.
- Imports.
- Function calls.
- Source locations and other indexing metadata.

The indexer produces structured repository data for the next stages.

### Stage 2: Import Resolution

The `ImportResolver` uses Python AST to interpret import statements.

It attempts to identify the actual indexed repository file associated with each import.

This enables the graph builder to create relationships between files rather than simply storing import statements as text.

### Stage 3: Graph Construction

The `CodeGraphBuilder` consumes the indexed data and creates:

- File nodes.
- Class nodes.
- Function nodes.
- File-to-symbol relationships.
- Class-to-method relationships.
- File import relationships.
- Function-call relationships.

The graph is currently constructed in memory and returned through the FastAPI service.

---

## Code Graph Data Model

### Node types

| Node | Description |
|---|---|
| `File` | Represents an indexed source file. |
| `Class` | Represents a class defined in a source file. |
| `Function` | Represents a function or class method. |

### Relationship types

| Relationship | Source | Target | Description |
|---|---|---|---|
| `CONTAINS` | File | Class / Function | A file contains a class or function. |
| `DEFINES` | Class | Function | A class defines a method. |
| `IMPORTS` | File | File | A file imports another indexed file. |
| `CALLS` | Function | Function | A function calls another resolved function. |

### Example graph

Consider the following source files:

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

The graph can represent the following relationships:

```text
File: main.py
    |
    | CONTAINS
    v
Function: main
    |
    | CALLS
    v
Function: helper
    ^
    |
    | CONTAINS
    |
File: utils.py


File: main.py
    |
    | IMPORTS
    v
File: utils.py
```

The actual graph also contains the corresponding file and function nodes.

---

## Testing

The backend uses pytest for unit and API testing.

Run the complete test suite from the backend directory:

```bash
uv run pytest -v
```

Run individual test modules:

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

### Additional checks

Check dependency lock consistency:

```bash
uv lock --check
```

Verify Tree-sitter imports:

```bash
python -c "import tree_sitter, tree_sitter_python; print('Tree-sitter working')"
```

Compile the VS Code extension:

```bash
cd ../extension
npm run compile
```

### Latest verified test status

The latest recorded complete backend command was `.venv/bin/python -m pytest -q --tb=short` from `backend/`; it passed with **92 passed**. The run includes the same-statement duplicate-alias regression. See [WORK_LOG.md](./WORK_LOG.md) for the focused test-first evidence and earlier suite results. Unit/API tests are not a labeled accuracy benchmark.

---

## Current Limitations

The current implementation is an early repository intelligence foundation.

### Backend and graph

- Python is the currently supported indexing language.
- The graph is constructed in memory.
- Graph persistence is not implemented.
- Neo4j integration is not implemented.
- Import and function-call resolution do not cover every possible Python edge case. Multi-hop re-exports, wildcard imports, cycle handling, closures, dynamic bindings, and general control-flow semantics remain unsupported or incomplete.
- Ambiguous function-name resolution needs additional coverage.
- The graph integrity validator and complete typed API/export contract are not implemented.
- Advanced dependency and change-impact analysis is not implemented.

### AI capabilities

- The `/chat` endpoint is currently a placeholder.
- No LLM provider is connected.
- No LangGraph agent orchestration is implemented.
- Embeddings and semantic search are not implemented.
- Graph RAG is not implemented.
- Autonomous code modification is not implemented.

### Extension

- The sidebar chat interface is available.
- Backend communication is implemented.
- Advanced code navigation and graph visualization remain future development work.

---

## Security and Development Principles

CodeGraph AI is intended for enterprise environments where source code and engineering information can be highly sensitive.

The initial milestone is read-only repository intelligence.

Current development principles:

1. Keep the backend bound to `127.0.0.1` during local development.
2. Do not expose the development API to untrusted networks.
3. Restrict repository operations to explicitly selected workspaces.
4. Avoid executing arbitrary commands from the extension or backend.
5. Do not introduce autonomous file modifications without explicit approval.
6. Preserve auditability for future AI-assisted operations.

Before introducing code execution or modifications, implement appropriate:

- Workspace isolation.
- Authentication and authorization.
- Explicit human approval.
- Command restrictions.
- Sandboxed execution.
- Audit logging.
- Permission boundaries.
- Secure handling of source code and credentials.

---

## Development Workflow

Follow a focused development cycle:

1. Identify one feature or improvement.
2. Make a small, isolated code change.
3. Add or update unit tests.
4. Run the relevant test module.
5. Run the complete backend test suite.
6. Compile the VS Code extension if extension code changes.
7. Review the changes using `git diff`.
8. Update the README and runbook when architecture or commands change.
9. Commit verified changes.

Useful Git commands:

```bash
git status
```

```bash
git diff
```

```bash
git add .
```

```bash
git commit -m "Describe the change"
```

---

## Roadmap

The long-term development roadmap is divided into six phases.

### Phase 1: Repository Intelligence

**Objective:** Build a reliable structural representation of software repositories.

Completed:

- Repository scanning.
- Python file discovery.
- Class and function extraction.
- Import extraction.
- Import resolution.
- In-memory graph construction.
- `CONTAINS` relationships.
- `DEFINES` relationships.
- `IMPORTS` relationships.
- `INHERITS` relationships.
- `INSTANTIATES` relationships for resolved potential class constructions.
- Function-call extraction.
- Basic `CALLS` relationships.
- Same-class method-call resolution.
- Cross-file function-call resolution.
- Imported function alias resolution.
- Module alias resolution.
- Backend API integration.
- Automated tests.

Remaining:

- More advanced cross-file call resolution and import semantics.
- Ambiguous function-name handling.
- Graph validation and edge-case coverage.
- Improved graph export.
- Graph visualization in VS Code.
- Improved indexing summaries and user experience.
- End-to-end repository graph testing.
- Complete typed API/export contract and acceptance coverage.

### Phase 2: Persistent Polyglot Code Graph

**Objective:** Move from an in-memory Python-only graph to a persistent, multi-language code knowledge graph.

Planned capabilities:

- Neo4j integration.
- Persistent graph storage.
- Graph schema and constraints.
- Python, Java, and JavaScript/TypeScript support.
- Language-independent intermediate representation.
- Cross-language dependency relationships.
- Advanced graph traversal.
- Repository-level dependency analysis.

### Phase 3: Graph RAG

**Objective:** Enable contextual code retrieval using graph relationships and semantic search.

Planned capabilities:

- Code chunking.
- Embedding generation.
- Vector search.
- Graph-based retrieval.
- Hybrid semantic and structural retrieval.
- Context construction.
- Dependency-aware code retrieval.
- Repository question answering.

### Phase 4: LLM Gateway and Agent Orchestration

**Objective:** Introduce AI reasoning and agent workflows.

Planned capabilities:

- LLM gateway.
- Support for self-hosted and approved external models.
- LangGraph orchestration.
- Repository-aware coding agents.
- Tool integration.
- Context management.
- Agent planning and task execution.
- Traceable responses.

### Phase 5: Human Approval and Controlled Execution

**Objective:** Introduce governed AI-assisted engineering workflows.

Planned capabilities:

- Code change proposals.
- Diff generation.
- Human approval workflows.
- Sandboxed code execution.
- Test execution.
- Validation and feedback.
- Audit trails.
- Permission-controlled operations.

### Phase 6: Enterprise Governance and Deployment

**Objective:** Prepare CodeGraph AI for enterprise adoption.

Planned capabilities:

- Private cloud deployment.
- On-premises deployment.
- Enterprise authentication.
- Role-based access control.
- Tenant isolation.
- Audit and compliance controls.
- Enterprise policy management.
- Monitoring and observability.
- Scalability and performance optimization.

---

## Project Status

CodeGraph AI is currently in its **Repository Intelligence Foundation** stage.

The immediate focus is to make repository indexing, symbol extraction, dependency resolution, and graph construction accurate and reliable before introducing persistent graph storage and AI-agent capabilities.

The goal is to build a strong code knowledge graph foundation that can eventually support enterprise-grade Graph RAG and governed AI-assisted software engineering.

---

**CodeGraph AI — Building the knowledge graph foundation for enterprise AI engineering.**