from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models import User, DisputeCase

router = APIRouter(prefix="/disputes", tags=["disputes"])


class DisputeOut(BaseModel):
    id: str
    user_id: str
    hospital_id: str
    pet_id: str | None = None
    procedure_name: str
    charged_amount: float
    description: str | None = None
    ai_assessment: str | None = None
    vet_review: str | None = None
    status: str

    model_config = {"from_attributes": True}


class DisputeCreate(BaseModel):
    hospital_id: str
    pet_id: str | None = None
    procedure_name: str
    charged_amount: float
    description: str = ""
    model_config = {"extra": "forbid"}


class DisputeList(BaseModel):
    items: list[DisputeOut]
    total: int
    page: int
    page_size: int


@router.get("/", response_model=DisputeList)
async def list_disputes(
    user: User = Depends(get_current_user),
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
):
    q = select(DisputeCase).where(DisputeCase.user_id == user.id)
    count_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(count_q)).scalar() or 0
    items = (await db.execute(q.order_by(DisputeCase.created_at.desc()).offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/", response_model=DisputeOut, status_code=201)
async def create_dispute(
    data: DisputeCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    dispute = DisputeCase(
        user_id=user.id,
        hospital_id=data.hospital_id,
        pet_id=data.pet_id,
        procedure_name=data.procedure_name,
        charged_amount=data.charged_amount,
        description=data.description,
        status="pending",
    )
    db.add(dispute)
    await db.flush()

    # Generate AI assessment (rule-based fallback)
    assessment = await generate_dispute_assessment(data.procedure_name, data.charged_amount)
    dispute.ai_assessment = assessment
    await db.commit()
    await db.refresh(dispute)
    return dispute


@router.get("/{dispute_id}", response_model=DisputeOut)
async def get_dispute(dispute_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    dispute = (await db.execute(select(DisputeCase).where(DisputeCase.id == dispute_id, DisputeCase.user_id == user.id))).scalars().first()
    if not dispute:
        raise HTTPException(status_code=404, detail="争议未找到")
    return dispute


async def generate_dispute_assessment(procedure_name: str, charged_amount: float) -> str:
    """Rule-based dispute assessment. Falls back to AI when DASHSCOPE_API_KEY is set."""
    import os
    api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("PETTRUST_DASHSCOPE_API_KEY")
    if api_key:
        try:
            from app.services.dispute_ai import assess_dispute
            return await assess_dispute(procedure_name, charged_amount)
        except Exception:
            pass

    # Rule-based fallback
    benchmarks = {
        "常规体检": (200, 500),
        "疫苗": (120, 300),
        "血液生化": (300, 800),
        "X光": (150, 400),
        "B超": (260, 600),
        "洁牙": (400, 1200),
        "绝育手术": (350, 1500),
        "驱虫": (50, 200),
    }
    for keyword, (lo, hi) in benchmarks.items():
        if keyword in procedure_name:
            if charged_amount > hi * 1.5:
                return f"⚠️ 收费¥{charged_amount}显著高于市场参考价¥{lo}-¥{hi}，溢价超过50%。建议向医院索要明细、向当地畜牧兽医局投诉或通过平台联系第三方兽医鉴定。"
            elif charged_amount > hi:
                return f"⚡ 收费¥{charged_amount}略高于市场参考价¥{lo}-¥{hi}。溢价在合理波动范围内，但建议对比同城其他医院同类项目价格。"
            elif charged_amount < lo:
                return f"✅ 收费¥{charged_amount}低于市场参考价¥{lo}-¥{hi}。价格合理，建议确认服务是否完整。"
            else:
                return f"✅ 收费¥{charged_amount}在市场参考价¥{lo}-¥{hi}范围内，属于正常收费。"

    return f"📋 未找到「{procedure_name}」的市场参考数据，建议提交更多信息（发票、诊断报告等）以获取更精准的鉴定。平台将持续更新价格数据库。"
