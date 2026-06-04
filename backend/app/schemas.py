"""Pydantic response schemas for OpenAPI documentation."""
from datetime import datetime
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    database: str
    version: str


class AIHealthResponse(BaseModel):
    ai_available: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    phone: str | None = None
    full_name: str | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class HospitalOut(BaseModel):
    id: str
    name: str
    city: str
    district: str | None = None
    rating_avg: float
    review_count: int
    verified: bool

    model_config = {"from_attributes": True}


class PriceOut(BaseModel):
    id: str
    hospital_id: str
    procedure_name: str
    pet_species: str
    price: float
    source_type: str

    model_config = {"from_attributes": True}


class PetOut(BaseModel):
    id: str
    name: str
    species: str
    breed: str | None = None
    gender: str | None = None
    age: int | None = None
    weight_kg: float | None = None

    model_config = {"from_attributes": True}


class DisputeOut(BaseModel):
    id: str
    hospital_id: str
    procedure_name: str
    charged_amount: float
    ai_assessment: str | None = None
    status: str

    model_config = {"from_attributes": True}


class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int
    pages: int


class OkResponse(BaseModel):
    ok: bool = True


class ErrorResponse(BaseModel):
    detail: str
    type: str | None = None
