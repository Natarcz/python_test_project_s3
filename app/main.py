from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI

from app.api.routes.files import router as files_router
from app.dependencies import get_s3_client


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    s3_client = get_s3_client()
    await s3_client.ensure_bucket_exists()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="S3 File Storage API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.include_router(files_router, prefix="/api/v1")
    return app


app = create_app()
