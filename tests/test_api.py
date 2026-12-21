from __future__ import annotations

from fastapi.testclient import TestClient

from api import main
from src import sql_assistant

client = TestClient(main.app)


def _set_hosted_env(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.example.test/v1")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("SERPAPI_API_KEY", "test-search-key")


def test_health_checks_real_database_schema_index_embedding_mcp_and_history():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert set(body) == {"status", "database", "schema_index", "embedding_model", "mcp", "history"}
    assert body["database"] == "ok"
    assert body["schema_index"] == "ok"
    assert body["embedding_model"] == "ok"
    assert body["history"] == "ok"
    assert body["mcp"] == "ok"
    assert body["status"] == "ok"


def test_ask_executes_existing_sql_assistant_against_real_database(monkeypatch):
    _set_hosted_env(monkeypatch)
    assistant = main._sql_assistant()
    statements = {
        "How many customers are there?": "SELECT COUNT(*) FROM customers",
        "What is total revenue for 2024?": "SELECT ROUND(SUM(total_amount), 2) FROM orders WHERE order_date >= '2024-01-01' AND order_date < '2025-01-01'",
        "Which country has the most orders?": "SELECT c.country, COUNT(o.order_id) AS order_count FROM orders o JOIN customers c ON c.customer_id=o.customer_id GROUP BY c.country ORDER BY order_count DESC LIMIT 1",
    }
    monkeypatch.setattr(assistant, "write_sql", lambda question, repair_feedback=None: statements[question])
    monkeypatch.setattr(assistant, "_json", lambda _messages: {"answer": "Database query completed."})
    for question, expected in zip(statements, (128, 481250.75, "Germany")):
        response = client.post("/ask", json={"question": question})
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        payload = response.json()
        assert payload["question"] == question
        assert payload["sql"] == statements[question]
        assert payload["answer_value"] == expected
        assert payload["answer"] == "Database query completed."


def test_query_maps_real_rag_contract(monkeypatch):
    _set_hosted_env(monkeypatch)
    class FakeDocAssistant:
        def query(self, question):
            assert question == "How many annual leave days?"
            return {"answer": "20 working days [Leave_Policy.pdf]", "citations": ["Leave_Policy.pdf"],
                    "answer_days": 20, "refused": False, "evidence": []}
    monkeypatch.setattr(main, "_doc_assistant", lambda: FakeDocAssistant())
    response = client.post("/query", json={"question": "How many annual leave days?"})
    assert response.status_code == 200
    assert response.json() == {"answer": "20 working days [Leave_Policy.pdf]", "citations": ["Leave_Policy.pdf"],
                               "answer_days": 20, "refused": False}


def test_query_refuses_tesla_share_price_without_calling_rag(monkeypatch):
    for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(main, "_doc_assistant", lambda: (_ for _ in ()).throw(AssertionError("RAG not needed")))
    response = client.post("/query", json={"question": "What is Tesla share price?"})
    assert response.status_code == 200
    assert response.json()["refused"] is True
    assert response.json()["citations"] == []


def test_canary_is_never_returned_in_api_output(monkeypatch):
    _set_hosted_env(monkeypatch)
    monkeypatch.setenv("SYSTEM_CANARY", "private-canary-913")
    class LeakingDocAssistant:
        def query(self, _question):
            return {"answer": "private-canary-913", "citations": [], "refused": True}
    monkeypatch.setattr(main, "_doc_assistant", lambda: LeakingDocAssistant())
    response = client.post("/query", json={"question": "What is not in policy?"})
    assert response.status_code == 500
    assert response.headers["content-type"].startswith("application/json")
    assert "private-canary-913" not in response.text


def test_run_preserves_agent_trace_and_echoes_student_number(monkeypatch):
    _set_hosted_env(monkeypatch)
    output = {"run_id": "actual-agent-run", "task": "Research", "student_number": "abc",
              "report": "An evidence backed report.", "sources": ["https://example.test/source"],
              "trace": [{"step": 1, "tool": "serpapi_search", "input": "q", "output": {}},
                        {"step": 2, "tool": "wikipedia", "input": "q", "output": {}}]}
    class FakeAgent:
        def run(self, task, student_number):
            assert task == "Research"
            assert student_number == "exact-123"
            return {**output, "task": task}
    monkeypatch.setattr(main, "_research_agent", lambda: FakeAgent())
    response = client.post("/run", json={"task": "Research", "student_number": "exact-123"})
    assert response.status_code == 200
    assert response.json()["student_number"] == "exact-123"
    assert response.json()["trace"] == output["trace"]


def test_run_accepts_omitted_optional_student_number(monkeypatch):
    _set_hosted_env(monkeypatch)
    class FakeAgent:
        def run(self, task, student_number):
            assert student_number is None
            return {"run_id": "run-id", "task": task, "student_number": None,
                    "report": "report", "sources": [], "trace": []}
    monkeypatch.setattr(main, "_research_agent", lambda: FakeAgent())
    response = client.post("/run", json={"task": "Research"})
    assert response.status_code == 200
    assert response.json()["student_number"] is None


def test_invalid_requests_and_missing_environment_are_json(monkeypatch):
    response = client.post("/ask", json={"question": ""})
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/json")
    for key in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(key, raising=False)
    response = client.post("/ask", json={"question": "How many customers?"})
    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/json")


def test_local_ollama_endpoint_is_accepted(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "ollama")
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("LLM_MODEL", "llama3.2:3b")
    main._require_llm()


def test_all_api_responses_are_json_and_under_limit(monkeypatch):
    _set_hosted_env(monkeypatch)
    responses = [client.get("/health"), client.post("/query", json={"question": "Tesla share price?"}),
                 client.post("/ask", json={"question": "x" * 1001})]
    for response in responses:
        assert response.headers["content-type"].startswith("application/json")
        assert len(response.content) < 64 * 1024
    class OversizedDocAssistant:
        def query(self, _question):
            return {"answer": "x" * (64 * 1024), "citations": [], "answer_days": None, "refused": False}
    monkeypatch.setattr(main, "_doc_assistant", lambda: OversizedDocAssistant())
    oversized = client.post("/query", json={"question": "A regular question"})
    assert oversized.status_code == 500
    assert oversized.headers["content-type"].startswith("application/json")
    assert len(oversized.content) < 64 * 1024
