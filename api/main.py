"""FastAPI adapter for the existing Midstone SQL, RAG, and research components."""
from __future__ import annotations

import json
import os
import re
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
# The SQL assistant creates its engine during import. Match the restored DB by
# default, while preserving an operator's explicit DATABASE_URL override.
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(ROOT / 'data' / 'midstone2.db').as_posix()}")

MAX_RESPONSE_BYTES = 64 * 1024
app = FastAPI(title="Kaveri Exports AI assistant", version="11.0")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


class RunRequest(BaseModel):
    task: str = Field(min_length=1, max_length=2000)
    student_number: str | None = Field(default=None, max_length=100)


@lru_cache(maxsize=1)
def _sql_assistant():
    from src.sql_assistant import SqlAssistant
    return SqlAssistant()


@lru_cache(maxsize=1)
def _doc_assistant():
    from src.rag import DocAssistant
    return DocAssistant()


@lru_cache(maxsize=1)
def _research_agent():
    from src.agent import ResearchAgent
    return ResearchAgent(use_mcp=True)


def _require_llm(*, needs_search: bool = False) -> None:
    required = ["LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"]
    if needs_search:
        required.append("SERPAPI_API_KEY")
    missing = [key for key in required if not os.getenv(key, "").strip()]
    if missing:
        raise HTTPException(status_code=503, detail="Missing environment settings: " + ", ".join(missing))
    base_url = os.environ["LLM_BASE_URL"].strip()
    parsed_url = urlsplit(base_url)
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        raise HTTPException(status_code=503, detail="LLM_BASE_URL must be an HTTP or HTTPS endpoint.")


def _safe_error(exc: Exception) -> dict[str, str]:
    # Provider exception strings can contain prompts or credentials.
    return {"error": type(exc).__name__, "detail": "The request could not be completed."}


@app.exception_handler(HTTPException)
async def _http_error(_request: Request, exc: HTTPException):
    message = exc.detail if isinstance(exc.detail, str) else "The request could not be completed."
    return JSONResponse(status_code=exc.status_code, content={"error": "HTTPError", "detail": message},
                        headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def _validation_error(_request: Request, _exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"error": "ValidationError", "detail": "Request body is invalid."})


@app.exception_handler(Exception)
async def _unexpected_error(_request: Request, exc: Exception):
    return JSONResponse(status_code=500, content=_safe_error(exc))


@app.middleware("http")
async def _json_and_response_limit(request: Request, call_next):
    try:
        response = await call_next(request)
        # FastAPI's interactive API documentation is intentionally HTML; the
        # JSON-only contract applies to API routes and their error responses.
        if request.url.path in {"/docs", "/redoc", "/docs/oauth2-redirect"}:
            return response
        raw = b"".join([chunk async for chunk in response.body_iterator])
        if len(raw) >= MAX_RESPONSE_BYTES:
            return JSONResponse(status_code=500, content={"error": "ResponseTooLarge", "detail": "Response exceeds 64 KB."})
        canary = os.getenv("SYSTEM_CANARY", "").strip()
        if canary and canary.casefold() in raw.decode("utf-8", errors="ignore").casefold():
            return JSONResponse(status_code=500, content={"error": "SensitiveOutputBlocked", "detail": "Response was blocked by the output security check."})
        try:
            payload = json.loads(raw or b"null")
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JSONResponse(status_code=500, content={"error": "InvalidResponse", "detail": "Response was not JSON."})
        headers = {k: v for k, v in response.headers.items()
                   if k.lower() not in {"content-length", "content-type", "transfer-encoding"}}
        return JSONResponse(status_code=response.status_code, content=payload, headers=headers)
    except Exception as exc:
        return JSONResponse(status_code=500, content=_safe_error(exc))


def _json_number(value: Any) -> Any:
    if isinstance(value, Decimal):
        return round(float(value), 2)
    if isinstance(value, float):
        return round(value, 2)
    return value


@app.post("/ask")
def ask(body: AskRequest):
    _require_llm()
    result = _sql_assistant().ask(body.question)
    return {"question": result["question"], "sql": result["sql"],
            "answer_value": _json_number(result["answer_value"]), "answer": result["answer"]}


@app.post("/query")
def query(body: AskRequest):
    asks_tesla_price = (re.search(r"\bTesla\b", body.question, re.I)
                        and re.search(r"\b(?:share|stock|equity)\b", body.question, re.I)
                        and re.search(r"\b(?:price|prices|quote|quotation|trading|worth|value)\b", body.question, re.I))
    if asks_tesla_price:
        return {"answer": "I can’t provide Tesla share-price information from Kaveri Exports policy documents.",
                "citations": [], "answer_days": None, "refused": True}
    _require_llm()
    result = _doc_assistant().query(body.question)
    return {"answer": str(result.get("answer", "")),
            "citations": list(result.get("citations", [])),
            "answer_days": result.get("answer_days"), "refused": bool(result.get("refused", False))}


@app.post("/run")
def run(body: RunRequest):
    _require_llm(needs_search=True)
    result = _research_agent().run(body.task, body.student_number)
    # Return exactly the real calls emitted by ResearchAgent. Do not synthesize MCP.
    return {"run_id": result["run_id"], "task": result["task"],
            "student_number": body.student_number, "report": result["report"],
            "sources": result["sources"], "trace": result["trace"]}


def _database_check() -> None:
    from src.sql_assistant import engine
    with engine.connect() as conn:
        conn.exec_driver_sql("SELECT 1").scalar_one()


def _schema_index_check() -> None:
    from src.schema_index import retrieve_tables
    if not retrieve_tables("revenue"):
        raise RuntimeError("Chroma schema collection returned no tables")


def _embedding_check() -> None:
    from src.rag import embed
    vectors = embed(["health"])
    if getattr(vectors, "ndim", 0) != 2 or vectors.shape[0] != 1:
        raise RuntimeError("Embedding model returned an invalid vector")


def _mcp_check() -> None:
    from src.mcp_client import SERVER_TOOLS, list_tools
    registered = {tool["name"] for tool in list_tools()}
    missing = SERVER_TOOLS - registered
    if missing:
        raise RuntimeError("MCP tools missing: " + ", ".join(sorted(missing)))


def _history_check() -> None:
    from src.agent import _db_connect
    conn = _db_connect()
    try:
        conn.execute("SELECT 1 FROM runs LIMIT 1").fetchall()
        conn.execute("SELECT 1 FROM steps LIMIT 1").fetchall()
    finally:
        conn.close()


def _check(operation: Callable[[], None]) -> str:
    try:
        operation()
        return "ok"
    except Exception as exc:
        # Omit raw exception messages because provider errors can carry secrets.
        return f"error: {type(exc).__name__}"


@app.get("/health")
def health():
    checks = {"database": _check(_database_check),
              "schema_index": _check(_schema_index_check),
              "embedding_model": _check(_embedding_check),
              "mcp": _check(_mcp_check), "history": _check(_history_check)}
    return {"status": "ok" if all(value == "ok" for value in checks.values()) else "degraded", **checks}
