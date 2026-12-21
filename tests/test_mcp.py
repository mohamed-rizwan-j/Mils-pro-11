from __future__ import annotations

import pytest

from src.mcp_client import call_tool, list_tools
from src.mcp_server import query_sales, search_docs, web_research


def test_mcp_server_registers_actual_tools():
    names = {item["name"] for item in list_tools()}
    assert names == {"search_docs", "query_sales", "web_research"}


def test_mcp_query_sales_invokes_read_only_database_tool():
    result = call_tool("query_sales", {"sql": "SELECT COUNT(*) AS customers FROM customers"})
    assert result["rows"] == [[128]]
    with pytest.raises(ValueError):
        query_sales("DELETE FROM customers")


def test_mcp_search_docs_returns_real_policy_passage():
    result = call_tool("search_docs", {"query": "annual leave entitlement"})
    assert result["results"]
    assert any("Leave_Policy.pdf" == item["source"] and "20 working days" in item["text"]
               for item in result["results"])


def test_mcp_web_research_delegates_to_real_serpapi_function(monkeypatch):
    from src import agent

    monkeypatch.setattr(agent, "serpapi_search", lambda query: {
        "provider": "serpapi", "results": [{"title": query, "link": "https://example.test", "snippet": "real delegate"}]
    })
    result = web_research("vector database")
    assert result["provider"] == "serpapi"
    assert result["results"][0]["link"] == "https://example.test"
