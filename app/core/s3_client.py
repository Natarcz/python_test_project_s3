from contextlib import asynccontextmanager
from typing import AsyncIterator, BinaryIO
from datetime import datetime

from aiobotocore.session import get_session, AioSession
from botocore.exceptions import ClientError
from botocore.config import Config
from types_aiobotocore_s3 import S3Client as S3ClientType


class S3Client:
    def __init__(
        self,
        access_key: str,
        secret_key: str,
        endpoint_url: str,
        bucket_name: str,
    ):
        self._config = {
            "aws_access_key_id": access_key,
            "aws_secret_access_key": secret_key,
            "endpoint_url": endpoint_url,
        }
        self._bucket_name = bucket_name
        self._session = get_session()

    @asynccontextmanager
    async def _get_client(self) -> AsyncIterator[S3ClientType]:
        async with self._session.create_client("s3", **self._config) as client:
            yield client

    async def ensure_bucket_exists(self) -> None:
        async with self._get_client() as client:
            try:
                await client.head_bucket(Bucket=self._bucket_name)
            except ClientError:
                await client.create_bucket(Bucket=self._bucket_name)

    async def upload_file(
        self,
        file_data: BinaryIO,
        object_name: str,
        content_type: str = "application/octet-stream",
    ) -> str:
        async with self._get_client() as client:
            await client.put_object(
                Bucket=self._bucket_name,
                Key=object_name,
                Body=file_data.read(),
                ContentType=content_type,
            )
        return object_name

    async def download_file(self, object_name: str) -> bytes:
        async with self._get_client() as client:
            response = await client.get_object(
                Bucket=self._bucket_name,
                Key=object_name,
            )
            async with response["Body"] as stream:
                return await stream.read()

    async def delete_file(self, object_name: str) -> None:
        async with self._get_client() as client:
            await client.delete_object(
                Bucket=self._bucket_name,
                Key=object_name,
            )

    async def list_files(self, prefix: str = "") -> list[dict]:
        async with self._get_client() as client:
            response = await client.list_objects_v2(
                Bucket=self._bucket_name,
                Prefix=prefix,
            )
            files = []
            for obj in response.get("Contents", []):
                files.append({
                    "key": obj["Key"],
                    "size": obj["Size"],
                    "last_modified": obj["LastModified"].isoformat(),
                })
            return files

    async def file_exists(self, object_name: str) -> bool:
        async with self._get_client() as client:
            try:
                await client.head_object(
                    Bucket=self._bucket_name,
                    Key=object_name,
                )
                return True
            except ClientError:
                return False

    async def get_file_info(self, object_name: str) -> dict | None:
        async with self._get_client() as client:
            try:
                response = await client.head_object(
                    Bucket=self._bucket_name,
                    Key=object_name,
                )
                return {
                    "key": object_name,
                    "size": response["ContentLength"],
                    "content_type": response["ContentType"],
                    "last_modified": response["LastModified"].isoformat(),
                }
            except ClientError:
                return None

    async def generate_presigned_url(
        self,
        object_name: str,
        expires_in: int = 3600,
    ) -> str:
        async with self._get_client() as client:
            url = await client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._bucket_name, "Key": object_name},
                ExpiresIn=expires_in,
            )
            return url

    async def copy_file(self, source_key: str, destination_key: str) -> str:
        async with self._get_client() as client:
            await client.copy_object(
                Bucket=self._bucket_name,
                CopySource={"Bucket": self._bucket_name, "Key": source_key},
                Key=destination_key,
            )
            return destination_key

    async def move_file(self, source_key: str, destination_key: str) -> str:
        await self.copy_file(source_key, destination_key)
        await self.delete_file(source_key)
        return destination_key

    async def delete_files(self, object_names: list[str]) -> list[str]:
        async with self._get_client() as client:
            objects = [{"Key": name} for name in object_names]
            response = await client.delete_objects(
                Bucket=self._bucket_name,
                Delete={"Objects": objects},
            )
            deleted = [obj["Key"] for obj in response.get("Deleted", [])]
            return deleted

    async def get_storage_stats(self) -> dict:
        files = await self.list_files()
        total_size = sum(f["size"] for f in files)
        file_types: dict[str, int] = {}
        for f in files:
            ext = f["key"].rsplit(".", 1)[-1].lower() if "." in f["key"] else "unknown"
            file_types[ext] = file_types.get(ext, 0) + 1
        return {
            "total_files": len(files),
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "file_types": file_types,
        }

    async def search_files(
        self,
        prefix: str = "",
        extension: str | None = None,
        min_size: int | None = None,
        max_size: int | None = None,
    ) -> list[dict]:
        files = await self.list_files(prefix=prefix)
        result = []
        for f in files:
            if extension:
                if not f["key"].lower().endswith(f".{extension.lower()}"):
                    continue
            if min_size is not None and f["size"] < min_size:
                continue
            if max_size is not None and f["size"] > max_size:
                continue
            result.append(f)
        return result

    async def health_check(self) -> dict:
        try:
            async with self._get_client() as client:
                await client.head_bucket(Bucket=self._bucket_name)
                return {
                    "status": "healthy",
                    "bucket": self._bucket_name,
                    "timestamp": datetime.utcnow().isoformat(),
                }
        except ClientError as e:
            return {
                "status": "unhealthy",
                "bucket": self._bucket_name,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }
