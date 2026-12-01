"""Embeddings — turn text into vectors (lists of numbers) so that similar
meanings sit close together and can be found by search.

Primary embedder: sentence-transformers ``all-MiniLM-L6-v2``. It runs fully
on your own machine (no API key, no cloud call) and downloads the model
(~90 MB) the first time it is used.

Fallback embedder: if sentence-transformers is not installed (or the model
cannot be downloaded), a small deterministic hashing embedder is used
instead, so the API and the tests still work. It is honest about what it is:
keyword overlap, not real semantic meaning. The README says which embedder
is active and why.
"""

import hashlib
import re

import numpy as np

from app.config import settings

EMBED_DIM = 384  # matches all-MiniLM-L6-v2's output size

# Words so common they carry no meaning for search — ignored by the fallback
# embedder so that an unrelated question does not match on "in" or "the".
STOPWORDS = frozenset(
    """
    a an the is are was were be been being am
    what when where which who whom how why
    in on at to for of with by from as and or not no
    do does did is it its this that these those
    once day per after before
    """.split()
)


class HashEmbedder:
    """Deterministic keyword embedder (fallback, no model download).

    Each word is hashed into one of 384 buckets with a +1/-1 sign, and the
    vector is normalised. Texts that share words end up with a high cosine
    similarity; texts that share nothing score near zero. Stopwords are
    ignored. Good enough for tests and demos — not a replacement for a real
    embedding model.
    """

    dim = EMBED_DIM

    @staticmethod
    def _vector(text: str) -> np.ndarray:
        vec = np.zeros(EMBED_DIM, dtype=np.float32)
        # Binary presence: each distinct word counts once, so a word repeated
        # in one chunk (e.g. a name in an email address) cannot outrank a
        # chunk that matches more distinct question words.
        for word in set(re.findall(r"[a-z0-9]+", text.lower())):
            if word in STOPWORDS:
                continue
            digest = hashlib.md5(word.encode()).digest()
            index = int.from_bytes(digest[:4], "little") % EMBED_DIM
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[index] += sign
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 0 else vec

    def encode(self, texts, **kwargs):
        if isinstance(texts, str):
            texts = [texts]
        if len(texts) == 0:
            return np.zeros((0, self.dim), dtype=np.float32)
        return np.stack([self._vector(t) for t in texts])


class SentenceTransformerEmbedder:
    """Wrapper around sentence-transformers (lazy import — heavy dependency)."""

    dim = EMBED_DIM

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)

    def encode(self, texts, **kwargs):
        if isinstance(texts, str):
            texts = [texts]
        if len(texts) == 0:
            return np.zeros((0, self.dim), dtype=np.float32)
        vectors = self._model.encode(texts, normalize_embeddings=True)
        return np.asarray(vectors, dtype=np.float32)


_embedder = None  # cached, built once per process
_embedder_name = None


def get_embedder():
    """Return (embedder, name). Tries the real model first, falls back safely."""
    global _embedder, _embedder_name
    if _embedder is not None:
        return _embedder, _embedder_name
    try:
        _embedder = SentenceTransformerEmbedder(settings.EMBEDDING_MODEL)
        _embedder_name = f"sentence-transformers:{settings.EMBEDDING_MODEL}"
    except Exception as exc:  # model not installed / download failed
        print(f"[rag] sentence-transformers unavailable ({exc}); using hash embedder.")
        _embedder = HashEmbedder()
        _embedder_name = "hash-fallback"
    return _embedder, _embedder_name


def embed_texts(texts: list[str]) -> np.ndarray:
    embedder, _ = get_embedder()
    return embedder.encode(texts)


def embed_query(text: str) -> np.ndarray:
    return embed_texts([text])[0]
