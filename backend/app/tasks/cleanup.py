import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.entities import Resource, ResourceStatus
from app.services.storage import storage


async def cleanup_rejected_uploads() -> int:
    cutoff = datetime.now(UTC) - timedelta(days=settings.rejected_retention_days)
    deleted = 0
    async with SessionLocal() as db:
        ids = (
            await db.scalars(
                select(Resource.id).where(
                    Resource.status == ResourceStatus.REJECTED,
                    Resource.updated_at < cutoff,
                )
            )
        ).all()
        for resource_id in ids:
            resource = await db.scalar(
                select(Resource).where(Resource.id == resource_id).with_for_update()
            )
            if (
                not resource
                or resource.status != ResourceStatus.REJECTED
                or resource.updated_at >= cutoff
            ):
                continue
            await storage.delete(resource.storage_key)
            resource.status = ResourceStatus.DELETED
            resource.deleted_at = datetime.now(UTC)
            deleted += 1
        await db.commit()
    return deleted


if __name__ == "__main__":
    print(asyncio.run(cleanup_rejected_uploads()))
