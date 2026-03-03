import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.files import router as files_router
from app.api.routes.health import router as health_router
from app.core.middleware import LoggingMiddleware
from app.dependencies import get_s3_client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    s3_client = get_s3_client()
    await s3_client.ensure_bucket_exists()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="S3 File Storage API",
        description="REST API for file storage using S3-compatible storage (MinIO)",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(LoggingMiddleware)
    
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(files_router, prefix="/api/v1")
    return app


app = create_app()
