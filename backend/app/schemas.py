from pydantic import BaseModel
from datetime import date, time
from typing import Optional, List

# --- Production ---
class ProductionBase(BaseModel):
    title: str
    category: Optional[str] = None
    venue: Optional[str] = None
    run_start: Optional[date] = None
    run_end: Optional[date] = None
    synopsis: Optional[str] = None

class ProductionCreate(ProductionBase):
    pass

class ProductionResponse(ProductionBase):
    id: int
    class Config:
        from_attributes = True

# --- Actor ---
class ActorBase(BaseModel):
    name: str
    profile_url: Optional[str] = None

class ActorCreate(ActorBase):
    pass

class ActorResponse(ActorBase):
    id: int
    class Config:
        from_attributes = True

# --- Show ---
class ShowBase(BaseModel):
    production_id: int
    show_date: date
    show_time: time
    is_cancelled: Optional[bool] = False
    notice: Optional[str] = None

class ShowCreate(ShowBase):
    pass

class ShowResponse(ShowBase):
    id: int
    class Config:
        from_attributes = True

# --- Casting ---
class CastingBase(BaseModel):
    show_id: int
    actor_id: int
    role: str

class CastingCreate(CastingBase):
    pass

class CastingResponse(CastingBase):
    id: int
    class Config:
        from_attributes = True

# --- ViewingLog ---
class ViewingLogBase(BaseModel):
    show_id: int
    rating: Optional[int] = None
    memo: Optional[str] = None
    viewed_at: date

class TagInput(BaseModel):
    category: str
    value: str
    source: str = "official"  # official / user

class ViewingLogCreate(BaseModel):
    show_id: Optional[int] = None        # nullable
    production_id: Optional[int] = None  # 추가
    status: Optional[str] = "watched"    # 추가
    rating: Optional[int] = None
    memo: Optional[str] = None
    viewed_at: date
    tags: Optional[List[TagInput]] = []

class ViewingLogUpdate(BaseModel):       # 수정용 스키마 추가
    status: Optional[str] = None
    rating: Optional[int] = None
    memo: Optional[str] = None
    viewed_at: Optional[date] = None
    tags: Optional[List[TagInput]] = []

class ViewingLogResponse(ViewingLogBase):
    id: int
    class Config:
        from_attributes = True