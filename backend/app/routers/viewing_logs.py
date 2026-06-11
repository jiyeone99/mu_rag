from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import ViewingLog, Show, Production, Casting, Actor
from ..schemas import ViewingLogCreate, ViewingLogResponse
from typing import List, Optional
from datetime import date as date_type
from ..models import ViewingLog, Show, Production, Casting, Actor, ProductionTag
from ..schemas import ViewingLogCreate, ViewingLogResponse, ViewingLogUpdate
from ..services.tag_schema import get_category, is_official, SOURCE_OFFICIAL, SOURCE_USER

router = APIRouter(prefix="/viewing-logs", tags=["viewing-logs"])

# 관람 기록 추가
@router.post("/", response_model=ViewingLogResponse)
def create_viewing_log(data: ViewingLogCreate, db: Session = Depends(get_db)):
    # show_id 또는 production_id 중 하나는 있어야 함
    if not data.show_id and not data.production_id:
        raise HTTPException(status_code=400, detail="show_id 또는 production_id가 필요합니다")

    # 날짜 기반 자동 상태 결정
    status = data.status or "watched"
    if data.viewed_at > date_type.today():
        status = "planned"
    elif data.memo:
        status = "reviewed"

    # production_id 자동 채우기
    production_id = data.production_id
    if data.show_id and not production_id:
        show = db.query(Show).filter(Show.id == data.show_id).first()
        if show:
            production_id = show.production_id

    log = ViewingLog(
        show_id=data.show_id,
        production_id=production_id,
        status=status,
        rating=data.rating,
        memo=data.memo,
        viewed_at=data.viewed_at,
    )
    db.add(log)
    db.flush()

    # 태그 저장 (기존과 동일)
    for tag in (data.tags or []):
        existing = db.query(ProductionTag).filter_by(
            production_id=production_id,
            tag_category=tag.category,
            tag_value=tag.value,
        ).first()
        if not existing:
            db.add(ProductionTag(
                production_id=production_id,
                tag_category=tag.category,
                tag_value=tag.value,
                source=tag.source,
            ))

    db.commit()
    db.refresh(log)
    return log

# 수정 엔드포인트 추가
@router.patch("/{log_id}")
def update_viewing_log(log_id: int, data: ViewingLogUpdate, db: Session = Depends(get_db)):
    log = db.query(ViewingLog).filter(ViewingLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="관람 기록을 찾을 수 없습니다")

    if data.status is not None:
        log.status = data.status
    if data.rating is not None:
        log.rating = data.rating
    if data.memo is not None:
        log.memo = data.memo
        if data.memo.strip():
            log.status = "reviewed"
    if data.viewed_at is not None:
        log.viewed_at = data.viewed_at
        if data.viewed_at > date_type.today():
            log.status = "planned"

    # 태그 업데이트
    if data.tags:
        production_id = log.production_id
        for tag in data.tags:
            existing = db.query(ProductionTag).filter_by(
                production_id=production_id,
                tag_category=tag.category,
                tag_value=tag.value,
            ).first()
            if not existing:
                db.add(ProductionTag(
                    production_id=production_id,
                    tag_category=tag.category,
                    tag_value=tag.value,
                    source=tag.source,
                ))

    db.commit()
    return {"message": "수정 완료", "status": log.status}

# 상태별 조회
@router.get("/")
def list_viewing_logs(status: Optional[str] = None, db: Session = Depends(get_db)):
    query = (
        db.query(ViewingLog, Show, Production)
        .outerjoin(Show, ViewingLog.show_id == Show.id)
        .outerjoin(Production, ViewingLog.production_id == Production.id)
        .order_by(ViewingLog.viewed_at.desc())
    )
    if status:
        query = query.filter(ViewingLog.status == status)

    logs = query.all()
    result = []
    for log, show, production in logs:
        cast = []
        if show:
            cast = (
                db.query(Casting, Actor)
                .join(Actor, Casting.actor_id == Actor.id)
                .filter(Casting.show_id == show.id)
                .all()
            )
        cast_summary = ", ".join(f"{a.name}({c.role})" for c, a in cast)

        result.append({
            "log_id": log.id,
            "show_id": show.id if show else None,
            "status": log.status,
            "viewed_at": str(log.viewed_at),
            "production": production.title if production else "",
            "production_id": log.production_id,
            "venue": production.venue if production else "",
            "show_date": str(show.show_date) if show else None,
            "show_time": str(show.show_time)[:5] if show else None,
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