---
title: Kaveri Exports AI assistant
sdk: docker
app_port: 7860
---

# Kaveri Exports AI assistant

Production FastAPI wrapper for the restored Midstone SQL, policy RAG, and research agent. The application uses the real SQLite sales database, the existing FAISS/Chroma indexes, and environment-configured OpenAI-compatible LLM services.

## Architecture

See [docs/architecture.md](docs/architecture.md) for the source-accurate component diagram and request flows. `/run` invokes real SerpAPI, Wikipedia, and MCP tools. The local MCP stdio server registers `search_docs`, `query_sales`, and `web_research`.

## API

### Local installation (PowerShell)

Use Python 3.12 for the Docker/runtime target. Create `.venv` only when it does not already exist, then install the project dependencies into it:

```powershell
cd "C:\Users\RIZWAN\Desktop\Mils pro 11"
if (-not (Test-Path .venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For local Ollama, configure this PowerShell session. Child Uvicorn and MCP processes inherit these variables. They do not overwrite or create `.env`.

```powershell
$env:LLM_BASE_URL = 'http://127.0.0.1:11434/v1'
$env:LLM_MODEL = 'llama3.2:3b'
$secureLlmKey = Read-Host 'Enter your LLM API key (for local Ollama, enter its configured local key)' -AsSecureString
$llmKeyPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureLlmKey)
try { $env:LLM_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($llmKeyPointer) }
finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($llmKeyPointer)
    $secureLlmKey.Dispose()
}
$secureKey = Read-Host 'Enter your SerpAPI key' -AsSecureString
$keyPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureKey)
try { $env:SERPAPI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($keyPointer) }
finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($keyPointer)
    $secureKey.Dispose()
}
```

`Read-Host -AsSecureString` does not echo the entered key. PowerShell briefly converts it to a process environment string so Uvicorn and child processes can read it; the application does not save it to a file. Rotate any credential pasted into chat or another public/logged channel.

The default sales DB path is `data/midstone2.db`; `DATABASE_URL` can override it. Existing `indexes/faiss.index`, `indexes/chunks.json`, and `indexes/schema_chroma/` files are reused when available. Missing DB/index artifacts are built in the Docker image from the supplied raw CSVs, policy files, and data dictionary.

### Run locally

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 7860
```

Open Swagger at `http://127.0.0.1:7860/docs`. Example calls:

```powershell
$base = 'http://127.0.0.1:7860'
Invoke-RestMethod -Method Post -Uri "$base/ask" -ContentType 'application/json' -Body '{"question":"How many customers are there?"}'
Invoke-RestMethod -Method Post -Uri "$base/ask" -ContentType 'application/json' -Body '{"question":"What is total revenue for 2024?"}'
Invoke-RestMethod -Method Post -Uri "$base/ask" -ContentType 'application/json' -Body '{"question":"Which country has the most orders?"}'
Invoke-RestMethod -Method Post -Uri "$base/query" -ContentType 'application/json' -Body '{"question":"How many annual leave days?"}'
Invoke-RestMethod -Method Post -Uri "$base/query" -ContentType 'application/json' -Body '{"question":"How do I claim travel expenses?"}'
Invoke-RestMethod -Method Post -Uri "$base/query" -ContentType 'application/json' -Body '{"question":"What is Tesla share price?"}'
Invoke-RestMethod -Method Post -Uri "$base/run" -ContentType 'application/json' -Body '{"task":"Research vector databases and compare three approaches with sources","student_number":"TEST-0028"}'
Invoke-RestMethod -Method Get -Uri "$base/health"
```

Successful replies follow these shapes (the `answer_value`, report, and trace values come from the real components):

```json
{"question":"How many customers are there?","sql":"SELECT COUNT(*) FROM customers","answer_value":128,"answer":"The result is 128."}
{"answer":"Employees get 20 working days [Leave_Policy.pdf, p. 1]","citations":["Leave_Policy.pdf"],"answer_days":20,"refused":false}
{"run_id":"<generated-id>","task":"<submitted task>","student_number":"TEST-0028","report":"<agent report with cited URLs>","sources":["https://..."],"trace":[{"step":1,"tool":"mcp:search_docs","input":"...","output":{}},{"step":2,"tool":"serpapi_search","input":"...","output":{}},{"step":3,"tool":"wikipedia","input":"...","output":{}}]}
{"status":"ok","database":"ok","schema_index":"ok","embedding_model":"ok","mcp":"ok","history":"ok"}
```

Every API response is JSON and capped below 64 KB; the `/docs` page remains interactive HTML. Invalid bodies return 422; missing provider settings return 503. If `SYSTEM_CANARY` is set, the response middleware blocks any output containing it. `/health` executes a database query, Chroma retrieval, one embedding, an MCP connection and tool listing, and history-database queries.

## Evaluation

The saved Midstone 10 evaluation `eval/after.json` contains **42/45 correct (93.3%)**: SQL 14/15, RAG 14/15, Agent 14/15. Its saved Langfuse summary records 45/45 unique verified traces and `evaluation_complete: true`. Remaining cases are `sql-11`, `rag-02`, and `agent-07`; details are in [eval/final_report.md](eval/final_report.md). These are prior local results, not Midstone 11 API results.

Tests:

```powershell
python -m pytest -q
```

The latest full run produced **105 passed, 6 warnings, 0 failed** in the isolated project Python 3.10 environment. This includes the MCP and Ollama configuration regression tests and the recovered historical database integration fixture. `pip check` reported no broken requirements. The existing Midstone 10 evaluation scores and test set were not modified. See the final report.

## Deploy

Build and run the Docker image locally:

```powershell
docker build -t kaveri-ai:midstone11 .

# Copy the blank template only when a local .env file does not already exist.
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env

# After entering local settings in .env, start the container.
docker run --rm -p 7860:7860 --env-file .env kaveri-ai:midstone11
```

The project does not include a real `.env` file. The commands above copy `.env.example` only when `.env` is absent, then open the local file so you can enter settings. Keep `.env` on your computer; never add it to Git or upload it. `.gitignore` excludes it. If `.env` already exists, the copy command leaves it untouched.

The image uses Python 3.12, exposes port 7860, and starts `uvicorn api.main:app`. It reuses restored database and index files present in the build context and builds missing artifacts from the project's source data. The embedding model is cached during image build. Runtime-local research history may be lost when an ephemeral Space restarts.

For Hugging Face Spaces:

1. Create a new **Docker Space** and connect the GitHub repository or upload the deployment source.
2. In **Settings > Variables and secrets**, add `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `SERPAPI_API_KEY`, and `SYSTEM_CANARY`. Store credentials as Secrets. Do not upload `.env`.
3. Set `LLM_BASE_URL` to a cloud-accessible OpenAI-compatible provider URL and use that provider's matching key and model. Do not use `http://127.0.0.1:11434/v1`: inside Spaces, localhost refers to the Space container, not Ollama on your laptop.
4. Wait for the Docker build to complete. Then use the Space's public HTTPS URL (for example, `https://<owner>-<space>.hf.space`) as the API base URL.
5. Test `/health`, `/docs`, and the `/ask`, `/query`, and `/run` endpoints using the examples above.

The local `.env` and Space secrets are separate configurations. Deployment is not considered successful until the Space has actually built and the live API has been checked.
