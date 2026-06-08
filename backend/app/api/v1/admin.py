from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_admin, verify_csrf
from app.db.session import get_db
from app.models.entities import (
    AdminAction,
    Branch,
    College,
    RefreshToken,
    Report,
    ReportStatus,
    Resource,
    ResourceStatus,
    Subject,
    User,
)
from app.schemas.common import (
    BanRequest,
    RejectRequest,
    ReportUpdate,
    SubjectCreate,
    TaxonomyCreate,
    TaxonomyUpdate,
)
from app.services.storage import storage

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(verify_csrf)],
)


def audit(admin: User, action: str, target_type: str, target_id: UUID | None, **metadata):
    return AdminAction(
        admin_id=admin.id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        action_metadata=metadata,
    )


@router.get("/uploads")
async def pending_uploads(
    status_filter: ResourceStatus = Query(default=ResourceStatus.PENDING, alias="status"),
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    del admin
    rows = (
        await db.scalars(
            select(Resource)
            .options(
                selectinload(Resource.branch),
                selectinload(Resource.subject),
                selectinload(Resource.college),
                selectinload(Resource.resource_type),
                selectinload(Resource.upload_queue),
            )
            .where(Resource.status == status_filter)
            .order_by(Resource.created_at)
            .limit(200)
        )
    ).all()
    return [
        {
            "id": row.id,
            "title": row.title,
            "status": row.status,
            "branch": row.branch.code,
            "semester": row.semester_id,
            "subject": row.subject.name if row.subject else None,
            "college": row.college.name if row.college else None,
            "resource_type": row.resource_type.slug,
            "year": row.year,
            "file_size": row.file_size,
            "page_count": row.page_count,
            "created_at": row.created_at,
            "rejection_reason": row.upload_queue.rejection_reason,
        }
        for row in rows
    ]


@router.post("/uploads/{resource_id}/approve")
async def approve_upload(
    resource_id: UUID,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    resource = await db.scalar(
        select(Resource)
        .where(Resource.id == resource_id)
        .options(selectinload(Resource.upload_queue))
        .with_for_update()
    )
    if not resource:
        raise HTTPException(status_code=404, detail="Upload not found")
    if resource.status != ResourceStatus.PENDING:
        raise HTTPException(status_code=409, detail="Upload has already been reviewed")
    duplicate = await db.scalar(
        select(Resource.id).where(
            Resource.checksum == resource.checksum,
            Resource.status == ResourceStatus.APPROVED,
            Resource.id != resource.id,
        )
    )
    if duplicate:
        raise HTTPException(status_code=409, detail=f"Duplicate of approved resource {duplicate}")
    destination = f"resources/{resource.resource_type_id}/{resource.id}.pdf"
    await storage.promote(resource.storage_key, destination)
    now = datetime.now(UTC)
    resource.storage_key = destination
    resource.status = ResourceStatus.APPROVED
    resource.published_at = now
    resource.upload_queue.reviewed_by_id = admin.id
    resource.upload_queue.reviewed_at = now
    db.add(audit(admin, "approve", "resource", resource.id))
    await db.commit()
    return {"status": "approved", "published_at": now}


@router.post("/uploads/{resource_id}/reject")
async def reject_upload(
    resource_id: UUID,
    payload: RejectRequest,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    resource = await db.scalar(
        select(Resource)
        .where(Resource.id == resource_id)
        .options(selectinload(Resource.upload_queue))
        .with_for_update()
    )
    if not resource:
        raise HTTPException(status_code=404, detail="Upload not found")
    if resource.status != ResourceStatus.PENDING:
        raise HTTPException(status_code=409, detail="Upload has already been reviewed")
    now = datetime.now(UTC)
    resource.status = ResourceStatus.REJECTED
    resource.upload_queue.reviewed_by_id = admin.id
    resource.upload_queue.reviewed_at = now
    resource.upload_queue.rejection_reason = payload.reason
    db.add(audit(admin, "reject", "resource", resource.id, reason=payload.reason))
    await db.commit()
    return {"status": "rejected"}


@router.delete("/resources/{resource_id}", status_code=204)
async def delete_resource(
    resource_id: UUID,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
) -> Response:
    resource = await db.scalar(
        select(Resource).where(Resource.id == resource_id).with_for_update()
    )
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    if resource.status == ResourceStatus.DELETED:
        return Response(status_code=204)
    await storage.delete(resource.storage_key)
    resource.status = ResourceStatus.DELETED
    resource.deleted_at = datetime.now(UTC)
    db.add(audit(admin, "delete", "resource", resource.id))
    await db.commit()
    return Response(status_code=204)


@router.get("/reports")
async def list_reports(
    report_status: ReportStatus = Query(default=ReportStatus.OPEN, alias="status"),
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    del admin
    rows = (
        await db.scalars(
            select(Report)
            .where(Report.status == report_status)
            .order_by(Report.created_at)
            .limit(200)
        )
    ).all()
    return [
        {
            "id": row.id,
            "resource_id": row.resource_id,
            "reason": row.reason,
            "details": row.details,
            "status": row.status,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@router.patch("/reports/{report_id}")
async def update_report(
    report_id: UUID,
    payload: ReportUpdate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        new_status = ReportStatus(payload.status)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid report status") from None
    report = await db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    report.status = new_status
    db.add(audit(admin, "update_report", "report", report.id, status=new_status.value))
    await db.commit()
    return {"status": report.status}


@router.get("/users")
async def list_users(
    admin: User = Depends(get_admin), db: AsyncSession = Depends(get_db)
) -> list[dict]:
    del admin
    rows = (await db.scalars(select(User).order_by(User.created_at.desc()).limit(200))).all()
    return [
        {
            "id": row.id,
            "email": row.email,
            "role": row.role,
            "is_banned": row.is_banned,
            "created_at": row.created_at,
            "last_login_at": row.last_login_at,
        }
        for row in rows
    ]


@router.patch("/users/{user_id}/ban")
async def set_user_ban(
    user_id: UUID,
    payload: BanRequest,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if user_id == admin.id and payload.banned:
        raise HTTPException(status_code=422, detail="You cannot ban your own account")
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_banned = payload.banned
    if payload.banned:
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
    db.add(audit(admin, "ban" if payload.banned else "unban", "user", user.id))
    await db.commit()
    return {"is_banned": user.is_banned}


@router.get("/branches")
async def branches(admin: User = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    del admin
    return (await db.scalars(select(Branch).order_by(Branch.code))).all()


@router.post("/branches", status_code=201)
async def create_branch(
    payload: TaxonomyCreate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    row = Branch(name=payload.name.strip(), code=payload.code.strip().upper())
    db.add(row)
    await db.flush()
    db.add(audit(admin, "create", "branch", row.id))
    await db.commit()
    await db.refresh(row)
    return row


@router.patch("/branches/{row_id}")
async def update_branch(
    row_id: UUID,
    payload: TaxonomyUpdate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    row = await db.get(Branch, row_id)
    if not row:
        raise HTTPException(status_code=404, detail="Branch not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value.upper() if key == "code" else value)
    db.add(audit(admin, "update", "branch", row.id))
    await db.commit()
    await db.refresh(row)
    return row


@router.get("/colleges")
async def colleges(admin: User = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    del admin
    return (await db.scalars(select(College).order_by(College.name))).all()


@router.post("/colleges", status_code=201)
async def create_college(
    payload: TaxonomyCreate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    row = College(name=payload.name.strip(), code=payload.code.strip().upper())
    db.add(row)
    await db.flush()
    db.add(audit(admin, "create", "college", row.id))
    await db.commit()
    await db.refresh(row)
    return row


@router.patch("/colleges/{row_id}")
async def update_college(
    row_id: UUID,
    payload: TaxonomyUpdate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    row = await db.get(College, row_id)
    if not row:
        raise HTTPException(status_code=404, detail="College not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value.upper() if key == "code" else value)
    db.add(audit(admin, "update", "college", row.id))
    await db.commit()
    await db.refresh(row)
    return row


@router.get("/subjects")
async def subjects(admin: User = Depends(get_admin), db: AsyncSession = Depends(get_db)):
    del admin
    return (
        await db.scalars(
            select(Subject)
            .options(selectinload(Subject.branch))
            .order_by(Subject.semester_id, Subject.name)
        )
    ).all()


@router.post("/subjects", status_code=201)
async def create_subject(
    payload: SubjectCreate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    if not await db.get(Branch, payload.branch_id):
        raise HTTPException(status_code=422, detail="Branch not found")
    row = Subject(
        name=payload.name.strip(),
        code=payload.code.strip().upper(),
        branch_id=payload.branch_id,
        semester_id=payload.semester_id,
    )
    db.add(row)
    await db.flush()
    db.add(audit(admin, "create", "subject", row.id))
    await db.commit()
    await db.refresh(row)
    return row


@router.patch("/subjects/{row_id}")
async def update_subject(
    row_id: UUID,
    payload: TaxonomyUpdate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    row = await db.get(Subject, row_id)
    if not row:
        raise HTTPException(status_code=404, detail="Subject not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value.upper() if key == "code" else value)
    db.add(audit(admin, "update", "subject", row.id))
    await db.commit()
    await db.refresh(row)
    return row
