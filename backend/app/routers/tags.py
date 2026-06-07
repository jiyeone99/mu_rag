from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from ..services.tag_extractor import extract_tags_from_review, save_tags
from ..services.tag_schema import OFFICIAL_TAGS
from ..database import SessionLocal
from ..models import ProductionTag, Production
from ..services.recommender import recommend as get_recommendations

router = APIRouter(prefix="/tags", tags=["tags"])


# 정식 태그 목록 조회 (프론트 클릭 UI용)
@router.get("/official")
def get_official_tags():
    return OFFICIAL_TAGS


# 후기 텍스트 → 태그 추출 (저장 안 함, 미리보기용)
class ExtractRequest(BaseModel):
    review_text: str

@router.post("/extract")
def extract_tags(req: ExtractRequest):
    if not req.review_text.strip():
        raise HTTPException(status_code=400, detail="후기 텍스트가 비어있습니다")
    return extract_tags_from_review(req.review_text)


# 후기 텍스트 → 태그 추출 + 저장
class ExtractAndSaveRequest(BaseModel):
    production_id: int
    review_text: str

@router.post("/extract-and-save")
def extract_and_save(req: ExtractAndSaveRequest):
    db = SessionLocal()
    try:
        prod = db.query(Production).filter(
            Production.id == req.production_id
        ).first()
        if not prod:
            raise HTTPException(status_code=404, detail="작품을 찾을 수 없습니다")
    finally:
        db.close()

    tags = extract_tags_from_review(req.review_text)
    saved = save_tags(req.production_id, tags)
    return {"extracted": tags, "saved": saved}


# 작품별 태그 조회
@router.get("/production/{production_id}")
def get_production_tags(production_id: int, source: Optional[str] = None):
    db = SessionLocal()
    try:
        query = db.query(ProductionTag).filter(
            ProductionTag.production_id == production_id
        )
        if source:
            query = query.filter(ProductionTag.source == source)

        tags = query.all()
        return [
            {
                "id": t.id,
                "category": t.tag_category,
                "value": t.tag_value,
                "source": t.source,
            }
            for t in tags
        ]
    finally:
        db.close()


# 제안 태그 목록 조회 (승격 검토용)
@router.get("/suggested")
def get_suggested_tags():
    db = SessionLocal()
    try:
        tags = db.query(ProductionTag).filter(
            ProductionTag.source == "suggested"
        ).all()

        # 태그값별로 몇 개 작품에 붙었는지 집계
        from collections import Counter
        counter = Counter(t.tag_value for t in tags)

        return [
            {
                "value": value,
                "category": next(
                    t.tag_category for t in tags if t.tag_value == value
                ),
                "count": count,
            }
            for value, count in counter.most_common()
        ]
    finally:
        db.close()


# 제안 태그 → 정식 태그 승격
class PromoteRequest(BaseModel):
    tag_value: str
    category: str

@router.post("/promote")
def promote_tag(req: PromoteRequest):
    """
    suggested 태그를 official로 승격.
    tag_schema.py의 OFFICIAL_TAGS는 수동으로 추가해야 하고,
    DB의 기존 레코드 source만 업데이트.
    """
    db = SessionLocal()
    try:
        updated = db.query(ProductionTag).filter(
            ProductionTag.tag_value == req.tag_value,
            ProductionTag.source == "suggested",
        ).all()

        if not updated:
            raise HTTPException(
                status_code=404,
                detail="해당 제안 태그를 찾을 수 없습니다"
            )

        for tag in updated:
            tag.source = "official"
            tag.tag_category = req.category

        db.commit()
        return {"promoted": req.tag_value, "count": len(updated)}
    finally:
        db.close()

@router.get("/recommend")
def recommend_productions(top_n: int = 3):
    return get_recommendations(top_n=top_n)