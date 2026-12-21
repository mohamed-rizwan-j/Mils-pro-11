# Architecture

`api/main.py` exposes FastAPI routes over the existing Midstone components. SQL and RAG retain their original assistants and data; MCP is implemented as a local stdio server process using the official Python MCP SDK.

```mermaid
flowchart LR
    User[HTTP client] --> API[FastAPI api/main.py]
    API -->|POST /ask| SQL[SqlAssistant.ask]
    API -->|POST /query| RAG[DocAssistant.query]
    API -->|POST /run| Agent[ResearchAgent.run use_mcp]
    SQL --> LLM[Shared OpenAI compatible LLM client]
    RAG --> LLM
    Agent --> LLM
    SQL --> DB[(Sales SQLite database)]
    API -. GET /health .-> Schema[Chroma schema collection]
    Schema --> Embed[SentenceTransformer embedding model]
    RAG --> Docs[Policy PDFs]
    RAG --> FAISS[(FAISS RAG vector index)]
    FAISS --> Embed
    Agent --> Serp[SerpAPI]
    Agent --> Wiki[Wikipedia]
    Agent -->|MCP stdio client| Client[MCP ClientSession]
    Client -->|spawn python -m src.mcp_server| Server[FastMCP server]
    Server --> SearchDocs[search_docs]
    Server --> QuerySales[query_sales]
    Server --> WebResearch[web_research]
    SearchDocs --> Docs
    QuerySales --> DB
    WebResearch --> Serp
    Agent --> History[(agent_history.db runs and steps)]
    API -. GET /health .-> Client
```

The SQL/RAG modules use `src.llm_client.LLMClient`; the agent uses `src.config.chat_model()` (LangChain `ChatOpenAI`). All use `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL`. Local Ollama is supported through its OpenAI-compatible endpoint. A Hugging Face Space must use a cloud-reachable OpenAI-compatible endpoint because its container cannot reach Ollama on the developer's laptop at `127.0.0.1`. RAG and health embeddings use the existing SentenceTransformer model through `src.rag.embed`.

## Request flows

| Endpoint | Flow |
|---|---|
| `POST /ask` | Calls cached `src.sql_assistant.SqlAssistant.ask(question)`. It creates and validates a read-only SELECT and executes it against the actual database configured by `DATABASE_URL` (default `data/midstone2.db`). |
| `POST /query` | Calls cached `src.rag.DocAssistant.query(question)`, which retrieves evidence from the existing FAISS RAG index and validates policy answers/citations. Tesla share-price questions are refused before RAG. |
| `POST /run` | Calls `ResearchAgent.run(..., use_mcp=True)`. The agent executes real SerpAPI and Wikipedia tools and an MCP `search_docs` call. MCP calls use `src.mcp_client`: each operation launches the local server, initializes `ClientSession`, lists tools, invokes a registered tool, then closes the session and subprocess. The trace is built from tool execution results and saved in history SQLite. Additional model-requested MCP tools route through the same client. |
| `GET /health` | Executes `SELECT 1`, queries the existing Chroma schema collection, embeds one word, connects to MCP and lists its registered tools, and queries the history SQLite tables. A component reports `ok` only if its operation succeeds. |

## MCP tools

- `search_docs(query, limit)` loads the actual RAG index metadata (`indexes/chunks.json`, falling back to source policies) and returns matching source/page/passages.
- `query_sales(sql)` uses `src.sql_assistant.check_sql` and `run_select` to execute bounded, read-only SQL against the sales database.
- `web_research(query)` delegates to the existing `src.agent.serpapi_search`; it does not simulate web results.

MCP uses stdio, so stdout is reserved for protocol messages. The parent client inherits runtime environment settings without including them in tool output. Server/client errors are returned as safe API errors or health status. FastAPI middleware ensures JSON API responses, blocks `SYSTEM_CANARY`, and caps response bodies below 64 KB.
