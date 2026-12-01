"""Tests for the RAG endpoint (POST /ask).

These run in extractive mode (no OpenAI key in tests), so the answer is
built from the retrieved records themselves. The tests check that:
- a question about a seeded patient retrieves that patient's records,
- sources are cited with record type + id,
- an unrelated question honestly says the records do not contain it.
"""

QUESTION_ABOUT_AARAV = "What is Aarav Sharma's HbA1c result?"
QUESTION_ABOUT_MEERA = "What medicine was prescribed to Meera Patel?"
UNRELATED = "What is the weather in Paris tomorrow?"


def test_reindex_counts_chunks(seeded_client):
    response = seeded_client.post("/ask/reindex")
    assert response.status_code == 200
    body = response.json()
    # 6 patients + 15 lab reports + 9 prescriptions = 30 chunks (one per row).
    assert body["chunks_indexed"] == 30
    assert body["store"] in ("chroma", "in-memory")
    assert body["embedder"] in (
        "sentence-transformers:all-MiniLM-L6-v2",
        "hash-fallback",
    )


def test_ask_returns_grounded_sources(seeded_client):
    response = seeded_client.post(
        "/ask", json={"question": QUESTION_ABOUT_AARAV}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["question"] == QUESTION_ABOUT_AARAV
    assert body["mode"] in ("llm", "extractive")
    assert len(body["sources"]) >= 1
    # The top source must be Aarav's HbA1c lab report.
    top = body["sources"][0]
    assert top["record_type"] == "lab_report"
    assert "HbA1c" in top["text"]
    assert "6.8" in top["text"]
    assert top["score"] > 0


def test_ask_prescription_question(seeded_client):
    response = seeded_client.post(
        "/ask", json={"question": QUESTION_ABOUT_MEERA}
    )
    assert response.status_code == 200
    body = response.json()
    texts = " ".join(s["text"] for s in body["sources"])
    assert "Iron tablets" in texts or "Vitamin D3" in texts


def test_ask_unrelated_question_says_so(seeded_client):
    response = seeded_client.post("/ask", json={"question": UNRELATED})
    assert response.status_code == 200
    body = response.json()
    assert body["sources"] == []
    assert "do not contain" in body["answer"]


def test_ask_rejects_empty_question(seeded_client):
    assert seeded_client.post("/ask", json={"question": "hi"}).status_code == 422
