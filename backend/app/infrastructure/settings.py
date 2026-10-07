from typing import Optional

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict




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

    # Database
    database_url: str = "postgresql://arrow_mapper_user:arrow_mapper_pass@postgres:5432/arrow_mapper_db"
    database_pool_size: int = 20
    database_max_overflow: int = 30
    database_pool_timeout: int = 30
    database_echo: bool = False

    # Authentication
    secret_key: str = "your-secret-key-change-in-production"
    access_token_expire_minutes: int = 5
    refresh_token_expire_days: int = 7
    # Bound to JWT_ALGORITHM (as in .env.example / docker-compose); ALGORITHM is
    # still accepted for backwards compatibility.
    algorithm: str = Field("HS256", validation_alias=AliasChoices("JWT_ALGORITHM", "ALGORITHM"))
    bcrypt_rounds: int = 12
    ontology_version: str = "1.0"

    # GraphDB
    graphdb_url: str = "http://graphdb:7200"
    pca_rdl_repository: str = "pca_rdl"
    graphdb_timeout: int = 30
    # Uploads and class-mapping deletes make the repository's reasoner process what they change,
    # so they can run far longer than a lookup. Queries keep graphdb_timeout.
    graphdb_load_timeout: int = 300
    # Sent as HTTP Basic auth on every GraphDB request when both are set.
    # Leave unset for a GraphDB instance running with security disabled.
    graphdb_username: Optional[str] = None
    graphdb_password: Optional[str] = None
    # Where the core PCA RDL seed files (PLM Core/Equipment/Process/Uom.ttl) are
    # mounted for graphdb_bootstrap.provision_graphdb() to auto-load on an empty
    # GraphDB. Bind-mounted from repo-root "IDO-PCA RDL/" in docker-compose.yml.
    ontology_seed_dir: str = "/app/ontology-seed"

    @property
    def graphdb_auth(self) -> Optional[tuple[str, str]]:
        """(username, password) for httpx, or None when either is blank."""
        if self.graphdb_username and self.graphdb_password:
            return (self.graphdb_username, self.graphdb_password)
        return None

    # File Storage
    ontology_files_dir: str = "/app/storage/ontology_files"

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 5
    rate_limit_window_seconds: int = 900

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"

    # CORS — comma-separated list of allowed origins, or "*" for any origin.
    cors_origins: str = "*"

    @property
    def cors_origin_list(self) -> list[str]:
        """CORS_ORIGINS split into a list for CORSMiddleware. Blank entries
        are dropped; an empty or "*" value allows every origin."""
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["*"]

    def __getattr__(self, name: str):
        if name.isupper():
            lowercase_name = name.lower()
            if lowercase_name in type(self).model_fields:
                return getattr(self, lowercase_name)
        raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra='allow',
    )


settings = Settings()