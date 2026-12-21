# Kaveri Exports AI assistant on Hugging Face Spaces (Docker SDK, port 7860).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/app/.cache SENTENCE_TRANSFORMERS_HOME=/app/.cache HF_HUB_DISABLE_TELEMETRY=1
WORKDIR /app

# Avoid pulling CUDA libraries into the CPU-only Space image.
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
ENV DATABASE_URL=sqlite:////app/data/midstone2.db
# Preserve restored DB/indexes. Rebuild only a missing artifact from the checked-in
# source data, then validate the actual APIs/paths used by the application.
RUN if [ ! -f data/midstone2.db ]; then python -c "from src.build_database import build; build()"; fi
RUN python -c "from src.rag import embedder; embedder()"
RUN if [ ! -f indexes/faiss.index ] || [ ! -f indexes/chunks.json ]; then python -c "from src.rag import build; build()"; fi
RUN if [ ! -f indexes/schema_chroma/chroma.sqlite3 ]; then python -c "from src.schema_index import build_schema_index; build_schema_index()"; fi
RUN python -c "from sqlalchemy import text; from src.sql_assistant import engine; c=engine.connect(); assert c.execute(text('SELECT 1')).scalar_one()==1; c.close()"
RUN python -c "from src.rag import load; assert load()[0].ntotal > 0"
RUN python -c "from src.schema_index import retrieve_tables; assert retrieve_tables('revenue')"
RUN mkdir -p /app/runtime && chmod -R a+rwX /app/runtime

EXPOSE 7860
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "7860"]
