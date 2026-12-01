"""RAG endpoints — "Ask your records".

POST /ask        ask a natural-language question about the stored records.
POST /ask/reindex  rebuild the search index from the current database rows
                 (run this after adding data through the CRUD endpoints).
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.rag import answer

router = APIRouter(prefix="/ask", tags=["ask"])


@router.post("", response_model=schemas.AskResponse)
def ask(payload: schemas.AskRequest, db: Session = Depends(get_db)):
    return answer.answer_question(db, payload.question, top_k=payload.top_k)


@router.post("/reindex")
def reindex(db: Session = Depends(get_db)):
    """Rebuild the vector index from the database. Returns what was indexed."""
    return answer.reindex(db)
