"""Answering — retrieve the relevant records, then answer from them only.

Pipeline (the same for both modes):
    question -> embed -> retrieve top-k chunks -> build an answer

Two answer modes, and the response always says which one was used:
* ``llm`` — an LLM (OpenAI, only when ``OPENAI_API_KEY`` is set) writes a
  short answer using ONLY the retrieved chunks, and cites them. If the
  chunks do not contain the answer, it says so instead of guessing.
* ``extractive`` — no API key, no LLM call. The answer is the most relevant
  retrieved chunks themselves, quoted verbatim and labelled as such.
  Nothing is invented: if nothing relevant is found, the answer says so.

This is what "grounded" means: every claim in the answer can be traced back
to a stored record, and the sources are returned with the answer.
"""

from app.config import settings
from app.rag import chunking, embeddings
from app.rag.store import store

MIN_SCORE = 0.20  # below this, a chunk is treated as "not relevant"


def reindex(db) -> dict:
    """Rebuild the whole vector index from the current database rows."""
    chunks = chunking.build_chunks(db)
    vector_store, store_name = store()
    if not chunks:
        vector_store.clear()
        _, embedder_name = embeddings.get_embedder()
        return {"chunks_indexed": 0, "store": store_name, "embedder": embedder_name}
    vectors = embeddings.embed_texts([c["text"] for c in chunks])
    vector_store.add(chunks, vectors)
    _, embedder_name = embeddings.get_embedder()
    return {
        "chunks_indexed": len(chunks),
        "store": store_name,
        "embedder": embedder_name,
    }


def _llm_answer(question: str, sources: list[dict]) -> str | None:
    """Ask the configured LLM, grounded on the retrieved chunks.

    Returns None when no LLM is configured or the call fails, so the caller
    can fall back to the extractive answer.
    """
    if not settings.OPENAI_API_KEY:
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None

    context = "\n\n".join(
        f"[Source {i + 1}] {s['text']}" for i, s in enumerate(sources)
    )
    prompt = (
        "You are a medical records assistant. Answer the user's question using "
        "ONLY the records below. If the records do not contain the answer, say "
        "'The records do not contain that information.' Do not invent facts, "
        "do not give medical advice, and do not diagnose. Keep the answer short "
        "and mention which source each fact came from.\n\n"
        f"Records:\n{context}\n\nQuestion: {question}"
    )
    try:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        reply = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=300,
        )
        return reply.choices[0].message.content.strip()
    except Exception as exc:  # network / key / quota problems -> fall back
        print(f"[rag] LLM call failed ({exc}); using extractive answer.")
        return None


def answer_question(db, question: str, top_k: int = 5) -> dict:
    """Answer a question from the stored records. Returns the AskResponse dict."""
    vector_store, _ = store()

    # First use after a fresh start: index whatever is in the database.
    if vector_store.count() == 0:
        reindex(db)

    query_vector = embeddings.embed_query(question)
    hits = [
        h for h in vector_store.search(query_vector, k=top_k) if h["score"] >= MIN_SCORE
    ]
    sources = [
        {
            "record_type": h["metadata"]["record_type"],
            "record_id": h["metadata"]["record_id"],
            "text": h["text"],
            "score": round(h["score"], 4),
        }
        for h in hits
    ]

    if not sources:
        return {
            "question": question,
            "answer": "The records do not contain that information.",
            "mode": "extractive",
            "sources": [],
        }

    llm_text = _llm_answer(question, sources)
    if llm_text is not None:
        return {
            "question": question,
            "answer": llm_text,
            "mode": "llm",
            "sources": sources,
        }

    # Extractive fallback: quote the best chunk, list the rest as sources.
    quoted = sources[0]["text"]
    answer = (
        "Extractive answer (no LLM configured — quoting the most relevant "
        f"record): {quoted}"
    )
    return {
        "question": question,
        "answer": answer,
        "mode": "extractive",
        "sources": sources,
    }
