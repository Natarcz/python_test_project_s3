from pydantic import BaseModel, Field


class FileInfo(BaseModel):
    key: str
    size: int
    content_type: str | None = None
    last_modified: str


class FileListResponse(BaseModel):
    files: list[FileInfo]
    count: int = Field(default=0)


class UploadResponse(BaseModel):
    key: str
    message: str = "File uploaded successfully"


class DeleteResponse(BaseModel):
    key: str
    message: str = "File deleted successfully"


class BatchDeleteRequest(BaseModel):
    keys: list[str] = Field(..., min_length=1, max_length=1000)


class BatchDeleteResponse(BaseModel):
    deleted: list[str]
    count: int


class CopyMoveRequest(BaseModel):
    source_key: str
    destination_key: str


class CopyMoveResponse(BaseModel):
    source_key: str
    destination_key: str
    message: str


class PresignedUrlRequest(BaseModel):
    key: str
    expires_in: int = Field(default=3600, ge=60, le=604800)


class PresignedUrlResponse(BaseModel):
    key: str
    url: str
    expires_in: int


class StorageStats(BaseModel):
    total_files: int
    total_size_bytes: int
    total_size_mb: float
    file_types: dict[str, int]


class HealthResponse(BaseModel):
    status: str
    bucket: str
    timestamp: str
    error: str | None = None
