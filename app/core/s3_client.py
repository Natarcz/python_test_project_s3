from contextlib import asynccontextmanager
from typing import AsyncIterator, BinaryIO

from aiobotocore.session import get_session
from botocore.exceptions import ClientError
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
