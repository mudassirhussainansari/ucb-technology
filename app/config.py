"""Application settings.

All configuration comes from environment variables (or a local ``.env`` file).
No secrets are ever hard-coded here — see ``.env.example``.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the UCB Technology API."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database: PostgreSQL in Docker, SQLite file for local runs without Postgres.
    # Example Postgres URL: postgresql+psycopg://ucb:ucb@db:5432/ucb
    DATABASE_URL: str = "sqlite:///./ucb.db"

    # Vector store directory (Chroma persistence). Ignored by the in-memory fallback.
    CHROMA_PATH: str = "./chroma_db"

    # Embedding model used by the RAG pipeline (runs locally, no API key needed).
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # Optional: when set, /ask answers with an LLM. Without it, /ask returns an
    # extractive answer built from the retrieved records (clearly labelled).
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # How many record chunks the retriever returns for each question.
    RAG_TOP_K: int = 5


settings = Settings()
