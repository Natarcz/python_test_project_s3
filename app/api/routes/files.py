from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import Response

from app.core.s3_client import S3Client
from app.dependencies import get_s3_client
from app.schemas.files import (
    BatchDeleteRequest,
    BatchDeleteResponse,
    CopyMoveRequest,
    CopyMoveResponse,
    DeleteResponse,
    FileInfo,
    FileListResponse,
    PresignedUrlResponse,
    StorageStats,
    UploadResponse,
)

router = APIRouter(prefix="/files", tags=["files"])

S3ClientDep = Annotated[S3Client, Depends(get_s3_client)]


@router.get("", response_model=FileListResponse)
async def list_files(
    s3_client: S3ClientDep,
    prefix: str = "",
) -> FileListResponse:
    files = await s3_client.list_files(prefix=prefix)
    return FileListResponse(
        files=[FileInfo(**f) for f in files],
        count=len(files),
    )


@router.get("/search", response_model=FileListResponse)
async def search_files(
    s3_client: S3ClientDep,
    prefix: str = "",
    extension: str | None = None,
    min_size: int | None = None,
    max_size: int | None = None,
) -> FileListResponse:
    files = await s3_client.search_files(
        prefix=prefix,
        extension=extension,
        min_size=min_size,
        max_size=max_size,
    )
    return FileListResponse(
        files=[FileInfo(**f) for f in files],
        count=len(files),
    )


@router.get("/stats", response_model=StorageStats)
async def get_storage_stats(
    s3_client: S3ClientDep,
) -> StorageStats:
    stats = await s3_client.get_storage_stats()
    return StorageStats(**stats)


@router.get("/{file_key:path}", response_model=FileInfo)
async def get_file_info(
    file_key: str,
    s3_client: S3ClientDep,
) -> FileInfo:
    info = await s3_client.get_file_info(file_key)
    if not info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File '{file_key}' not found",
        )
    return FileInfo(**info)


@router.get("/{file_key:path}/download")
async def download_file(
    file_key: str,
    s3_client: S3ClientDep,
) -> Response:
    if not await s3_client.file_exists(file_key):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File '{file_key}' not found",
        )
    
    content = await s3_client.download_file(file_key)
    info = await s3_client.get_file_info(file_key)
    content_type = info.get("content_type", "application/octet-stream") if info else "application/octet-stream"
    
    return Response(
        content=content,
        media_type=content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{file_key.split("/")[-1]}"'
        },
    )


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    s3_client: S3ClientDep,
    file: UploadFile = File(...),
    path: str = "",
) -> UploadResponse:
    object_name = f"{path}/{file.filename}" if path else file.filename
    object_name = object_name.lstrip("/")
    
    await s3_client.upload_file(
        file_data=file.file,
        object_name=object_name,
        content_type=file.content_type or "application/octet-stream",
    )
    
    return UploadResponse(key=object_name)


@router.delete("/{file_key:path}", response_model=DeleteResponse)
async def delete_file(
    file_key: str,
    s3_client: S3ClientDep,
) -> DeleteResponse:
    if not await s3_client.file_exists(file_key):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File '{file_key}' not found",
        )
    
    await s3_client.delete_file(file_key)
    return DeleteResponse(key=file_key)


@router.post("/batch-delete", response_model=BatchDeleteResponse)
async def batch_delete_files(
    request: BatchDeleteRequest,
    s3_client: S3ClientDep,
) -> BatchDeleteResponse:
    deleted = await s3_client.delete_files(request.keys)
    return BatchDeleteResponse(deleted=deleted, count=len(deleted))


@router.post("/copy", response_model=CopyMoveResponse)
async def copy_file(
    request: CopyMoveRequest,
    s3_client: S3ClientDep,
) -> CopyMoveResponse:
    if not await s3_client.file_exists(request.source_key):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source file '{request.source_key}' not found",
        )
    
    await s3_client.copy_file(request.source_key, request.destination_key)
    return CopyMoveResponse(
        source_key=request.source_key,
        destination_key=request.destination_key,
        message="File copied successfully",
    )


@router.post("/move", response_model=CopyMoveResponse)
async def move_file(
    request: CopyMoveRequest,
    s3_client: S3ClientDep,
) -> CopyMoveResponse:
    if not await s3_client.file_exists(request.source_key):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source file '{request.source_key}' not found",
        )
    
    await s3_client.move_file(request.source_key, request.destination_key)
    return CopyMoveResponse(
        source_key=request.source_key,
        destination_key=request.destination_key,
        message="File moved successfully",
    )


@router.post("/presigned-url", response_model=PresignedUrlResponse)
async def generate_presigned_url(
    s3_client: S3ClientDep,
    key: str,
    expires_in: int = 3600,
) -> PresignedUrlResponse:
    if not await s3_client.file_exists(key):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File '{key}' not found",
        )
    
    url = await s3_client.generate_presigned_url(key, expires_in)
    return PresignedUrlResponse(key=key, url=url, expires_in=expires_in)
