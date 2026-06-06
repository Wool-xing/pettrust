import sys
from pathlib import Path
from datetime import datetime, timezone
import os
import re
import logging
import secrets
from fastapi import APIRouter, HTTPException, Depends, Request, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core._shared_path import setup_shared_path
setup_shared_path()
from _shared.i18n import t

from app.config import settings
from app.core.database import get_db
from app.core.limiter import limiter
from app.core.security import decode_access_token, hash_password, verify_password, create_access_token, create_refresh_token, decode_refresh_token, add_to_blacklist, _token_remaining_seconds
import httpx
from app.models import Pet, PriceRecord, DisputeCase
from app.models import User, PetHospital, PriceRecord

router = APIRouter(prefix="/auth", tags=["auth"])

logger = logging.getLogger(__name__)

async def seed_demo_hospitals(db: AsyncSession):
    """Seed hospitals with price records at startup. Region-aware."""
    from _shared.regional.seeding import get_region_seeder
    region = os.getenv("REGION_CODE", "CN")
    await get_region_seeder(region).seed_hospitals(db)



class RefreshRequest(BaseModel):
    refresh_token: str
    model_config = {"extra": "forbid"}


@router.post("/refresh")
@limiter.limit("10/minute")
async def refresh(request: Request, req: RefreshRequest):
    user_id = await decode_refresh_token(req.refresh_token)
    if not user_id:
        raise HTTPException(status_code=401, detail=t("auth.invalid_credentials"))
    access_token = create_access_token(user_id)
    new_refresh = create_refresh_token(user_id)
    await add_to_blacklist(req.refresh_token, _token_remaining_seconds(req.refresh_token))
    return {"access_token": access_token, "refresh_token": new_refresh}


@router.post("/logout")
async def logout(request: Request):
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")
    if token:
        await add_to_blacklist(token, _token_remaining_seconds(token))
    return {"ok": True}


@router.get("/me/export")
async def export_my_data(request: Request, db: AsyncSession = Depends(get_db)):
    """GDPR: Export all user data."""
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")
    user_id = decode_access_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail=t("auth.invalid_credentials"))
    user = (await db.execute(select(User).where(User.id == user_id))).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    def row_to_dict(obj, exclude=None):
        exclude = exclude or set()
        return {c.name: str(getattr(obj, c.name)) for c in obj.__table__.columns if c.name not in exclude}

    result = {"user": row_to_dict(user, {"hashed_password", "id"})}
    pet_list = (await db.execute(select(Pet).where(Pet.owner_id == user_id))).scalars().all()
    result["pet_list"] = [row_to_dict(r) for r in pet_list]
    disputecase_list = (await db.execute(select(DisputeCase).where(DisputeCase.user_id == user_id))).scalars().all()
    result["disputecase_list"] = [row_to_dict(r) for r in disputecase_list]
    return result


@router.delete("/me")
async def delete_my_account(request: Request, db: AsyncSession = Depends(get_db)):
    """GDPR: Delete user account and all associated data."""
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")
    user_id = decode_access_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail=t("auth.invalid_credentials"))
    for row in (await db.execute(select(Pet).where(Pet.owner_id == user_id))).scalars().all():
        await db.delete(row)
    for row in (await db.execute(select(DisputeCase).where(DisputeCase.user_id == user_id))).scalars().all():
        await db.delete(row)
    user = (await db.execute(select(User).where(User.id == user_id))).scalars().first()
    if user:
        await db.delete(user)
    await db.commit()
    await add_to_blacklist(token, _token_remaining_seconds(token))
    return {"ok": True, "message": "Account and all associated data deleted"}

class CurrencyPref(BaseModel):
    preferred_currency: str


@router.get("/me/currency")
async def get_currency_options(request: Request, db: AsyncSession = Depends(get_db)):
    """Get supported currencies and user preference."""
    from app.core._shared_path import setup_shared_path
    setup_shared_path()
    from _shared.currency import get_user_currencies
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")
    user_id = decode_access_token(token)
    user_currency = "CNY"
    if user_id:
        user = (await db.execute(select(User).where(User.id == user_id))).scalars().first()
        if user and hasattr(user, "preferred_currency"):
            user_currency = user.preferred_currency or "CNY"
    return {"currencies": get_user_currencies(), "preferred": user_currency}


@router.put("/me/currency")
async def update_currency_pref(request: Request, data: CurrencyPref, db: AsyncSession = Depends(get_db)):
    """Update user preferred currency."""
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")
    user_id = decode_access_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail=t("auth.invalid_credentials"))
    user = (await db.execute(select(User).where(User.id == user_id))).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if hasattr(user, "preferred_currency"):
        user.preferred_currency = data.preferred_currency
        await db.commit()
    return {"preferred_currency": data.preferred_currency}


async def ensure_demo_user(db: AsyncSession):
    """Create admin user at startup if credentials configured via env vars."""
    if not settings.demo_phone or not settings.demo_password:
        return
    existing = (await db.execute(select(User).where(User.phone == settings.demo_phone))).scalars().first()
    if existing:
        return
    user = User(phone=settings.demo_phone, hashed_password=hash_password(settings.demo_password), full_name="铲屎官")
    db.add(user)
    await db.flush()
    await db.commit()
    await seed_demo_hospitals(db)
    await db.commit()


class RegisterRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15, pattern=r"^\+?[a-zA-Z0-9]+$")
    password: str = Field(..., min_length=8, max_length=128)
    email: str | None = Field(default=None, max_length=255)
    full_name: str = ""
    model_config = {"extra": "forbid"}

    @field_validator("password")
    @classmethod
    def password_complexity(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one letter and one digit")
        return v


class LoginRequest(BaseModel):
    phone: str = Field(..., min_length=1)
    email: str | None = Field(default=None, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    model_config = {"extra": "forbid"}

    @field_validator("phone")
    @classmethod
    def phone_validator(cls, v: str) -> str:
        if v == "admin":
            return v
        if len(v) < 10:
            raise ValueError("phone: String should have at least 10 characters")
        if not re.match(r"^\+?\d+$", v):
            raise ValueError("phone: Invalid phone format")
        return v


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    user_id: str
    phone: str



@router.post("/register", response_model=AuthResponse)
@limiter.limit("10/minute")
async def register(request: Request, req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = (await db.execute(select(User).where(User.phone == req.phone))).scalars().first()
    if existing:
        raise HTTPException(status_code=400, detail=t("auth.phone_registered"))
    user = User(phone=req.phone, hashed_password=hash_password(req.password), full_name=req.full_name, email=req.email)
    db.add(user)
    await db.flush()
    await db.commit()
    await db.refresh(user)
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    return AuthResponse(access_token=access_token, refresh_token=refresh_token, user_id=user.id, phone=user.phone)


@router.post("/login", response_model=AuthResponse)
@limiter.limit("10/minute")
async def login(request: Request, req: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.phone == req.phone))).scalars().first()
    if not user and hasattr(req, "email") and req.email:
        user = (await db.execute(select(User).where(User.email == req.email))).scalars().first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail=t("auth.phone_or_password_invalid"))
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    return AuthResponse(access_token=access_token, refresh_token=refresh_token, user_id=user.id, phone=user.phone)


# ── Google OAuth2 ────────────────────────────────────────────────

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"


def _google_config():
    cid = os.getenv("GOOGLE_CLIENT_ID", "")
    csec = os.getenv("GOOGLE_CLIENT_SECRET", "")
    if not cid or not csec:
        raise HTTPException(status_code=501, detail="Google OAuth not configured")
    return cid, csec


@router.get("/google/authorize")
async def google_authorize(request: Request):
    cid, _ = _google_config()
    redirect_uri = str(request.base_url).rstrip("/") + "/auth/google/callback"
    params = {
        "client_id": cid, "redirect_uri": redirect_uri,
        "response_type": "code", "scope": "openid email profile",
        "access_type": "offline", "prompt": "consent",
    }
    return RedirectResponse(GOOGLE_AUTH_URL + "?" + "&".join(f"{k}={v}" for k, v in params.items()))


@router.get("/google/callback")
async def google_callback(request: Request, code: str = Query(""), db: AsyncSession = Depends(get_db)):
    if not code:
        raise HTTPException(status_code=400, detail="Missing authorization code")
    cid, csec = _google_config()
    redirect_uri = str(request.base_url).rstrip("/") + "/auth/google/callback"

    async with httpx.AsyncClient() as client:
        tr = await client.post(GOOGLE_TOKEN_URL, data={
            "client_id": cid, "client_secret": csec,
            "code": code, "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        })
        if tr.status_code != 200:
            raise HTTPException(status_code=401, detail="OAuth token exchange failed")
        access_token = tr.json().get("access_token")

        ur = await client.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"})
        if ur.status_code != 200:
            raise HTTPException(status_code=401, detail="Failed to get user info")
        ui = ur.json()
        gid = ui.get("id")
        email = ui.get("email", "")
        name = ui.get("name", "")

    if not gid:
        raise HTTPException(status_code=401, detail="Invalid Google account")

    result = await db.execute(select(User).where(User.google_id == gid))
    user = result.scalars().first()
    if not user and email:
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalars().first()
        if user:
            user.google_id = gid
            user.email_verified = True
            await db.commit()
    if not user:
        user = User(phone="", email=email, google_id=gid,
                     hashed_password=hash_password(secrets.token_hex(16)),
                     full_name=name, email_verified=True)
        db.add(user)
        await db.flush()
        await seed_demo_hospitals(db)
        await db.commit()
        await db.refresh(user)

    return {
        "access_token": create_access_token(user.id),
        "refresh_token": create_refresh_token(user.id),
        "user_id": user.id, "phone": user.phone or "", "email": email,
    }


# ── Email Verification ───────────────────────────────────────────

class EmailVerifyRequest(BaseModel):
    email: str = Field(..., max_length=255)
    model_config = {"extra": "forbid"}


@router.post("/send-verification")
@limiter.limit("3/minute")
async def send_verification(request: Request, data: EmailVerifyRequest, db: AsyncSession = Depends(get_db)):
    auth_header = request.headers.get("Authorization", "")
    token_str = auth_header.replace("Bearer ", "")
    user_id = decode_access_token(token_str)
    if not user_id:
        raise HTTPException(status_code=401, detail=t("auth.invalid_credentials"))
    user = (await db.execute(select(User).where(User.id == user_id))).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    token = secrets.token_urlsafe(32)
    user.email = data.email
    user.email_verify_token = token
    await db.commit()

    smtp_host = os.getenv("SMTP_HOST", "")
    if smtp_host:
        try:
            import smtplib
            from email.mime.text import MIMEText
            verify_url = f"{os.getenv('APP_URL', 'http://localhost:5173')}/verify-email?token={token}"
            msg = MIMEText(f"Verify your email: {verify_url}\n\nToken: {token}")
            msg["Subject"] = "Verify your email"
            msg["From"] = os.getenv("SMTP_FROM", "noreply@example.com")
            msg["To"] = data.email
            with smtplib.SMTP(smtp_host, int(os.getenv("SMTP_PORT", "587"))) as s:
                s.starttls()
                s.login(os.getenv("SMTP_USER", ""), os.getenv("SMTP_PASSWORD", ""))
                s.send_message(msg)
        except Exception:
            logger.warning("Failed to send verification email to %s", data.email, exc_info=True)

    return {"ok": True, "message": "Verification email sent", "token": token}


@router.post("/verify-email")
async def verify_email(data: dict, db: AsyncSession = Depends(get_db)):
    token = data.get("token", "")
    if not token:
        raise HTTPException(status_code=400, detail="Missing token")
    user = (await db.execute(select(User).where(User.email_verify_token == token))).scalars().first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    user.email_verified = True
    user.email_verify_token = None
    await db.commit()
    return {"ok": True, "message": "Email verified"}
