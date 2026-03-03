from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_endpoint_url: str = "http://localhost:9000"
    s3_bucket_name: str = "files"


@lru_cache
def get_settings() -> Settings:
    return Settings()
