from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import Response

from app.core.s3_client import S3Client
from app.dependencies import get_s3_client
from app.schemas.files import (
    DeleteResponse,
    FileInfo,
    FileListResponse,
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
