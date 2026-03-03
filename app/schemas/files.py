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
