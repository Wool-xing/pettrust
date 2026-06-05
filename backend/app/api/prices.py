from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User, PriceRecord, PetHospital, DisputeCase
from app.services.price_compare import compare_hospitals, find_best_prices, rank_by_procedure_count
from app.services.advanced_pet_tools import estimate_treatment_cost, calculate_reputation

router = APIRouter(prefix="/prices", tags=["prices"])


class PriceOut(BaseModel):
    id: str
    hospital_id: str
    hospital_name: str | None = None
    procedure_name: str
    pet_species: str
    price: float
    source_type: str

    model_config = {"from_attributes": True}


class PriceSearchResult(BaseModel):
    items: list[PriceOut]
    total: int
    stats: dict | None = None
    page: int
    page_size: int


class CompareResult(BaseModel):
    procedure_name: str
    hospitals: list[dict]


@router.get("/search", response_model=PriceSearchResult)
async def search_prices(
    procedure: str | None = Query(None),
    species: str | None = Query(None),
    city: str | None = Query(None),
    hospital_id: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = select(PriceRecord, PetHospital.name.label("hospital_name")).join(PetHospital, PriceRecord.hospital_id == PetHospital.id)
    if procedure:
        safe = procedure.replace("%", r"\%").replace("_", r"\_")
        q = q.where(PriceRecord.procedure_name.ilike(f"%{safe}%"))
    if species:
        q = q.where(PriceRecord.pet_species == species)
    if city:
        q = q.where(PetHospital.city == city)
    if hospital_id:
        q = q.where(PriceRecord.hospital_id == hospital_id)

    count_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(count_q)).scalar() or 0
    rows = (await db.execute(q.order_by(PriceRecord.price.asc()).offset((page - 1) * page_size).limit(page_size))).all()

    items = []
    for pr, hname in rows:
        d = {c.name: getattr(pr, c.name) for c in pr.__table__.columns}
        d["hospital_name"] = hname
        items.append(d)

    stats = None
    if procedure and total > 0:
        safe = procedure.replace("%", r"\%").replace("_", r"\_")
        stats_q = select(
            func.min(PriceRecord.price),
            func.percentile_disc(0.5).within_group(PriceRecord.price),
            func.max(PriceRecord.price),
        ).join(PetHospital).where(PriceRecord.procedure_name.ilike(f"%{safe}%"))
        if city:
            stats_q = stats_q.where(PetHospital.city == city)
        if species:
            stats_q = stats_q.where(PriceRecord.pet_species == species)
        stats_row = (await db.execute(stats_q)).first()
        if stats_row:
            stats = {"min": stats_row[0], "median": stats_row[1], "max": stats_row[2]}

    return {"items": items, "total": total, "stats": stats, "page": page, "page_size": page_size}


@router.get("/compare", response_model=list[CompareResult])
async def compare_prices(
    ids: str = Query(..., description="Comma-separated hospital IDs"),
    procedure: str = Query(...),
    species: str = Query("猫"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    hospital_ids = ids.split(",")
    safe_proc = procedure.replace("%", r"\%").replace("_", r"\_")
    results = []
    for hid in hospital_ids:
        hospital = (await db.execute(select(PetHospital).where(PetHospital.id == hid))).scalars().first()
        if not hospital:
            continue
        prices = (await db.execute(
            select(PriceRecord).where(
                PriceRecord.hospital_id == hid,
                PriceRecord.procedure_name.ilike(f"%{safe_proc}%"),
                PriceRecord.pet_species == species,
            )
        )).scalars().all()
        if prices:
            results.append({
                "procedure_name": procedure,
                "hospitals": [{
                    "hospital_id": hid,
                    "hospital_name": hospital.name,
                    "prices": [{"price": p.price, "source_type": p.source_type} for p in prices],
                    "avg_price": round(sum(p.price for p in prices) / len(prices), 2),
                    "min_price": min(p.price for p in prices),
                }],
            })
    return results


@router.get("/ranking")
async def price_ranking(procedure: str = Query(...), species: str = Query("猫"), city: str | None = Query(None), db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Rank hospitals by price for a procedure."""
    q = select(PriceRecord, PetHospital.name.label("hospital_name")).join(PetHospital)
    if city:
        q = q.where(PetHospital.city == city)
    rows = (await db.execute(q)).all()
    prices = [{"hospital_id": pr.hospital_id, "hospital_name": hname, "price": pr.price, "procedure_name": pr.procedure_name, "pet_species": pr.pet_species, "source_type": pr.source_type} for pr, hname in rows]
    return compare_hospitals(procedure, species, prices)


@router.get("/best-prices")
async def best_prices(procedures: str = Query(...), species: str = Query("猫"), db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Find best hospital for each procedure."""
    proc_list = [p.strip() for p in procedures.split(",")]
    rows = (await db.execute(select(PriceRecord, PetHospital.name.label("hospital_name")).join(PetHospital))).all()
    prices = [{"hospital_name": hname, "price": pr.price, "procedure_name": pr.procedure_name, "pet_species": pr.pet_species} for pr, hname in rows]
    return find_best_prices(proc_list, species, prices)


@router.get("/hospital-rankings")
async def hospital_rankings(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Rank hospitals by procedure coverage."""
    rows = (await db.execute(select(PriceRecord, PetHospital.name.label("hospital_name")).join(PetHospital))).all()
    prices = [{"hospital_name": hname, "procedure_name": pr.procedure_name} for pr, hname in rows]
    return rank_by_procedure_count(prices)


@router.get("/cost-estimate")
async def cost_estimate(procedures: str = Query(...), species: str = Query("猫"), city_tier: str = Query("二线"), user: User = Depends(get_current_user)):
    """Estimate total treatment cost for a list of procedures."""
    proc_list = [p.strip() for p in procedures.split(",")]
    return estimate_treatment_cost(proc_list, species, city_tier)


@router.get("/reputation/{hospital_id}")
async def hospital_reputation(hospital_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Calculate composite reputation score for a hospital."""
    hospital = (await db.execute(select(PetHospital).where(PetHospital.id == hospital_id))).scalars().first()
    if not hospital:
        raise HTTPException(status_code=404, detail="医院未找到")

    prices = (await db.execute(select(PriceRecord).where(PriceRecord.hospital_id == hospital_id))).scalars().all()
    disputes = (await db.execute(select(DisputeCase).where(DisputeCase.hospital_id == hospital_id))).scalars().all()
    price_dicts = [{"price": p.price, "procedure_name": p.procedure_name} for p in prices]
    dispute_dicts = [{"status": d.status} for d in disputes]

    return calculate_reputation(
        {"name": hospital.name, "rating_avg": hospital.rating_avg, "review_count": hospital.review_count, "verified": hospital.verified},
        price_dicts, dispute_dicts
    )
