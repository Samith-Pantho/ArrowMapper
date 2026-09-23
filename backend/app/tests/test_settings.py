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

    def test_cors_origins_default_allows_all(self, monkeypatch):
        monkeypatch.delenv("CORS_ORIGINS", raising=False)
        assert Settings(_env_file=None).cors_origin_list == ["*"]

    def test_cors_origins_env_list(self, monkeypatch):
        monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5000, https://app.example.com ,")
        assert Settings().cors_origin_list == ["http://localhost:5000", "https://app.example.com"]

    def test_cors_origins_blank_falls_back_to_all(self, monkeypatch):
        monkeypatch.setenv("CORS_ORIGINS", "   ")
        assert Settings().cors_origin_list == ["*"]

    def test_jwt_algorithm_env_binds(self, monkeypatch):
        monkeypatch.setenv("JWT_ALGORITHM", "HS512")
        assert Settings(_env_file=None).algorithm == "HS512"

    def test_algorithm_legacy_env_still_binds(self, monkeypatch):
        monkeypatch.delenv("JWT_ALGORITHM", raising=False)
        monkeypatch.setenv("ALGORITHM", "HS384")
        assert Settings(_env_file=None).algorithm == "HS384"

    def test_graphdb_auth_none_when_unset(self, monkeypatch):
        monkeypatch.delenv("GRAPHDB_USERNAME", raising=False)
        monkeypatch.delenv("GRAPHDB_PASSWORD", raising=False)
        assert Settings(_env_file=None).graphdb_auth is None

    def test_graphdb_auth_none_when_only_username(self, monkeypatch):
        monkeypatch.setenv("GRAPHDB_USERNAME", "admin")
        monkeypatch.delenv("GRAPHDB_PASSWORD", raising=False)
        assert Settings(_env_file=None).graphdb_auth is None

    def test_graphdb_auth_tuple_when_both_set(self, monkeypatch):
        monkeypatch.setenv("GRAPHDB_USERNAME", "admin")
        monkeypatch.setenv("GRAPHDB_PASSWORD", "s3cret")
        assert Settings(_env_file=None).graphdb_auth == ("admin", "s3cret")
