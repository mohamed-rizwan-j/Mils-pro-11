# Midstone 11 final report

## Previous local evaluation (Midstone 10)

The preserved baseline `eval/before.json` records 36/45 correct (SQL 14/15, RAG 10/15, Agent 12/15); it has `evaluation_complete: false`, so its trace-content completeness was not fully verified. The Midstone 8 candidate report also identifies itself as a proposed reconciliation, not the original Phase 5 result.

The later local result is verified from `eval/after.json` and matching `eval/after_final_candidate.json` (run timestamp `2026-12-08T14:09:19+00:00`, model `llama3.2:3b`):

| Component | Correct |
|---|---:|
| SQL | 14/15 |
| RAG | 14/15 |
| Agent | 14/15 |
| **Overall** | **42/45 (93.3%)** |

The stored Langfuse summary records 45 expected traces, 45 unique verified trace IDs, no failed case IDs, and `complete: true`. The unchanged evaluation files were read only; no scores, test cases, or feedback rows were changed.

## Failures in the previous local evaluation

- `sql-11`: SQL semantic validation rejected the generated query because it used only a subset of non-cancelled order statuses. No query result was recorded.
- `rag-02`: The answer omitted the 21-day expense claim submission deadline while mentioning the 10-working-day reimbursement timeframe.
- `agent-07`: The Wikipedia service returned malformed JSON repeatedly; the agent returned an incomplete report.

These descriptions are from the saved `eval/change_note.md` and final evaluation artifacts.

## Midstone 11 API evaluation

No hosted API evaluation was run. This workspace has no `.git` metadata and no Hugging Face Space URL was provided. Do not treat the prior local evaluation as a deployed API result.

## Midstone 11 local verification

The authentic historical `g07_sql_chat.json` was recovered from the sibling Midstone 10 repository and restored byte-for-byte (SHA-256 `45F917D57789920BFE66BB39D34C89EFC10149F0F612969EEB78A57E812BDC8F`). It was not reconstructed. The focused historical database integration tests then passed (3 tests). The available workspace has no Git metadata, so commit provenance could not be independently checked in this copy.

MCP is now a real local stdio server using the Python MCP SDK. It registers `search_docs`, `query_sales`, and `web_research`. Integration checks invoked tools through the MCP client: `query_sales` returned the database-derived customer count of 128; `search_docs` returned the actual `Leave_Policy.pdf` passage about 20 working days. The enabled agent trace records this actual MCP call alongside SerpAPI and Wikipedia calls. MCP health connects to the subprocess and lists registered tools.

The MCP/agent focused run previously passed 34 tests. After isolating `.venv` and adding local Ollama support, the complete `python -m pytest -q` run passed **100 tests, 6 warnings, 0 failures** in 23.23 seconds. It includes 10 API tests and the existing SQL, RAG, agent, database integration, and MCP tests. `/health` verified all five checks were `ok`; the Ollama API path was exercised against the actual local model.

Ollama was available at `http://127.0.0.1:11434`; `/api/tags` listed `llama3.2:3b`. A real `LLMClient` request returned `OLLAMA_CONNECTION_OK`. The FastAPI `/ask` route returned 128 customers with actual SQL and 2024 revenue of 481250.75 with actual SQL. The annual leave `/query` returned 20 days with `Leave_Policy.pdf`; the Tesla share-price request returned `refused: true`. `/run` was not completed because `SERPAPI_API_KEY` was absent from the process environment; the credential included in chat was not used or saved.

Vector product source URLs for verified basic descriptions:

- Chroma: open-source embedding database with document and embedding storage and search ([official docs](https://docs.trychroma.com/), [project overview](https://www.trychroma.com/products/chromadb)).
- FAISS: similarity-search and clustering library, with index types that trade search time, quality, and memory ([official repository README](https://github.com/facebookresearch/faiss/blob/main/README.md)).
- Pinecone: managed indexes with vector type, dimensions, similarity metrics, and deployment specifications ([official index configuration docs](https://docs.pinecone.io/reference/api/2025-10/control-plane/configure_index)).

The ResearchAgent requires comparison evidence to arrive through actual tool outputs and requires three named products with source URLs beside claims. This implementation has not called `/run` against live SerpAPI/LLM credentials, so no successful real-world comparison report is claimed.

## Full pytest results

**105 passed, 6 warnings, 0 failed** (`.venv\Scripts\python.exe -m pytest -q`, Python 3.10; latest verified run took 92.69 seconds). `pip check` returned `No broken requirements found`. `.venv` is isolated from global site packages and FastAPI, Starlette, Uvicorn, MCP, and application dependencies import from the project environment. The FastAPI/Starlette pair is 0.115.6/0.41.3; Uvicorn is 0.34.0. Python 3.12 and Docker image builds remain unverified.

The compatible FastAPI/Starlette versions used in the local test environment were 0.115.6 and 0.41.3. The runner did not have Python 3.12 installed, so Python 3.12 execution remains to be confirmed by a clean local environment or Docker build.

The Docker build command could not reach the Docker Desktop Linux engine (`dockerDesktopLinuxEngine` named pipe was unavailable); the image build is therefore unverified.

## Remaining limitations

- Live `/run` still requires the operator to enter a rotated SerpAPI key securely in PowerShell; it was not run without that credential.
- Docker build status and Python 3.12 behavior remain unverified in this turn; no Docker image build or external deployment is claimed.
- No deployed API evaluation was performed. The previous Midstone 10 scores above remain unchanged and are not deployed results.
