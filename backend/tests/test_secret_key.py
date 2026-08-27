"""The signing key has one source, and production refuses the public default.

`utils/security.py` used to read `os.getenv("SECRET_KEY", "fallback-secret-key-
change-in-production")`, bypassing pydantic settings entirely: a process that
loaded `.env` through pydantic but not into `os.environ` signed every JWT with a
string published in this repository.
"""

import pytest

from app.config import DEFAULT_SECRET_KEY, Settings, check_secret_key


def _settings(**overrides) -> Settings:
    """Build Settings without reading the developer's real .env."""
    base = {"ENVIRONMENT": "development", "SECRET_KEY": DEFAULT_SECRET_KEY}
    base.update(overrides)
    return Settings(_env_file=None, **base)


def test_security_module_reads_the_key_from_settings():
    from app.config import settings
    from app.utils import security

    assert security.SECRET_KEY == settings.SECRET_KEY
    assert security.ALGORITHM == settings.ALGORITHM
    assert security.ACCESS_TOKEN_EXPIRE_MINUTES == settings.ACCESS_TOKEN_EXPIRE_MINUTES


def test_production_with_default_key_raises():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        check_secret_key(_settings(ENVIRONMENT="production"))


def test_production_with_a_real_key_passes():
    check_secret_key(_settings(ENVIRONMENT="production", SECRET_KEY="a" * 48))


def test_development_with_default_key_passes():
    """Local development is allowed to use the placeholder."""
    check_secret_key(_settings(ENVIRONMENT="development"))
