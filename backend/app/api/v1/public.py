import hashlib
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.rate_limit import enforce_rate_limit
from app.core.redis import get_redis
from app.db.session import get_db
from app.models.entities import (
    Branch,
    College,
    Report,
    ReportReason,
    Resource,
    ResourceStatus,
    ResourceType,
    Semester,
    Subject,
)
from app.schemas.common import (
    DownloadResponse,
    Message,
    MetaResponse,
    Page,
    ReportCreate,
    ResourcePublic,
)
from app.services.storage import storage

router = APIRouter()

LOAD_RESOURCE = (
    selectinload(Resource.resource_type),
    selectinload(Resource.branch),
    selectinload(Resource.subject),
    selectinload(Resource.college),
)


def resource_query():
    return select(Resource).options(*LOAD_RESOURCE).where(Resource.status == ResourceStatus.APPROVED)


@router.get("/meta", response_model=MetaResponse)
async def meta(db: AsyncSession = Depends(get_db)) -> MetaResponse:
    branches = (await db.scalars(select(Branch).where(Branch.is_active).order_by(Branch.code))).all()
    colleges = (
        await db.scalars(select(College).where(College.is_active).order_by(College.name))
    ).all()
    semesters = (await db.scalars(select(Semester.number).order_by(Semester.number))).all()
    types = (await db.scalars(select(ResourceType).order_by(ResourceType.id))).all()
    subjects = (
        await db.scalars(select(Subject).where(Subject.is_active).order_by(Subject.name))
    ).all()
    return MetaResponse(
        branches=branches,
        colleges=colleges,
        semesters=list(semesters),
        resource_types=types,
        subjects=subjects,
    )


@router.get("/resources", response_model=Page)
async def list_resources(
    resource_type: str | None = Query(default=None, alias="type"),
    branch: str | None = None,
    semester: int | None = Query(default=None, ge=1, le=8),
    college: str | None = None,
    year: int | None = Query(default=None, ge=2000, le=2100),
    subject_id: UUID | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> Page:
    filters = [Resource.status == ResourceStatus.APPROVED]
    if resource_type:
        filters.append(Resource.resource_type.has(ResourceType.slug == resource_type))
    if branch:
        filters.append(Resource.branch.has(Branch.code == branch.upper()))
    if semester:
        filters.append(Resource.semester_id == semester)
    if college:
        filters.append(Resource.college.has(College.code == college.upper()))
    if year:
        filters.append(Resource.year == year)
    if subject_id:
        filters.append(Resource.subject_id == subject_id)
    total = await db.scalar(select(func.count(Resource.id)).where(*filters))
    rows = (
        await db.scalars(
            select(Resource)
            .options(*LOAD_RESOURCE)
            .where(*filters)
            .order_by(Resource.published_at.desc(), Resource.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return Page(
        items=[ResourcePublic.model_validate(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total or 0,
    )


@router.get("/resources/{resource_id}", response_model=ResourcePublic)
async def get_resource(resource_id: UUID, db: AsyncSession = Depends(get_db)) -> ResourcePublic:
    row = await db.scalar(resource_query().where(Resource.id == resource_id))
    if not row:
        raise HTTPException(status_code=404, detail="Resource not found")
    return ResourcePublic.model_validate(row)


@router.get("/search", response_model=Page)
async def search_resources(
    q: str = Query(min_length=2, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> Page:
    cache_key = f"search:v1:{hashlib.sha256(f'{q}:{page}:{page_size}'.encode()).hexdigest()}"
    redis = get_redis()
    try:
        cached = await redis.get(cache_key)
        if cached:
            return Page.model_validate_json(cached)
    except Exception:
        pass
    term = f"%{q.strip()}%"
    matches = or_(
        Resource.title.ilike(term),
        Resource.subject.has(or_(Subject.name.ilike(term), Subject.code.ilike(term))),
        Resource.branch.has(or_(Branch.name.ilike(term), Branch.code.ilike(term))),
        Resource.college.has(or_(College.name.ilike(term), College.code.ilike(term))),
        Resource.resource_type.has(ResourceType.name.ilike(term)),
    )
    filters = [Resource.status == ResourceStatus.APPROVED, matches]
    total = await db.scalar(select(func.count(Resource.id)).where(*filters))
    rows = (
        await db.scalars(
            select(Resource)
            .options(*LOAD_RESOURCE)
            .where(*filters)
            .order_by(Resource.published_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    result = Page(
        items=[ResourcePublic.model_validate(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total or 0,
    )
    try:
        await redis.setex(cache_key, 60, result.model_dump_json())
    except Exception:
        pass
    return result


@router.post("/resources/{resource_id}/download", response_model=DownloadResponse)
async def download_resource(
    resource_id: UUID, request: Request, db: AsyncSession = Depends(get_db)
) -> DownloadResponse:
    await enforce_rate_limit(request, "download", 120, 3600)
    resource = await db.scalar(
        select(Resource).where(
            Resource.id == resource_id, Resource.status == ResourceStatus.APPROVED
        )
    )
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    return DownloadResponse(url=await storage.download_url(resource.storage_key), expires_in=300)


@router.post(
    "/resources/{resource_id}/reports",
    response_model=Message,
)
async def report_resource(
    resource_id: UUID,
    payload: ReportCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Message:
    await enforce_rate_limit(request, "report", 10, 3600)
    try:
        reason = ReportReason(payload.reason)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid report reason") from None
    exists = await db.scalar(
        select(Resource.id).where(
            Resource.id == resource_id, Resource.status == ResourceStatus.APPROVED
        )
    )
    if not exists:
        raise HTTPException(status_code=404, detail="Resource not found")
    forwarded = request.headers.get("x-forwarded-for", "")
    address = forwarded.split(",", 1)[0].strip() or (
        request.client.host if request.client else "unknown"
    )
    fingerprint = hashlib.sha256(
        f"{address}:{request.headers.get('user-agent', '')}".encode()
    ).hexdigest()
    duplicate = await db.scalar(
        select(Report.id).where(
            Report.resource_id == resource_id,
            Report.reason == reason,
            Report.reporter_fingerprint == fingerprint,
            Report.created_at >= datetime.now(UTC) - timedelta(days=1),
        )
    )
    if duplicate:
        return Message(message="Report already received")
    db.add(
        Report(
            resource_id=resource_id,
            reason=reason,
            details=payload.details,
            reporter_fingerprint=fingerprint,
        )
    )
    await db.commit()
    return Message(message="Report received")
