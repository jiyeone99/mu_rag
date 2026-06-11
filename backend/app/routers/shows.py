from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Show, Casting, Actor, Production
from ..schemas import ShowCreate, ShowResponse, CastingCreate, CastingResponse
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter(prefix="/shows", tags=["shows"])

class CastingInput(BaseModel):
    actor_id: int
    role: Optional[str] = ""

class ManualShowCreate(BaseModel):
    production_id: int
    show_date: str
    show_time: str
    castings: List[CastingInput] = []

@router.post("/manual")
def create_manual_show(data: ManualShowCreate, db: Session = Depends(get_db)):
    from datetime import date as date_type, time as time_type

    show = Show(
        production_id=data.production_id,
        show_date=date_type.fromisoformat(data.show_date),
        show_time=time_type.fromisoformat(data.show_time),
    )
    db.add(show)
    db.flush()

    for c in data.castings:
        db.add(Casting(
            show_id=show.id,
            actor_id=c.actor_id,
            role=c.role or "",
        ))

    db.commit()
    db.refresh(show)
    return {"show_id": show.id, "show_date": data.show_date, "show_time": data.show_time}

@router.post("/", response_model=ShowResponse)
def create_show(data: ShowCreate, db: Session = Depends(get_db)):
    show = Show(**data.model_dump())
    db.add(show)
    db.commit()
    db.refresh(show)
    return show

@router.get("/", response_model=List[ShowResponse])
def list_shows(production_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(Show)
    if production_id:
        query = query.filter(Show.production_id == production_id)
    return query.order_by(Show.show_date, Show.show_time).all()

@router.get("/{show_id}/detail")
def get_show_detail(show_id: int, db: Session = Depends(get_db)):
    show = db.query(Show).filter(Show.id == show_id).first()
    if not show:
        raise HTTPException(status_code=404, detail="Show not found")
    cast = (
        db.query(Casting, Actor)
        .join(Actor, Casting.actor_id == Actor.id)
        .filter(Casting.show_id == show_id)
        .all()
    )
    cast_str = ", ".join(f"{a.name}({c.role})" for c, a in cast)
    return {
        "id": show.id,
        "show_date": str(show.show_date),
        "show_time": str(show.show_time)[:5],
        "cast": cast_str,
        "is_cancelled": show.is_cancelled,
    }

@router.post("/{show_id}/castings", response_model=CastingResponse)
def add_casting(show_id: int, data: CastingCreate, db: Session = Depends(get_db)):
    casting = Casting(**data.model_dump())
    db.add(casting)
    db.commit()
    db.refresh(casting)
    return casting

# 특정 회차의 전체 캐스팅 조회
@router.get("/{show_id}/castings")
def get_show_castings(show_id: int, db: Session = Depends(get_db)):
    show = db.query(Show).filter(Show.id == show_id).first()
    if not show:
        raise HTTPException(status_code=404, detail="Show not found")
    result = (
        db.query(Casting, Actor)
        .join(Actor, Casting.actor_id == Actor.id)
        .filter(Casting.show_id == show_id)
        .all()
    )
    return [
        {"role": c.role, "actor": a.name}
        for c, a in result
    ]

@router.get("/production/{production_id}/period")
def get_production_period(production_id: int, db: Session = Depends(get_db)):
    """공연 기간과 등록된 회차 수 반환"""
    production = db.query(Production).filter(
        Production.id == production_id
    ).first()
    if not production:
        raise HTTPException(status_code=404, detail="Production not found")

    show_count = db.query(Show).filter(
        Show.production_id == production_id
    ).count()

    return {
        "production_id": production_id,
        "title": production.title,
        "run_start": str(production.run_start) if production.run_start else None,
        "run_end": str(production.run_end) if production.run_end else None,
        "show_count": show_count,
    }

@router.post("/manual")
def create_manual_show(
    production_id: int,
    show_date: str,
    show_time: str,
    castings: list[dict],  # [{"actor_id": 1, "role": "팬텀"}]
    db: Session = Depends(get_db)
):
    """회차 직접 생성 (캐스팅 포함)"""
    from datetime import date as date_type, time as time_type

    show = Show(
        production_id=production_id,
        show_date=date_type.fromisoformat(show_date),
        show_time=time_type.fromisoformat(show_time),
    )
    db.add(show)
    db.flush()

    for c in castings:
        db.add(Casting(
            show_id=show.id,
            actor_id=c["actor_id"],
            role=c.get("role", ""),
        ))

    db.commit()
    db.refresh(show)
    return {"show_id": show.id, "show_date": show_date, "show_time": show_time}

class BulkCastingRequest(BaseModel):
    castings: list[dict]  # [{"actor_id": 1, "role": "팬텀"}]

@router.post("/{show_id}/castings/bulk")
def update_castings_bulk(show_id: int, data: BulkCastingRequest, db: Session = Depends(get_db)):
    """기존 캐스팅 전체 삭제 후 새로 저장"""
    show = db.query(Show).filter(Show.id == show_id).first()
    if not show:
        raise HTTPException(status_code=404, detail="Show not found")

    # 기존 캐스팅 삭제
    db.query(Casting).filter(Casting.show_id == show_id).delete()

    # 새 캐스팅 저장
    for c in data.castings:
        db.add(Casting(
            show_id=show_id,
            actor_id=c["actor_id"],
            role=c.get("role", ""),
        ))

    db.commit()
    return {"message": "캐스팅 업데이트 완료", "count": len(data.castings)}