"""Vector store — where the embedded chunks live, and how they are searched.

Primary store: Chroma (local, persistent, ``./chroma_db``). It stores each
chunk with its own embedding, so search is a nearest-neighbour lookup.

Fallback store: a plain in-memory store (NumPy cosine similarity). Used when
Chroma is not installed. It holds the same chunks and answers the same
``search`` call, so the rest of the app never needs to know which store is
behind it. The README states which store is active.

Both stores share one interface: ``add(chunks, embeddings)`` and
``search(query_embedding, k) -> list[{"text", "metadata", "score"}]``.
"""

import numpy as np

from app.config import settings


class InMemoryStore:
    """Simple cosine-similarity store kept in RAM (fallback)."""

    def __init__(self):
        self._texts: list[str] = []
        self._metadatas: list[dict] = []
        self._embeddings: np.ndarray | None = None

    def add(self, chunks: list[dict], embeddings: np.ndarray) -> None:
        self._texts = [c["text"] for c in chunks]
        self._metadatas = [c["metadata"] for c in chunks]
        self._embeddings = np.asarray(embeddings, dtype=np.float32)

    def search(self, query_embedding: np.ndarray, k: int = 5) -> list[dict]:
        if self._embeddings is None or len(self._texts) == 0:
            return []
        query = np.asarray(query_embedding, dtype=np.float32)
        scores = self._embeddings @ query  # embeddings are normalised
        order = np.argsort(-scores)[:k]
        return [
            {
                "text": self._texts[i],
                "metadata": self._metadatas[i],
                "score": float(scores[i]),
            }
            for i in order
        ]

    def count(self) -> int:
        return len(self._texts)

    def clear(self) -> None:
        self._texts, self._metadatas, self._embeddings = [], [], None


class ChromaStore:
    """Persistent local Chroma collection (primary store)."""

    def __init__(self, path: str):
        import chromadb

        self._client = chromadb.PersistentClient(path=path)
        self._collection = self._client.get_or_create_collection(
            name="ucb_records", metadata={"hnsw:space": "cosine"}
        )

    def add(self, chunks: list[dict], embeddings: np.ndarray) -> None:
        # Replace the whole index so re-indexing never duplicates chunks.
        try:
            self._client.delete_collection("ucb_records")
        except Exception:
            pass
        self._collection = self._client.get_or_create_collection(
            name="ucb_records", metadata={"hnsw:space": "cosine"}
        )
        self._collection.add(
            ids=[c["id"] for c in chunks],
            embeddings=[list(map(float, row)) for row in embeddings],
            documents=[c["text"] for c in chunks],
            metadatas=[c["metadata"] for c in chunks],
        )

    def search(self, query_embedding: np.ndarray, k: int = 5) -> list[dict]:
        if self.count() == 0:
            return []
        result = self._collection.query(
            query_embeddings=[list(map(float, query_embedding))],
            n_results=min(k, self.count()),
            include=["documents", "metadatas", "distances"],
        )
        out = []
        for doc, meta, dist in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        ):
            # Chroma returns cosine distance (0 = identical); convert to a
            # similarity score where 1 = identical, like the in-memory store.
            out.append({"text": doc, "metadata": meta, "score": float(1 - dist)})
        return out

    def count(self) -> int:
        return self._collection.count()

    def clear(self) -> None:
        try:
            self._client.delete_collection("ucb_records")
        except Exception:
            pass
        self._collection = self._client.get_or_create_collection(
            name="ucb_records", metadata={"hnsw:space": "cosine"}
        )


def get_store():
    """Return (store, name). Tries Chroma first, falls back to in-memory."""
    try:
        return ChromaStore(settings.CHROMA_PATH), "chroma"
    except Exception as exc:  # chromadb not installed / cannot open the folder
        print(f"[rag] Chroma unavailable ({exc}); using in-memory store.")
        return InMemoryStore(), "in-memory"


# One store per process, shared by the /ask endpoint and the reindex endpoint.
_store = None
_store_name = None


def store():
    global _store, _store_name
    if _store is None:
        _store, _store_name = get_store()
    return _store, _store_name
