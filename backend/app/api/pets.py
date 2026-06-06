from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models import User, Pet, PriceRecord, DisputeCase, PetHospital
from app.services.pet_health_tracker import build_health_timeline, get_vaccination_schedule, get_health_score
from app.services.advanced_pet_tools import estimate_treatment_cost, calculate_reputation, compare_insurance, calculate_wellness

router = APIRouter(prefix="/pets", tags=["pets"])


class PetOut(BaseModel):
    id: str
    owner_id: str
    name: str
    species: str
    breed: str | None = None
    gender: str | None = None
    age: int | None = None
    weight_kg: float | None = None
    medical_history: dict | None = None

    model_config = {"from_attributes": True}


class PetCreate(BaseModel):
    name: str
    species: str
    breed: str = ""
    gender: str = ""
    age: int | None = None
    weight_kg: float | None = None
    model_config = {"extra": "forbid"}


class PetUpdate(BaseModel):
    name: str | None = None
    breed: str | None = None
    gender: str | None = None
    age: int | None = None
    weight_kg: float | None = None
    model_config = {"extra": "forbid"}


class PetList(BaseModel):
    items: list[PetOut]
    total: int


@router.get("/", response_model=PetList)
async def list_pets(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    items = (await db.execute(select(Pet).where(Pet.owner_id == user.id).order_by(Pet.created_at.desc()))).scalars().all()
    return {"items": items, "total": len(items)}


@router.post("/", response_model=PetOut, status_code=201)
async def create_pet(data: PetCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    pet = Pet(owner_id=user.id, **data.model_dump())
    db.add(pet)
    await db.flush()
    await db.commit()
    await db.refresh(pet)
    return pet


@router.put("/{pet_id}", response_model=PetOut)
async def update_pet(pet_id: str, data: PetUpdate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    pet = (await db.execute(select(Pet).where(Pet.id == pet_id, Pet.owner_id == user.id))).scalars().first()
    if not pet:
        raise HTTPException(status_code=404, detail=t("errors.pet_not_found"))
    if data.name is not None: pet.name = data.name
    if data.breed is not None: pet.breed = data.breed
    if data.gender is not None: pet.gender = data.gender
    if data.age is not None: pet.age = data.age
    if data.weight_kg is not None: pet.weight_kg = data.weight_kg
    await db.commit()
    await db.refresh(pet)
    return pet


@router.delete("/{pet_id}")
async def delete_pet(pet_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    pet = (await db.execute(select(Pet).where(Pet.id == pet_id, Pet.owner_id == user.id))).scalars().first()
    if not pet:
        raise HTTPException(status_code=404, detail="宠物未找到")
    await db.delete(pet)
    await db.commit()
    return {"ok": True}


@router.get("/{pet_id}/timeline")
async def pet_timeline(pet_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Get pet health timeline with cost tracking, vaccination schedule, health score."""
    pet = (await db.execute(select(Pet).where(Pet.id == pet_id, Pet.owner_id == user.id))).scalars().first()
    if not pet:
        raise HTTPException(status_code=404, detail="宠物未找到")

    # Get related price records (medical visits)
    prices = (await db.execute(
        select(PriceRecord, PetHospital.name.label("hospital_name")).join(PetHospital, PriceRecord.hospital_id == PetHospital.id).order_by(PriceRecord.reported_at.desc()).limit(100)
    )).all()
    price_dicts = [{"procedure_name": pr.procedure_name, "price": pr.price, "reported_at": str(pr.reported_at), "hospital_name": hname} for pr, hname in prices]

    # Get dispute cases
    disputes = (await db.execute(
        select(DisputeCase).where(DisputeCase.pet_id == pet_id).order_by(DisputeCase.created_at.desc())
    )).scalars().all()
    dispute_dicts = [{"procedure_name": d.procedure_name, "charged_amount": d.charged_amount, "created_at": str(d.created_at), "status": d.status, "ai_assessment": d.ai_assessment} for d in disputes]

    pet_dict = {"name": pet.name, "species": pet.species, "breed": pet.breed, "age": pet.age, "weight_kg": pet.weight_kg, "medical_history": pet.medical_history}

    timeline = build_health_timeline(pet_dict, price_dicts, dispute_dicts)
    vaccinations = get_vaccination_schedule(pet_dict)
    health = get_health_score(pet_dict, timeline["events"])

    return {"pet": pet_dict, "timeline": timeline, "vaccinations": vaccinations, "health": health}


@router.get("/{pet_id}/insurance")
async def pet_insurance(pet_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Compare pet insurance plans for this pet."""
    pet = (await db.execute(select(Pet).where(Pet.id == pet_id, Pet.owner_id == user.id))).scalars().first()
    if not pet:
        raise HTTPException(status_code=404, detail="宠物未找到")

    prices = (await db.execute(select(PriceRecord).join(PetHospital))).all()
    annual_estimate = sum(pr.price for pr, _ in prices) / max(1, len(prices)) * 2 if prices else 1000

    return compare_insurance({"name": pet.name, "species": pet.species, "age": pet.age}, annual_estimate)


@router.get("/{pet_id}/wellness")
async def pet_wellness(pet_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Get pet wellness composite score."""
    pet = (await db.execute(select(Pet).where(Pet.id == pet_id, Pet.owner_id == user.id))).scalars().first()
    if not pet:
        raise HTTPException(status_code=404, detail="宠物未找到")

    visits = []
    vacs = []
    pet_dict = {"name": pet.name, "species": pet.species, "breed": pet.breed, "age": pet.age, "weight_kg": pet.weight_kg, "medical_history": pet.medical_history}

    return calculate_wellness(pet_dict, visits, vacs)
