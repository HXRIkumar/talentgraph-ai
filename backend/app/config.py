"""Application configuration via pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ─── Database ───
    # Host-facing default for local (non-Docker) runs / alembic-from-host: the
    # compose postgres is published on host port 5434 (5432/5433 taken by other
    # projects). Inside Docker the backend uses postgres:5432 (set via compose).
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5434/smart_resume_db"

    # ─── JWT ───
    SECRET_KEY: str = "your-super-secret-jwt-key-min-32-chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # ─── OAuth ───
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    # ─── OpenAI (optional alternative provider) ───
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # ─── LLM provider (runtime) ───
    # Provider-agnostic switch; never hardcode a provider in code.
    LLM_PROVIDER: str = "gemini"          # "gemini" (default, free) | "anthropic" | "openai"

    # ─── Google Gemini ───
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash-8b"

    # ─── Anthropic (optional alternative provider) ───
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-haiku-4-5-20251001"

    # ─── Testing ───
    # When true, all external LLM calls are mocked deterministically (no key,
    # no network). Set TESTING=1 in the environment for the test suite.
    TESTING: bool = False

    # ─── File Uploads ───
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 10

    # ─── Redis ───
    # Host-facing default for local (non-Docker) runs: compose redis is published
    # on host port 6381 (6379/6380 taken by other projects). Inside Docker the
    # backend uses redis:6379 (service name, internal port; set via compose).
    REDIS_URL: str = "redis://localhost:6381"

    # ─── General ───
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "http://localhost:5173"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


settings = Settings()
