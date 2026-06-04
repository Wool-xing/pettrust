from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models import PetHospital, PriceRecord, DisputeCase, Pet, User

from app.api.deps import get_current_user

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


class DashboardResponse(BaseModel):
    hospital_count: int
    price_record_count: int
    my_pets: list[dict]
    my_disputes: list[dict]
    popular_procedures: list[dict]


@router.get("/", response_model=DashboardResponse)
async def dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    hospital_count = (await db.execute(select(func.count(PetHospital.id)))).scalar() or 0
    price_record_count = (await db.execute(select(func.count(PriceRecord.id)))).scalar() or 0

    my_pets_result = (await db.execute(
        select(Pet).where(Pet.owner_id == current_user.id)
    )).scalars().all()
    my_pets = [{"id": p.id, "name": p.name, "species": p.species, "breed": p.breed} for p in my_pets_result]

    my_disputes_result = (await db.execute(
        select(DisputeCase).where(DisputeCase.user_id == current_user.id).order_by(DisputeCase.created_at.desc()).limit(10)
    )).scalars().all()
    my_disputes = [{"id": d.id, "description": d.description, "procedure_name": d.procedure_name, "status": d.status, "charged_amount": d.charged_amount} for d in my_disputes_result]

    popular_q = (
        select(
            PriceRecord.procedure_name,
            func.min(PriceRecord.price).label("min_price"),
            func.max(PriceRecord.price).label("max_price"),
            func.count(PriceRecord.id).label("cnt"),
        )
        .group_by(PriceRecord.procedure_name)
        .order_by(func.count(PriceRecord.id).desc())
        .limit(10)
    )
    popular_procedures = [{"name": r[0], "min_price": r[1], "max_price": r[2]} for r in (await db.execute(popular_q)).all()]

    return DashboardResponse(
        hospital_count=hospital_count,
        price_record_count=price_record_count,
        my_pets=my_pets,
        my_disputes=my_disputes,
        popular_procedures=popular_procedures,
    )
