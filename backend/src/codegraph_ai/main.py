from fastapi.responses import HTMLResponse
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from codegraph_ai.services.repository_indexer import RepositoryIndexer
from codegraph_ai.services.graph_builder import CodeGraphBuilder

app = FastAPI(title="CodeGraph AI API", version="0.2.0")


@app.get("/", response_class=HTMLResponse)
async def home():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CodeGraph AI | Engineering Intelligence</title>
        <style>
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                font-family: Inter, Arial, sans-serif;
                background: #0b1020;
                color: #f1f5f9;
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 24px;
            }

            .container {
                max-width: 850px;
                width: 100%;
                text-align: center;
            }

            .logo {
                font-size: 17px;
                font-weight: 700;
                letter-spacing: 2px;
                color: #60a5fa;
                margin-bottom: 45px;
            }

            .status {
                display: inline-block;
                padding: 8px 15px;
                border: 1px solid #166534;
                border-radius: 30px;
                color: #86efac;
                background: #14532d33;
                font-size: 13px;
                margin-bottom: 25px;
            }

            h1 {
                font-size: clamp(38px, 7vw, 64px);
                line-height: 1.1;
                margin-bottom: 22px;
            }

            h1 span {
                color: #60a5fa;
            }

            .description {
                color: #94a3b8;
                font-size: 17px;
                line-height: 1.8;
                max-width: 650px;
                margin: 0 auto 38px;
            }

            .links {
                display: flex;
                justify-content: center;
                gap: 14px;
                flex-wrap: wrap;
            }

            a {
                text-decoration: none;
                padding: 13px 22px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 14px;
            }

            .primary {
                background: #2563eb;
                color: white;
            }

            .secondary {
                border: 1px solid #334155;
                color: #cbd5e1;
            }

            .features {
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 15px;
                margin-top: 65px;
                text-align: left;
            }

            .feature {
                background: #151d30;
                border: 1px solid #263248;
                padding: 22px;
                border-radius: 12px;
            }

            .feature h3 {
                font-size: 15px;
                margin-bottom: 10px;
            }

            .feature p {
                font-size: 13px;
                line-height: 1.6;
                color: #94a3b8;
            }

            footer {
                color: #64748b;
                font-size: 12px;
                margin-top: 55px;
            }

            @media (max-width: 600px) {
                .features {
                    grid-template-columns: 1fr;
                }
            }
        </style>
    </head>

    <body>
        <main class="container">
            <div class="logo">CODEGRAPH AI</div>

            <div class="status">● Backend service is running</div>

            <h1>Understand your code.<br>
                <span>Engineer with intelligence.</span>
            </h1>

            <p class="description">
                An enterprise AI engineering platform that understands
                software repositories through code intelligence,
                knowledge graphs and AI-powered engineering workflows.
            </p>

            <div class="links">
                <a class="primary" href="/docs">Explore API Documentation</a>
                <a class="secondary" href="/health">Check Backend Health</a>
            </div>

            <section class="features">
                <div class="feature">
                    <h3>Repository Intelligence</h3>
                    <p>Analyze source code, files, symbols and dependencies.</p>
                </div>

                <div class="feature">
                    <h3>Knowledge Graphs</h3>
                    <p>Build connected representations of software systems.</p>
                </div>

                <div class="feature">
                    <h3>AI Engineering</h3>
                    <p>Build toward intelligent, governed engineering agents.</p>
                </div>
            </section>

            <footer>
                CodeGraph AI · Enterprise Engineering Intelligence
            </footer>
        </main>
    </body>
    </html>
    """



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
        return indexer.index(str(workspace), include_binding_flow=False)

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
