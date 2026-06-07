from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Production
from ..schemas import ProductionCreate, ProductionResponse
from typing import List

router = APIRouter(prefix="/productions", tags=["productions"])

@router.post("/", response_model=ProductionResponse)
def create_production(data: ProductionCreate, db: Session = Depends(get_db)):
    production = Production(**data.model_dump())
    db.add(production)
    db.commit()
    db.refresh(production)
    return production

@router.get("/", response_model=List[ProductionResponse])
def list_productions(db: Session = Depends(get_db)):
    return db.query(Production).all()

@router.get("/{production_id}", response_model=ProductionResponse)
def get_production(production_id: int, db: Session = Depends(get_db)):
    production = db.query(Production).filter(Production.id == production_id).first()
    if not production:
        raise HTTPException(status_code=404, detail="Production not found")
    return production