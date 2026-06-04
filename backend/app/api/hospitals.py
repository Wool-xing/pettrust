from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User, PetHospital, PriceRecord

router = APIRouter(prefix="/hospitals", tags=["hospitals"])


class HospitalOut(BaseModel):
    id: str
    name: str
    city: str
    district: str | None = None
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    phone: str | None = None
    rating_avg: float
    review_count: int
    verified: bool

    model_config = {"from_attributes": True}


class HospitalList(BaseModel):
    items: list[HospitalOut]
    total: int
    page: int
    page_size: int
    pages: int


@router.get("/", response_model=HospitalList)
async def list_hospitals(
    city: str | None = Query(None),
    district: str | None = Query(None),
    keyword: str | None = Query(None),
    procedure: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = select(PetHospital)
    if city:
        q = q.where(PetHospital.city == city)
    if district:
        q = q.where(PetHospital.district == district)
    if keyword:
        safe = keyword.replace("%", r"\%").replace("_", r"\_")
        q = q.where(PetHospital.name.ilike(f"%{safe}%"))
    if procedure:
        safe_proc = procedure.replace("%", r"\%").replace("_", r"\_")
        sub = select(PriceRecord.hospital_id).where(PriceRecord.procedure_name.ilike(f"%{safe_proc}%")).distinct()
        q = q.where(PetHospital.id.in_(sub))

    count_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(count_q)).scalar() or 0
    items = (await db.execute(q.order_by(PetHospital.rating_avg.desc()).offset((page - 1) * page_size).limit(page_size))).scalars().all()

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, (total + page_size - 1) // page_size),
    }


@router.get("/{hospital_id}", response_model=HospitalOut)
async def get_hospital(hospital_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    hospital = (await db.execute(select(PetHospital).where(PetHospital.id == hospital_id))).scalars().first()
    if not hospital:
        raise HTTPException(status_code=404, detail="医院未找到")
    return hospital
