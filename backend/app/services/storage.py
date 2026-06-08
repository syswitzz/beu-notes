import asyncio
from functools import partial

import boto3

from app.core.config import settings


class StorageService:
    def __init__(self) -> None:
        self.client = boto3.client(
            "s3",
            region_name=settings.aws_region,
            aws_access_key_id=settings.aws_access_key_id or None,
            aws_secret_access_key=settings.aws_secret_access_key or None,
            endpoint_url=settings.s3_endpoint_url,
        )

    async def upload(self, key: str, data: bytes) -> None:
        await asyncio.to_thread(
            self.client.put_object,
            Bucket=settings.s3_bucket,
            Key=key,
            Body=data,
            ContentType="application/pdf",
            ServerSideEncryption="AES256",
        )

    async def promote(self, source_key: str, destination_key: str) -> None:
        await asyncio.to_thread(
            self.client.copy_object,
            Bucket=settings.s3_bucket,
            Key=destination_key,
            CopySource={"Bucket": settings.s3_bucket, "Key": source_key},
            ContentType="application/pdf",
            MetadataDirective="REPLACE",
            ServerSideEncryption="AES256",
        )
        await self.delete(source_key)

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(
            self.client.delete_object,
            Bucket=settings.s3_bucket,
            Key=key,
        )

    async def download_url(self, key: str, expires_in: int = 300) -> str:
        url = await asyncio.to_thread(
            partial(
                self.client.generate_presigned_url,
                "get_object",
                Params={
                    "Bucket": settings.s3_bucket,
                    "Key": key,
                    "ResponseContentType": "application/pdf",
                },
                ExpiresIn=expires_in,
            )
        )
        if settings.s3_public_endpoint_url and settings.s3_endpoint_url:
            url = url.replace(settings.s3_endpoint_url, settings.s3_public_endpoint_url)
        return url


storage = StorageService()
