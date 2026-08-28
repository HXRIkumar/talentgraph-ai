"""Application configuration via pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict

# The placeholder shipped in .env.example. It is public, so any JWT signed with
# it is forgeable; `check_secret_key` refuses to start production with it.
DEFAULT_SECRET_KEY = "your-super-secret-jwt-key-min-32-chars"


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
    DATABASE_URL: str = "postgresql+asyncpg://sra_user:sra_password@localhost:5434/smart_resume"

    # ─── JWT ───
    # Single source of truth for the signing key. Nothing may read SECRET_KEY
    # from the environment directly; a process that loads .env through pydantic
    # but not into os.environ would otherwise sign with a public string.
    SECRET_KEY: str = DEFAULT_SECRET_KEY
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

    # ─── Rate limiting ───
    # slowapi limit strings ("<count>/<period>"). Deliberately conservative:
    # login is a credential-guessing surface and upload runs the whole agent
    # pipeline, so both are cheap to abuse and expensive to serve. Counters live
    # in Redis (REDIS_URL) so they are shared across workers; if Redis is
    # unreachable the limiter degrades to per-process in-memory counters.
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_LOGIN: str = "5/minute"
    RATE_LIMIT_UPLOAD: str = "10/minute"

    # ─── Cost estimation ───
    # An assumption, not a measurement: the operator console multiplies this by
    # the analysis count to show an ESTIMATE. Token usage is not recorded, so
    # nothing here is derived from real spend. Default is roughly one short
    # gpt-4o-mini rationale call. Under TESTING the LLM is mocked and the
    # console reports exactly 0.
    LLM_COST_PER_ANALYSIS_USD: float = 0.0002

    # ─── General ───
    ENVIRONMENT: str = "development"
    FRONTEND_URL: str = "http://localhost:5173"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


settings = Settings()


def check_secret_key(config: Settings | None = None) -> None:
    """Refuse to run production with the public placeholder signing key.

    Raises:
        RuntimeError: If ENVIRONMENT is production and SECRET_KEY is the default.
    """
    config = config or settings
    if config.is_production and config.SECRET_KEY == DEFAULT_SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY is still the public default from .env.example. "
            "Generate one (e.g. `python -c \'import secrets; "
            "print(secrets.token_urlsafe(48))\'`) and set SECRET_KEY before "
            "starting in production."
        )
