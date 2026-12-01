# UCB Technology

> A healthcare data processing API (FastAPI + SQLAlchemy + PostgreSQL) with a grounded RAG endpoint — **"Ask your records"** — that answers natural-language questions from the stored data and cites its sources.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
![Tests](https://img.shields.io/badge/pytest-passing-brightgreen)
![License](https://img.shields.io/badge/License-MIT-green)

**All data in this project is synthetic.** Names, phone numbers, emails and lab values are invented sample data for demonstration only — no real patient information is used anywhere.

## Features

- **Patients, lab reports, prescriptions** — full CRUD with Pydantic validation, search/filter, pagination, and proper HTTP status codes (201 created, 404 not found, 422 invalid input).
- **"Ask your records" (RAG)** — `POST /ask` takes a natural-language question, retrieves the most relevant records, and answers **only from those records**, with source citations (record type + id + similarity score).
- **PostgreSQL** in Docker, with a **SQLite fallback** for local runs without Postgres (switch via `DATABASE_URL`).
- **Dockerised** — `Dockerfile` (non-root user, pinned dependencies) + `docker-compose.yml` (api + Postgres with healthchecks).
- **Tested** — pytest suite covering CRUD, validation, and the RAG retrieval path.
- **Honest answers** — with an OpenAI key, `/ask` answers with an LLM; without one it returns an *extractive* answer (the best retrieved records, quoted verbatim and labelled as such). It never invents facts, and says "The records do not contain that information" when nothing relevant is found.

## Architecture

```mermaid
flowchart LR
    Client["Client / curl / Swagger UI"] --> API["FastAPI app"]
    API --> CRUD["CRUD routers\npatients · lab-reports · prescriptions"]
    API --> ASK["POST /ask"]
    CRUD --> DB[("PostgreSQL\n(or SQLite locally)")]
    ASK --> EMB["Embedder\nall-MiniLM-L6-v2\n(local, no API key)"]
    EMB --> VEC[("Chroma vector store\n(or in-memory fallback)")]
    VEC --> ANS["Answer\nLLM (optional) or\nextractive fallback"]
    ANS --> Client
```

## Quickstart

### With Docker (recommended)

```bash
git clone https://github.com/mudassirhussainansari/ucb-technology.git
cd ucb-technology
docker compose up --build
```

The API starts at `http://localhost:8000` (Swagger UI at `/docs`). The first run downloads the embedding model (~90 MB) once; it is cached in a Docker volume afterwards.

### Without Docker (local, SQLite)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.seed_data   # loads the synthetic sample data
uvicorn app.main:app --reload
```

## Try it

```bash
# Health check
curl http://localhost:8000/health

# List patients (seeded data: 6 patients, 15 lab reports, 9 prescriptions)
curl http://localhost:8000/patients

# Search patients by name
curl "http://localhost:8000/patients?search=Meera"

# Abnormal lab reports only
curl "http://localhost:8000/lab-reports?status=abnormal"

# Create a patient
curl -X POST http://localhost:8000/patients \
  -H "Content-Type: application/json" \
  -d '{"full_name": "Test Kumar", "age": 30, "gender": "Male", "blood_group": "A+"}'

# Rebuild the search index after adding data, then ask a question
curl -X POST http://localhost:8000/ask/reindex
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is Aarav Sharma'\''s HbA1c result?"}'
```

Example `/ask` response (extractive mode, no API key):

```json
{
  "question": "What is Aarav Sharma's HbA1c result?",
  "answer": "Extractive answer (no LLM configured — quoting the most relevant record): Lab report for Aarav Sharma: HbA1c is 6.8 % (reference range 4.0 - 5.6), status abnormal, reported on 2026-11-20.",
  "mode": "extractive",
  "sources": [
    {
      "record_type": "lab_report",
      "record_id": 1,
      "text": "Lab report for Aarav Sharma: HbA1c is 6.8 % (reference range 4.0 - 5.6), status abnormal, reported on 2026-11-20.",
      "score": 0.81
    }
  ]
}
```

With `OPENAI_API_KEY` set (in `.env`), the same request returns `"mode": "llm"` and a short LLM-written answer grounded on the same cited sources.

## API reference

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| GET | `/health` | Liveness check |
| GET | `/patients` | List patients (`?search=`, `?skip=`, `?limit=`) |
| POST | `/patients` | Create a patient (201) |
| GET | `/patients/{id}` | Get one patient |
| PUT | `/patients/{id}` | Update a patient |
| DELETE | `/patients/{id}` | Delete a patient (204) |
| GET | `/lab-reports` | List reports (`?patient_id=`, `?status=normal\|abnormal\|critical`) |
| POST | `/lab-reports` | Create a lab report (201) |
| GET/PUT/DELETE | `/lab-reports/{id}` | Get / update / delete a report |
| GET | `/prescriptions` | List prescriptions (`?patient_id=`) |
| POST | `/prescriptions` | Create a prescription (201) |
| GET/PUT/DELETE | `/prescriptions/{id}` | Get / update / delete a prescription |
| POST | `/ask` | Ask a question about the records |
| POST | `/ask/reindex` | Rebuild the search index from the database |

Full interactive docs: `http://localhost:8000/docs` (Swagger) and `/redoc`.

## How the RAG pipeline works

```
database rows ──► chunking ──► embedding ──► vector store ──► retrieval ──► answer
```

1. **Chunking** (`app/rag/chunking.py`) — each database row becomes one short plain-English text chunk, e.g. *"Lab report for Aarav Sharma: HbA1c is 6.8 % (reference range 4.0 - 5.6), status abnormal…"*. Long text is split into overlapping word windows so facts are never cut in half. Every chunk carries metadata (record type + id) for citations.
2. **Embedding** (`app/rag/embeddings.py`) — each chunk is turned into a 384-number vector with `sentence-transformers` (`all-MiniLM-L6-v2`), a small model that runs locally with no API key. If that library is not installed or the model cannot be downloaded, a deterministic hashing embedder is used instead, so the API still works (the active embedder is reported by `/ask/reindex`).
3. **Vector store** (`app/rag/store.py`) — vectors live in **Chroma** (persistent, local folder `chroma_db`). If Chroma is unavailable, an in-memory cosine-similarity store is used. Both expose the same interface.
4. **Retrieval** — the question is embedded the same way and the top-k nearest chunks are fetched. Chunks below a similarity threshold are dropped, so an unrelated question returns no sources.
5. **Answer** (`app/rag/answer.py`) — with `OPENAI_API_KEY` set, a small LLM writes a short answer using **only** the retrieved chunks (and says so when the answer is not in them). Without a key, the answer quotes the best chunk verbatim and is labelled `extractive`. Either way the response includes the sources, so every claim can be checked.

## Project structure

```
ucb-technology/
├── app/
│   ├── main.py                 # FastAPI app, routers, /health
│   ├── config.py               # Settings from environment variables
│   ├── database.py             # SQLAlchemy engine + session (Postgres/SQLite)
│   ├── models.py               # Patient, LabReport, Prescription tables
│   ├── schemas.py              # Pydantic request/response validation
│   ├── crud.py                 # Database operations used by the routers
│   ├── seed.py                 # Synthetic sample data (6 patients, 15 reports, 9 Rx)
│   ├── routers/                # patients.py, lab_reports.py, prescriptions.py, ask.py
│   └── rag/                    # chunking.py, embeddings.py, store.py, answer.py
├── scripts/seed_data.py        # `python -m scripts.seed_data`
├── tests/                      # pytest: CRUD, validation, RAG retrieval
├── Dockerfile                  # python:3.12-slim, non-root user
├── docker-compose.yml          # api + postgres (healthchecks)
├── requirements.txt            # pinned dependencies
└── .env.example                # copy to .env and fill in
```

## Running the tests

```bash
pytest -v
```

Tests use a throwaway in-memory SQLite database and never touch the real data. They cover patient/lab/prescription CRUD, input validation (bad age, bad blood group, end date before start date, missing patient), and the RAG path (grounded answer with citations, honest "not in the records" reply for unrelated questions).

## What this project proves

- **FastAPI + REST design** — resource routers, Pydantic validation, correct status codes, dependency-injected DB sessions.
- **SQLAlchemy + PostgreSQL** — relational modelling with foreign keys and cascading deletes; SQLite fallback via configuration, not code changes.
- **RAG, end to end** — chunking, local embeddings, vector search (Chroma), grounded answering with citations, and an honest fallback when no LLM is configured.
- **Docker** — multi-service compose setup with healthchecks, non-root image user, and persistent volumes for the database, model cache and vector store.
- **Testing** — pytest with a real TestClient and an isolated test database.

## Configuration

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `DATABASE_URL` | `sqlite:///./ucb.db` | Postgres URL in Docker: `postgresql+psycopg://ucb:ucb@db:5432/ucb` |
| `CHROMA_PATH` | `./chroma_db` | Where Chroma persists the vector index |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Local sentence-transformers model |
| `OPENAI_API_KEY` | *(empty)* | Optional — enables LLM answers in `/ask` |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model used when a key is set |
| `RAG_TOP_K` | `5` | Chunks retrieved per question |

## License

MIT — see [LICENSE](LICENSE).
