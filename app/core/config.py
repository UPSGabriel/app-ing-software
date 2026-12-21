from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "SGM API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    secret_key: SecretStr = SecretStr("development-only-secret-change-before-deployment-32chars")
    access_token_expire_minutes: int = 30
    admin_idle_timeout_minutes: int = 10
    database_url: str = "postgresql+psycopg://sgm:sgm_dev_password@localhost:5432/sgm_db"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    backup_dir: str = "./backups"
    print_agent_url: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
