"""환경변수 및 설정 관리"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """애플리케이션 설정"""
    # Supabase 설정
    supabase_url: str
    supabase_publishable_key: str
    supabase_secret_key: str
    supabase_jwt_secret: str

    # 세션 및 쿠키 설정
    session_secret: str = "default-session-secret"
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    # 앱 설정
    app_name: str = "AIZEVA"
    debug: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """설정 인스턴스 반환 (캐싱)"""
    return Settings()
