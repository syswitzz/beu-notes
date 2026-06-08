# ExamVault Architecture

## Requirements analysis

ExamVault is a read-heavy archive with a small, trusted write path. Public
traffic must not require authentication, while every mutation affecting stored
content must be validated, rate limited, auditable, and moderated.

The system is a modular monolith. This is cheaper and simpler for the expected
50-1000 users while preserving clean service boundaries that can later be
extracted. The frontend is independently deployable on Vercel. The API, worker,
PostgreSQL, Redis, and S3 are externalized behind stable interfaces.

## Design decisions

- Public archive reads are server rendered by Next.js for fast first paint and
  crawlable resource pages.
- PostgreSQL is the source of truth. Redis only stores disposable search
  responses, OAuth state, and rate-limit counters.
- S3 objects are private. Downloads use short-lived presigned URLs.
- Uploads first enter `pending/`. Approval copies the object to `resources/`
  before publishing it in one database transaction. Rejected files stay private
  and are deleted by the retention task.
- Image uploads are converted to one PDF in the order supplied. EXIF rotation is
  applied and RGB conversion avoids invalid PDF color modes.
- Refresh tokens are random, rotated, hashed in PostgreSQL, and sent only in
  secure HTTP-only cookies. Reuse revokes the token family.
- CSRF is enforced with a readable CSRF cookie plus `X-CSRF-Token` on cookie
  authenticated mutations. OAuth state is stored in Redis.
- Public resource schemas contain no uploader field.
- Taxonomy rows are disabled instead of hard deleted when referenced.
- Search uses PostgreSQL full-text/trigram-ready indexes initially. This avoids
  operating a search cluster before scale justifies it.

## Components

```mermaid
flowchart LR
  Browser --> Next[Next.js]
  Next --> API[FastAPI REST API]
  API --> PG[(PostgreSQL)]
  API --> Redis[(Redis)]
  API --> S3[(AWS S3)]
  Worker[Cleanup worker] --> PG
  Worker --> S3
  Cloudflare --> Next
```

## Resource lifecycle

```mermaid
stateDiagram-v2
  [*] --> Pending
  Pending --> Processing: image conversion
  Processing --> Pending: conversion complete
  Pending --> Approved: admin approval
  Pending --> Rejected: admin rejection
  Approved --> Deleted: admin deletion
  Rejected --> Purged: retention task
  Pending --> Purged: abandoned upload cleanup
```

## Database ER diagram

```mermaid
erDiagram
  USER ||--o{ RESOURCE : submits
  USER ||--o{ REFRESH_TOKEN : owns
  USER ||--o{ ADMIN_ACTION : performs
  COLLEGE ||--o{ RESOURCE : scopes
  BRANCH ||--o{ SUBJECT : contains
  SEMESTER ||--o{ SUBJECT : groups
  SUBJECT ||--o{ RESOURCE : classifies
  RESOURCE_TYPE ||--o{ RESOURCE : types
  RESOURCE ||--o{ REPORT : receives
  RESOURCE ||--|| UPLOAD_QUEUE : moderates

  USER {
    uuid id PK
    string google_subject UK
    string email UK
    enum role
    boolean is_banned
    datetime created_at
  }
  COLLEGE {
    uuid id PK
    string name
    string code UK
    boolean is_active
  }
  BRANCH {
    uuid id PK
    string name
    string code UK
    boolean is_active
  }
  SEMESTER {
    smallint id PK
    smallint number UK
  }
  SUBJECT {
    uuid id PK
    uuid branch_id FK
    smallint semester_id FK
    string name
    string code
    boolean is_active
  }
  RESOURCE_TYPE {
    smallint id PK
    string slug UK
    string name UK
  }
  RESOURCE {
    uuid id PK
    uuid uploader_id FK
    uuid college_id FK
    uuid branch_id FK
    smallint semester_id FK
    uuid subject_id FK
    smallint resource_type_id FK
    string title
    smallint year
    enum status
    string storage_key
    string checksum
    bigint file_size
    datetime published_at
  }
  UPLOAD_QUEUE {
    uuid id PK
    uuid resource_id UK
    uuid reviewed_by_id FK
    string rejection_reason
    datetime reviewed_at
  }
  REPORT {
    uuid id PK
    uuid resource_id FK
    enum reason
    string details
    enum status
  }
  ADMIN_ACTION {
    uuid id PK
    uuid admin_id FK
    string action
    string target_type
    uuid target_id
    json metadata
  }
  REFRESH_TOKEN {
    uuid id PK
    uuid user_id FK
    uuid family_id
    string token_hash UK
    datetime expires_at
    datetime revoked_at
  }
```

## Important edge cases

1. Identical content is detected by SHA-256. Admins see possible duplicates;
   public uniqueness is enforced for approved checksum/type combinations.
2. A subject must belong to the selected branch and semester. Midsem resources
   require a college; other types reject an unexpected college.
3. Syllabus may omit a subject and is resolved by branch and semester.
4. Years are bounded from 2000 through the current year plus one.
5. Concurrent moderation locks the resource row. A second decision returns
   `409 Conflict`.
6. S3 copy failure leaves the database pending and the original object intact.
7. Cleanup rechecks status and age after locking before deleting an object.
8. Reports are deduplicated by resource, reason, and reporter fingerprint over
   a 24-hour window.
9. Banned users lose active refresh sessions immediately but public browsing
   remains available.
10. Corrupt PDFs, encrypted PDFs, MIME spoofing, decompression bombs, and files
    over 50 MB are rejected before permanent storage.

## Scalability path

- Add PostgreSQL read replicas and a CDN cache for public metadata.
- Move conversion and cleanup to SQS/Celery workers.
- Add OpenSearch only when PostgreSQL search latency or ranking is insufficient.
- Serve downloads through CloudFront signed URLs while retaining private S3.
- Partition audit and report tables after sustained high volume.
