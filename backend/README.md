# Backend

Local FastAPI service for the CodeGraph AI extension.

```powershell
uv sync
uv run uvicorn codegraph_ai.main:app --reload --port 8000
```

The current `/chat` handler is intentionally a placeholder. Do not treat it as an actual LLM agent yet.
