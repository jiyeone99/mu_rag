import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from app.database import SessionLocal
from app.models import Production
from app.embedder import embed_texts
from app.vector_store import get_collection

db = SessionLocal()
collection = get_collection("production_docs")

productions = db.query(Production).all()

documents = []
metadatas = []
ids = []

for p in productions:
    # 임베딩할 텍스트: 제목 + 시놉시스 합쳐서 하나의 청크로
    text = f"제목: {p.title}\n장르: {p.category}\n공연장: {p.venue}\n내용: {p.synopsis}"

    documents.append(text)
    metadatas.append({
        "production_id": p.id,
        "title": p.title,
        "venue": p.venue or "",
        "run_start": str(p.run_start) if p.run_start else "",
        "run_end": str(p.run_end) if p.run_end else "",
        "doc_type": "synopsis",
    })
    ids.append(f"prod_{p.id}")

print(f"[index] {len(documents)}개 문서 임베딩 시작...")
embeddings = embed_texts(documents)

collection.upsert(
    documents=documents,
    embeddings=embeddings,
    metadatas=metadatas,
    ids=ids,
)

print(f"[index] ChromaDB 적재 완료: {collection.count()}개 문서")
db.close()