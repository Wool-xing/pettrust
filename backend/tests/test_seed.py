"""Test seed_demo_hospitals directly."""
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.core.database import Base
from app.api.auth import seed_demo_hospitals
from app.models import PetHospital


@pytest.fixture(scope="module")
def engine():
    return create_async_engine("sqlite+aiosqlite:///:memory:")

@pytest.fixture
async def db(engine):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.mark.anyio
async def test_seed_creates_hospitals(db):
    count = (await db.execute(select(PetHospital).limit(1))).scalars().first()
    assert count is None
    await seed_demo_hospitals(db)
    hospitals = (await db.execute(select(PetHospital))).scalars().all()
    assert len(hospitals) == 10

@pytest.mark.anyio
async def test_seed_idempotent(db):
    await seed_demo_hospitals(db)
    await seed_demo_hospitals(db)
    hospitals = (await db.execute(select(PetHospital))).scalars().all()
    assert len(hospitals) == 10
