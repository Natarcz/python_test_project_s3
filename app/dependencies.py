from functools import lru_cache

from app.config import get_settings
from app.core.s3_client import S3Client


@lru_cache
def get_s3_client() -> S3Client:
    settings = get_settings()
    return S3Client(
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        endpoint_url=settings.s3_endpoint_url,
        bucket_name=settings.s3_bucket_name,
    )
