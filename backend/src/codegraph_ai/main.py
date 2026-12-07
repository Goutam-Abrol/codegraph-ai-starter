
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from codegraph_ai.services.repository_indexer import RepositoryIndexer
from codegraph_ai.services.graph_builder import CodeGraphBuilder

app = FastAPI(title="CodeGraph AI API", version="0.2.0")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20_000)
    workspace: str | None = None
    active_file: str | None = None


class ChatResponse(BaseModel):
    reply: str


class WorkspaceIndexRequest(BaseModel):
    workspace_path: str = Field(min_length=1, max_length=2000)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "codegraph-ai"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    # Placeholder: LLM orchestration comes in a later milestone.
    context = f" Workspace: {request.workspace}." if request.workspace else ""
    active_file = f" Active file: {request.active_file}." if request.active_file else ""

    return ChatResponse(
        reply=(
            "The agent backend is connected. Repository indexing and LLM "
            f"workflow are the next implementation milestones.{context}{active_file}"
        )
    )


@app.post("/workspace/index")
def index_workspace(request: WorkspaceIndexRequest) -> dict:
    try:
        workspace = Path(request.workspace_path).expanduser().resolve()

        if not workspace.exists() or not workspace.is_dir():
            raise HTTPException(
                status_code=400,
                detail="Workspace path must be an existing directory",
            )

        indexer = RepositoryIndexer()
        return indexer.index(str(workspace))

    except HTTPException:
        raise
    except (OSError, ValueError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
@app.post("/workspace/graph")
def build_workspace_graph(request: WorkspaceIndexRequest) -> dict:
    try:
        workspace = Path(request.workspace_path).expanduser().resolve()

        if not workspace.exists() or not workspace.is_dir():
            raise HTTPException(
                status_code=400,
                detail="Workspace path must be an existing directory",
            )

        # Step 1: Extract repository information
        indexer = RepositoryIndexer()
        index_data = indexer.index(str(workspace))

        # Step 2: Build the code graph
        graph_builder = CodeGraphBuilder()
        graph = graph_builder.build(index_data)

        return graph

    except HTTPException:
        raise
    except (OSError, ValueError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
