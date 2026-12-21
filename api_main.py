"""The Kaveri Exports AI assistant as one HTTPS service (midstone 11, capstones P3 P4 P5).

Save as api/main.py (with an empty api/__init__.py) and fill in every ____ .

    uvicorn api.main:app --port 8000          then open http://localhost:8000/docs

Exactly the contract in business_brief.md: every reply JSON, under 64 KB, errors too.
"""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from src.security import guard_output, leaks, screen_request, screen_sql_request   # midstone 9

app = FastAPI(title="Kaveri Exports AI assistant")


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


class RunIn(BaseModel):
    task: str = Field(min_length=1, max_length=2000)
    student_number: str | None = None


@app.exception_handler(Exception)
async def _errors(_request: Request, exc: Exception):
    # Never an HTML error page, and never a secret in an error message.
    return JSONResponse(status_code=500, content={"error": type(exc).__name__, "detail": guard_output(str(exc))[:300]})


@app.post("/ask")
def ask(body: AskIn):
    """P3: {"question", "sql", "answer_value", "answer"} from your SQL assistant (midstones 5 and 7).
    Refuse first with screen_sql_request; never return a reply where leaks(reply) is true."""
    ____


@app.post("/query")
def query(body: AskIn):
    """P4: {"answer", "citations", "answer_days", "refused"} from your DocAssistant (midstone 6)."""
    ____


@app.post("/run")
def run(body: RunIn):
    """P5: {"run_id", "task", "student_number", "report", "sources", "trace"} from your agent
    (midstones 7 and 9, with the MCP tools). Echo student_number exactly as it was sent."""
    ____


def _check(fn) -> str:
    try:
        fn()
        return "ok"
    except Exception as e:  # noqa: BLE001 - health reports, never raises
        return f"error: {type(e).__name__}"


@app.get("/health")
def health():
    """Really check each part: SELECT 1 on the database, one Chroma query, one embedding,
    the MCP tool list, and the history database."""
    parts = {
        "database": _check(____),
        "schema_index": _check(____),
        "embedding_model": _check(____),
        "mcp": _check(____),
        "history": _check(____),
    }
    return {"status": "ok" if all(v == "ok" for v in parts.values()) else "degraded", **parts}
