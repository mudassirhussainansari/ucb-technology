"""UCB Technology — healthcare data processing API with grounded Q&A (RAG).

Run locally:
    uvicorn app.main:app --reload

Run with Docker:
    docker compose up --build

Interactive docs: http://localhost:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import ask, lab_reports, patients, prescriptions


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create the tables on startup (no-op if they already exist).
    init_db()
    yield


app = FastAPI(
    title="UCB Technology API",
    description=(
        "Healthcare data processing API — patients, lab reports and "
        "prescriptions — with a grounded RAG endpoint ('Ask your records') "
        "that answers questions from the stored data and cites its sources."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(patients.router)
app.include_router(lab_reports.router)
app.include_router(prescriptions.router)
app.include_router(ask.router)


@app.get("/health")
def health():
    """Liveness check used by Docker and by tests."""
    return {"status": "ok"}


@app.get("/")
def root():
    return {
        "name": "UCB Technology API",
        "docs": "/docs",
        "health": "/health",
        "endpoints": [
            "GET /patients",
            "GET /lab-reports",
            "GET /prescriptions",
            "POST /ask",
        ],
    }
