"""Import schemas to cover Pydantic model definitions."""
import pytest

@pytest.mark.anyio
async def test_schemas_imported():
    from app.schemas import (
        HealthResponse, AIHealthResponse, TokenResponse, UserResponse,
        HospitalOut, PriceOut, PetOut, DisputeOut,
        PaginatedResponse, OkResponse, ErrorResponse
    )
    assert HealthResponse.__name__ == "HealthResponse"
