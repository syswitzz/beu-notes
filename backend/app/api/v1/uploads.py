import re
import uuid
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, verify_csrf
from app.core.config import settings
from app.db.session import get_db
from app.models.entities import (
    Branch,
    College,
    Resource,
    ResourceStatus,
    ResourceType,
    Subject,
    UploadQueue,
    User,
)
from app.schemas.common import UploadResponse, UploadStatus
from app.services.files import normalize_uploads
from app.services.storage import storage

router = APIRouter(prefix="/uploads", tags=["uploads"], dependencies=[Depends(verify_csrf)])


@router.post("", response_model=UploadResponse, status_code=201)
async def create_upload(
    title: str = Form(min_length=3, max_length=240),
    resource_type_id: int = Form(),
    branch_id: UUID = Form(),
    semester_id: int = Form(ge=1, le=8),
    subject_id: UUID | None = Form(default=None),
    college_id: UUID | None = Form(default=None),
    year: int | None = Form(default=None, ge=2000, le=2100),
    files: list[UploadFile] = File(),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UploadResponse:
    since = datetime.now(UTC) - timedelta(days=1)
    count = await db.scalar(
        select(func.count(Resource.id)).where(
            Resource.uploader_id == user.id, Resource.created_at >= since
        )
    )
    if (count or 0) >= settings.max_daily_uploads:
        raise HTTPException(status_code=429, detail="Daily upload limit reached")
    resource_type = await db.get(ResourceType, resource_type_id)
    branch = await db.get(Branch, branch_id)
    if not resource_type or not branch or not branch.is_active:
        raise HTTPException(status_code=422, detail="Invalid resource type or branch")
    subject = await db.get(Subject, subject_id) if subject_id else None
    if resource_type.slug != "syllabus":
        if not subject or subject.branch_id != branch_id or subject.semester_id != semester_id:
            raise HTTPException(status_code=422, detail="Subject does not match branch and semester")
    elif subject_id:
        raise HTTPException(status_code=422, detail="Syllabus uploads do not use a subject")
    if resource_type.slug == "midsem":
        college = await db.get(College, college_id) if college_id else None
        if not college or not college.is_active:
            raise HTTPException(status_code=422, detail="Midsem uploads require an active college")
    elif college_id:
        raise HTTPException(status_code=422, detail="College is only valid for midsem papers")
    if resource_type.slug in {"pyq", "midsem"} and not year:
        raise HTTPException(status_code=422, detail="Year is required for examination papers")

    pdf, page_count, checksum = await normalize_uploads(files)
    filename = re.sub(r"[^A-Za-z0-9._-]+", "-", files[0].filename or "upload.pdf")[:200]
    resource_id = uuid.uuid4()
    key = f"pending/{resource_id}.pdf"
    await storage.upload(key, pdf)
    resource = Resource(
        id=resource_id,
        uploader_id=user.id,
        college_id=college_id,
        branch_id=branch_id,
        semester_id=semester_id,
        subject_id=subject_id,
        resource_type_id=resource_type_id,
        title=title.strip(),
        year=year,
        status=ResourceStatus.PENDING,
        storage_key=key,
        original_filename=filename,
        checksum=checksum,
        file_size=len(pdf),
        page_count=page_count,
    )
    db.add(resource)
    db.add(UploadQueue(resource_id=resource_id))
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        await storage.delete(key)
        raise
    return UploadResponse(id=resource_id, status=resource.status.value)


@router.get("/mine", response_model=list[UploadStatus])
async def my_uploads(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[UploadStatus]:
    rows = (
        await db.scalars(
            select(Resource)
            .options(selectinload(Resource.upload_queue))
            .where(Resource.uploader_id == user.id)
            .order_by(Resource.created_at.desc())
            .limit(100)
        )
    ).all()
    return [
        UploadStatus(
            id=row.id,
            title=row.title,
            status=row.status.value,
            created_at=row.created_at,
            rejection_reason=(
                row.upload_queue.rejection_reason
                if row.status == ResourceStatus.REJECTED and row.upload_queue
                else None
            ),
        )
        for row in rows
    ]
