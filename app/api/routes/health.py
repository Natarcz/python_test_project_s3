from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.s3_client import S3Client
from app.dependencies import get_s3_client
from app.schemas.files import HealthResponse

router = APIRouter(tags=["health"])

S3ClientDep = Annotated[S3Client, Depends(get_s3_client)]


@router.get("/health", response_model=HealthResponse)
async def health_check(s3_client: S3ClientDep) -> HealthResponse:
    result = await s3_client.health_check()
    return HealthResponse(**result)
