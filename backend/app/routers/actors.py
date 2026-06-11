from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_
from ..database import get_db
from ..models import Actor, Casting, Show, Production
from ..schemas import ActorCreate, ActorResponse
from typing import List, Optional
from datetime import date

router = APIRouter(prefix="/actors", tags=["actors"])

@router.post("/", response_model=ActorResponse)
def create_actor(data: ActorCreate, db: Session = Depends(get_db)):
    actor = Actor(**data.model_dump())
    db.add(actor)
    db.commit()
    db.refresh(actor)
    return actor

@router.get("/", response_model=List[ActorResponse])
def list_actors(db: Session = Depends(get_db)):
    return db.query(Actor).all()

# 배우 이름으로 검색
@router.get("/search")
def search_actor(name: str = Query(...), db: Session = Depends(get_db)):
    actors = db.query(Actor).filter(Actor.name.contains(name)).all()
    if not actors:
        raise HTTPException(status_code=404, detail="배우를 찾을 수 없습니다")
    return actors

# 배우 스케줄 조회 (날짜 범위 필터 포함)
@router.get("/{actor_id}/schedule")
def get_actor_schedule(
    actor_id: int,
    start_date: Optional[date] = Query(None, description="조회 시작일 (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="조회 종료일 (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    actor = db.query(Actor).filter(Actor.id == actor_id).first()
    if not actor:
        raise HTTPException(status_code=404, detail="배우를 찾을 수 없습니다")

    query = (
        db.query(Casting, Show, Production)
        .join(Show, Casting.show_id == Show.id)
        .join(Production, Show.production_id == Production.id)
        .filter(Casting.actor_id == actor_id)
        .filter(Show.is_cancelled == False)
    )

    if start_date:
        query = query.filter(Show.show_date >= start_date)
    if end_date:
        query = query.filter(Show.show_date <= end_date)

    results = query.order_by(Show.show_date, Show.show_time).all()

    return {
        "actor": actor.name,
        "schedule": [
            {
                "date": str(show.show_date),
                "time": str(show.show_time)[:5],  # "14:00:00" → "14:00"
                "production": production.title,
                "venue": production.venue,
                "role": casting.role,
            }
            for casting, show, production in results
        ]
    }

# 배우 목록 조회
@router.get("/by-production/{production_id}")
def get_actors_by_production(production_id: int, db: Session = Depends(get_db)):
    """특정 공연에 등록된 배우 목록 조회 (캐스팅 기록 기반)"""
    from ..models import Casting, Show
    
    actors = (
        db.query(Actor)
        .join(Casting, Casting.actor_id == Actor.id)
        .join(Show, Casting.show_id == Show.id)
        .filter(Show.production_id == production_id)
        .distinct()
        .all()
    )
    
    # 캐스팅이 없으면 (직접 등록된 배우) actors 테이블에서 전체 조회
    # → 이 경우는 없으니 그냥 반환
    return [{"id": a.id, "name": a.name} for a in actors]