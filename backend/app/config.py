from pydantic_settings import BaseSettings


import secrets

class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./demo.db"
    redis_url: str = "redis://localhost:6382/0"
    secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    dashscope_api_key: str = ""
    redis_password: str = ""
    environment: str = "development"
    demo_phone: str = "13800000000"
    demo_password: str = secrets.token_urlsafe(12)

    model_config = {"env_prefix": "PETTRUST_", "env_file": ".env"}


settings = Settings()
