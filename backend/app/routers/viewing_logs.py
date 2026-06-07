from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import ViewingLog, Show, Production, Casting, Actor
from ..schemas import ViewingLogCreate, ViewingLogResponse
from typing import List

router = APIRouter(prefix="/viewing-logs", tags=["viewing-logs"])

# 관람 기록 추가
@router.post("/", response_model=ViewingLogResponse)
def create_viewing_log(data: ViewingLogCreate, db: Session = Depends(get_db)):
    show = db.query(Show).filter(Show.id == data.show_id).first()
    if not show:
        raise HTTPException(status_code=404, detail="해당 회차를 찾을 수 없습니다")

    log = ViewingLog(**data.model_dump())
    db.add(log)
    db.commit()
    db.refresh(log)
    return log

# 전체 관람 이력 조회 (캐스트 정보 포함)
@router.get("/")
def list_viewing_logs(db: Session = Depends(get_db)):
    logs = (
        db.query(ViewingLog, Show, Production)
        .join(Show, ViewingLog.show_id == Show.id)
        .join(Production, Show.production_id == Production.id)
        .order_by(ViewingLog.viewed_at.desc())
        .all()
    )

    result = []
    for log, show, production in logs:
        # 해당 회차 캐스트 조회
        cast = (
            db.query(Casting, Actor)
            .join(Actor, Casting.actor_id == Actor.id)
            .filter(Casting.show_id == show.id)
            .all()
        )
        cast_summary = ", ".join(
            f"{a.name}({c.role})" for c, a in cast
        )

        result.append({
            "log_id": log.id,
            "viewed_at": str(log.viewed_at),
            "production": production.title,
            "venue": production.venue,
            "show_date": str(show.show_date),
            "show_time": str(show.show_time)[:5],
            "cast": cast_summary,
            "rating": log.rating,
            "memo": log.memo,
        })

    return result

# 관람 기록 삭제
@router.delete("/{log_id}")
def delete_viewing_log(log_id: int, db: Session = Depends(get_db)):
    log = db.query(ViewingLog).filter(ViewingLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="관람 기록을 찾을 수 없습니다")
    db.delete(log)
    db.commit()
    return {"message": "삭제 완료"}