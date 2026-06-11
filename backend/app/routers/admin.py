from fastapi import APIRouter
from pydantic import BaseModel
from ..services.data_sync import parse_production_from_web, save_parsed_production

router = APIRouter(prefix="/admin", tags=["admin"])


class SearchRequest(BaseModel):
    query: str


class SaveRequest(BaseModel):
    data: dict


@router.post("/parse")
def parse_from_web(req: SearchRequest):
    """웹 검색 → 구조화 JSON 파싱 (미리보기용, DB 저장 안 함)"""
    return parse_production_from_web(req.query)


@router.post("/save")
def save_to_db(req: SaveRequest):
    """파싱 확인 후 DB 저장"""
    return save_parsed_production(req.data)