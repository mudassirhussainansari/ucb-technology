"""Test setup: a fresh SQLite database per test, and a TestClient.

Environment variables are set BEFORE importing the app, so tests never touch
the real database file (``ucb.db``) or the real Chroma folder (``chroma_db``).

The RAG tests run in extractive mode (no LLM key) and use whatever embedder
is available — the real sentence-transformers model when installed, the
hash fallback otherwise — so the suite stays green either way.
"""

import os
import tempfile

# --- isolate tests from the real app data (must come before app imports) ---
_TEST_DIR = tempfile.mkdtemp(prefix="ucb_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DIR}/test.db"
os.environ["CHROMA_PATH"] = os.path.join(_TEST_DIR, "chroma_db")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers the models)
from app.database import Base, get_db
from app.main import app
from app.seed import load_seed

# One shared in-memory database for the whole test session.
TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)


@pytest.fixture(scope="session", autouse=True)
def _create_tables():
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture()
def db():
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(autouse=True)
def _clean_tables(db):
    """Wipe all rows after every test so tests never see each other's data."""
    yield
    db.query(models.Prescription).delete()
    db.query(models.LabReport).delete()
    db.query(models.Patient).delete()
    db.commit()


@pytest.fixture()
def seeded_db(db):
    """Database with the synthetic sample data loaded."""
    load_seed(db)
    yield db
    # Clean up so the next test starts empty.
    db.query(models.Prescription).delete()
    db.query(models.LabReport).delete()
    db.query(models.Patient).delete()
    db.commit()


def _override_get_db():
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client():
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def seeded_client(seeded_db):
    """TestClient whose database already has the sample data."""
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
