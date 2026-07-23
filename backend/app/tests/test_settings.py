import pytest

from app.infrastructure.settings import settings, Settings


class TestSettings:
    """app.infrastructure.settings.Settings"""

    def test_settings_defaults(self):
        assert settings.app_name == "ArrowMapper"
        assert settings.algorithm == "HS256"
        assert settings.ontology_version == "1.0"
        assert settings.api_v1_prefix == "/api/v1"

    def test_settings_uppercase_alias(self):
        assert settings.SECRET_KEY == settings.secret_key
        assert settings.DATABASE_URL == settings.database_url

    def test_settings_uppercase_unknown_raises(self):
        with pytest.raises(AttributeError):
            settings.NONEXISTENT

    def test_settings_env_override(self, monkeypatch):
        monkeypatch.setenv("APP_NAME", "custom-app-name")

        overridden = Settings()

        assert overridden.app_name == "custom-app-name"
