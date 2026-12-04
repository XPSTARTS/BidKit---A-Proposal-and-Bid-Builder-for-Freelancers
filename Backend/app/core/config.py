from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "BidKit API"
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "http://localhost:5173"

    DATABASE_URL: str = "postgresql+psycopg://bidkit_user:bidkit_pass@localhost:5432/bidkit_db"

    JWT_SECRET_KEY: str = "dev-insecure-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    GOOGLE_CLIENT_ID: str = ""
    GEMINI_API_KEY: str = ""
    GEMINI_PRIMARY_MODEL: str = "gemini-3.5-flash"
    GEMINI_FALLBACK_MODEL: str = "gemini-3.5-flash-lite"

    ADMIN_NAME: str = "Abdul Moid (Owner)"
    ADMIN_EMAIL: str = "owner@bidkit.com"
    ADMIN_PASSWORD: str = "Admin@BidKit2026!"

    GOOGLE_CLIENT_ID: str = ""
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_REDIRECT_URI: str = "http://localhost:5173/auth/github/callback"
    
    # Tier Rate Limits
    FREE_HOURLY_LIMIT: int = 4
    FREE_DAILY_LIMIT: int = 15
    PREMIUM_HOURLY_LIMIT: int = 20
    PREMIUM_DAILY_LIMIT: int = 150

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()