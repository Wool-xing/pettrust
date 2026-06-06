from datetime import datetime, timezone, timedelta

import bcrypt
import jwt
import redis.asyncio as aioredis

from app.config import settings

TOKEN_BLACKLIST_PREFIX = "blacklist:"

_redis: aioredis.Redis | None = None
_redis_unavailable: bool = False
_blacklist_fallback: set[str] = set()  # in-memory fallback when Redis unavailable


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            settings.redis_url,
            password=settings.redis_password or None,
            decode_responses=True,
            socket_connect_timeout=1,
        )
    return _redis


def _token_remaining_seconds(token: str) -> int:
    """Extract exp claim from JWT and return remaining seconds (min 1)."""
    try:
        payload = jwt.decode(
            token, settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_exp": False},
        )
        exp = payload.get("exp", 0)
        remaining = int(exp - datetime.now(timezone.utc).timestamp())
        return max(1, remaining)
    except jwt.PyJWTError:
        return 1


async def add_to_blacklist(token: str, expires_in: int) -> None:
    global _redis_unavailable
    if not token:
        return
    _blacklist_fallback.add(token)
    if _redis_unavailable:
        return
    try:
        r = await get_redis()
        await r.setex(f"{TOKEN_BLACKLIST_PREFIX}{token}", expires_in, "1")
    except Exception:
        _redis_unavailable = True


async def is_blacklisted(token: str) -> bool:
    global _redis_unavailable
    if token in _blacklist_fallback:
        return True
    if _redis_unavailable:
        return False
    try:
        r = await get_redis()
        return await r.exists(f"{TOKEN_BLACKLIST_PREFIX}{token}") > 0
    except Exception:
        _redis_unavailable = True
        return False


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(user_id: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode(
        {"sub": user_id, "exp": expire, "type": "access"},
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(user_id: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    return jwt.encode(
        {"sub": user_id, "exp": expire, "type": "refresh"},
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        if payload.get("type") != "access":
            return None
        return payload.get("sub")
    except jwt.PyJWTError:
        return None


async def decode_refresh_token(token: str) -> str | None:
    if await is_blacklisted(token):
        return None
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        if payload.get("type") != "refresh":
            return None
        return payload.get("sub")
    except jwt.PyJWTError:
        return None
