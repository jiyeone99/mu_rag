from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ..services.rag import ask

router = APIRouter(prefix="/rag", tags=["rag"])

class QueryRequest(BaseModel):
    query: str

@router.post("/ask")
def rag_ask(request: QueryRequest):
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="질의가 비어있습니다")
    return ask(request.query)