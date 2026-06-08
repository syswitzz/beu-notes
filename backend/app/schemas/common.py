from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class NamedItem(ORMModel):
    id: UUID
    name: str
    code: str


class ResourceTypeItem(ORMModel):
    id: int
    slug: str
    name: str


class SubjectItem(NamedItem):
    pass


class ResourcePublic(ORMModel):
    id: UUID
    title: str
    resource_type: ResourceTypeItem
    branch: NamedItem
    semester_id: int
    subject: SubjectItem | None
    college: NamedItem | None
    year: int | None
    file_size: int
    page_count: int | None
    published_at: datetime | None


class Page(BaseModel):
    items: list[ResourcePublic]
    page: int
    page_size: int
    total: int


class DownloadResponse(BaseModel):
    url: str
    expires_in: int


class Message(BaseModel):
    message: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class MetaResponse(BaseModel):
    branches: list[NamedItem]
    colleges: list[NamedItem]
    semesters: list[int]
    resource_types: list[ResourceTypeItem]
    subjects: list["SubjectMeta"]


class SubjectMeta(SubjectItem):
    branch_id: UUID
    semester_id: int


class UploadResponse(BaseModel):
    id: UUID
    status: str
    message: str = "Upload queued for review"


class UploadStatus(ORMModel):
    id: UUID
    title: str
    status: str
    created_at: datetime
    rejection_reason: str | None = None


class ReportCreate(BaseModel):
    reason: str
    details: str | None = Field(default=None, max_length=1000)


class RejectRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


class TaxonomyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    code: str = Field(min_length=2, max_length=30)


class TaxonomyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    code: str | None = Field(default=None, min_length=2, max_length=30)
    is_active: bool | None = None


class SubjectCreate(TaxonomyCreate):
    branch_id: UUID
    semester_id: int = Field(ge=1, le=8)


class BanRequest(BaseModel):
    banned: bool = True


class ReportUpdate(BaseModel):
    status: str
