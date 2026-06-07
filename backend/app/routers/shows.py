from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Show, Casting, Actor, Production
from ..schemas import ShowCreate, ShowResponse, CastingCreate, CastingResponse
from typing import List, Optional

router = APIRouter(prefix="/shows", tags=["shows"])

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