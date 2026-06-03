from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "ArrowMapper"
    app_version: str = "1.0.0"
    debug: bool = False

    # API
    api_v1_prefix: str = "/api/v1"

    server_host: str = "0.0.0.0"
    server_port: int = 8000
    environment: str = "development"

    cors_origins: str | List[str] = ["http://localhost:5000", "http://localhost:8080"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors(cls, v):
        if v is None:
            return []

        if isinstance(v, str):
            # handle JSON string OR comma-separated string
            v = v.strip()

            # JSON format
            if v.startswith("["):
                import json
                return json.loads(v)

            # CSV format
            return [x.strip() for x in v.split(",") if x.strip()]

        return v

    # Database
    database_url: str = "postgresql://arrow_mapper_user:arrow_mapper_pass@postgres:5432/arrow_mapper_db"
    database_pool_size: int = 5
    database_max_overflow: int = 10
    database_pool_timeout: int = 30
    database_echo: bool = False

    # Authentication
    secret_key: str = "your-secret-key-change-in-production"
    access_token_expire_minutes: int = 480
    refresh_token_expire_days: int = 7
    algorithm: str = "HS256"
    bcrypt_rounds: int = 12
    ontology_version: str = "1.0"

    # Rate Limiting
    rate_limit_enabled: bool = True

    # GraphDB
    graphdb_url: str = "http://graphdb:7200"
    graphdb_repository: str = "arrow_mapper"
    ido_repository: str = "ido"
    pca_rdl_repository: str = "pca_rdl"
    graphdb_timeout: int = 30

    # File Storage
    ontology_files_dir: str = "/app/storage/ontology_files"

    # Redis
    redis_url: str = "redis://redis:6379"

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"

    def __getattr__(self, name: str):
        if name.isupper():
            lowercase_name = name.lower()
            if lowercase_name in self.__fields__:
                return getattr(self, lowercase_name)
        raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra='allow',
    )


settings = Settings()