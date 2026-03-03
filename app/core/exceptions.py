from fastapi import HTTPException, status


class FileNotFoundError(HTTPException):
    def __init__(self, key: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File '{key}' not found",
        )


class StorageError(HTTPException):
    def __init__(self, message: str):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Storage error: {message}",
        )
