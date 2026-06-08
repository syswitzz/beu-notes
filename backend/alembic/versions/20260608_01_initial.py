"""Initial ExamVault schema and taxonomy seed.

Revision ID: 20260608_01
Revises:
Create Date: 2026-06-08
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "20260608_01"
down_revision = None
branch_labels = None
depends_on = None

user_role = postgresql.ENUM("CONTRIBUTOR", "ADMIN", name="user_role", create_type=False)
resource_status = postgresql.ENUM(
    "PROCESSING", "PENDING", "APPROVED", "REJECTED", "DELETED",
    name="resource_status", create_type=False
)
report_reason = postgresql.ENUM(
    "INCORRECT_SUBJECT", "DUPLICATE", "WRONG_YEAR", "CORRUPTED", "SPAM",
    name="report_reason", create_type=False
)
report_status = postgresql.ENUM(
    "OPEN", "RESOLVED", "DISMISSED", name="report_status", create_type=False
)


def timestamps():
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade() -> None:
    bind = op.get_bind()
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    user_role.create(bind)
    resource_status.create(bind)
    report_reason.create(bind)
    report_status.create(bind)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("google_subject", sa.String(255), nullable=False, unique=True),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("role", user_role, nullable=False),
        sa.Column("is_banned", sa.Boolean(), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
        *timestamps(),
    )
    op.create_index("ix_users_email", "users", ["email"])
    for table in ("colleges", "branches"):
        op.create_table(
            table,
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("name", sa.String(200), nullable=False),
            sa.Column("code", sa.String(30), nullable=False, unique=True),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            *timestamps(),
        )
    op.create_table(
        "semesters",
        sa.Column("id", sa.SmallInteger(), primary_key=True),
        sa.Column("number", sa.SmallInteger(), nullable=False, unique=True),
        sa.CheckConstraint("number BETWEEN 1 AND 8", name="ck_semesters_semester_range"),
    )
    op.create_table(
        "resource_types",
        sa.Column("id", sa.SmallInteger(), primary_key=True, autoincrement=True),
        sa.Column("slug", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
    )
    op.create_table(
        "subjects",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=False),
        sa.Column("semester_id", sa.SmallInteger(), sa.ForeignKey("semesters.id"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *timestamps(),
        sa.UniqueConstraint("branch_id", "semester_id", "code", name="uq_subject_scope_code"),
    )
    op.create_index("ix_subjects_branch_id", "subjects", ["branch_id"])
    op.create_index("ix_subjects_semester_id", "subjects", ["semester_id"])
    op.create_table(
        "resources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("uploader_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("college_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("colleges.id")),
        sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id"), nullable=False),
        sa.Column("semester_id", sa.SmallInteger(), sa.ForeignKey("semesters.id"), nullable=False),
        sa.Column("subject_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("subjects.id")),
        sa.Column("resource_type_id", sa.SmallInteger(), sa.ForeignKey("resource_types.id"), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("year", sa.SmallInteger()),
        sa.Column("status", resource_status, nullable=False),
        sa.Column("storage_key", sa.String(600), nullable=False, unique=True),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("checksum", sa.String(64), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("page_count", sa.Integer()),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        *timestamps(),
        sa.CheckConstraint("year IS NULL OR year BETWEEN 2000 AND 2100", name="ck_resources_resource_year"),
        sa.CheckConstraint("file_size > 0", name="ck_resources_resource_file_size"),
    )
    for column in ("uploader_id", "college_id", "branch_id", "semester_id", "subject_id", "resource_type_id", "status"):
        op.create_index(f"ix_resources_{column}", "resources", [column])
    op.create_index("ix_resource_browse", "resources", ["status", "resource_type_id", "branch_id", "semester_id"])
    op.create_index("ix_resource_checksum", "resources", ["checksum"])
    op.create_table(
        "upload_queue",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("resources.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("reviewed_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("rejection_reason", sa.Text()),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        *timestamps(),
    )
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("resources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reason", report_reason, nullable=False),
        sa.Column("details", sa.String(1000)),
        sa.Column("reporter_fingerprint", sa.String(64), nullable=False),
        sa.Column("status", report_status, nullable=False),
        *timestamps(),
    )
    op.create_index("ix_reports_resource_id", "reports", ["resource_id"])
    op.create_index("ix_reports_reporter_fingerprint", "reports", ["reporter_fingerprint"])
    op.create_table(
        "admin_actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("admin_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("target_type", sa.String(80), nullable=False),
        sa.Column("target_id", postgresql.UUID(as_uuid=True)),
        sa.Column("action_metadata", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_admin_actions_admin_id", "admin_actions", ["admin_id"])
    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("replaced_by_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("refresh_tokens.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_family_id", "refresh_tokens", ["family_id"])

    op.execute("INSERT INTO semesters (id, number) SELECT n, n FROM generate_series(1, 8) AS n")
    op.execute(
        "INSERT INTO resource_types (slug, name) VALUES "
        "('pyq','PYQs'),('midsem','Midsem Papers'),('notes','Notes'),"
        "('practical','Practical Files'),('syllabus','Syllabus')"
    )
    op.execute(
        "INSERT INTO branches (id,name,code,is_active,created_at,updated_at) VALUES "
        "(gen_random_uuid(),'Computer Science and Engineering','CSE',true,now(),now()),"
        "(gen_random_uuid(),'Electronics and Communication Engineering','ECE',true,now(),now()),"
        "(gen_random_uuid(),'Electrical and Electronics Engineering','EEE',true,now(),now()),"
        "(gen_random_uuid(),'Electrical Engineering','EE',true,now(),now()),"
        "(gen_random_uuid(),'Civil Engineering','CE',true,now(),now()),"
        "(gen_random_uuid(),'Mechanical Engineering','ME',true,now(),now()),"
        "(gen_random_uuid(),'Information Technology','IT',true,now(),now())"
    )


def downgrade() -> None:
    for table in (
        "refresh_tokens", "admin_actions", "reports", "upload_queue", "resources",
        "subjects", "resource_types", "semesters", "branches", "colleges", "users"
    ):
        op.drop_table(table)
    report_status.drop(op.get_bind())
    report_reason.drop(op.get_bind())
    resource_status.drop(op.get_bind())
    user_role.drop(op.get_bind())
