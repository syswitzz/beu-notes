# REST API

FastAPI exposes an interactive OpenAPI document at `/docs` and the schema at
`/openapi.json`. All endpoints are under `/api/v1`.

## Authentication

`GET /auth/google/login` returns the Google authorization URL and sets OAuth
state. Google redirects to `GET /auth/google/callback`, which creates or updates
the internal user and redirects to the frontend with a short-lived access token.
The refresh token remains in an HTTP-only cookie.

```http
POST /api/v1/auth/refresh
X-CSRF-Token: <csrf-cookie-value>
Cookie: examvault_refresh=<token>; examvault_csrf=<value>
```

```json
{"access_token":"eyJ...","token_type":"bearer","expires_in":900}
```

`POST /auth/logout` revokes the current refresh token.

## Archive

```http
GET /api/v1/resources?type=pyq&branch=CSE&semester=3&year=2024&page=1
GET /api/v1/resources/{resource_id}
POST /api/v1/resources/{resource_id}/download
GET /api/v1/search?q=mathematics+cse+2024
GET /api/v1/meta
```

```json
{
  "items": [{
    "id": "27cce5b1-62c8-49b6-9e1c-7ccb245e7963",
    "title": "Mathematics III - 2024",
    "resource_type": {"slug": "pyq", "name": "PYQ"},
    "branch": {"code": "CSE", "name": "Computer Science and Engineering"},
    "semester": 3,
    "subject": {"code": "MATH301", "name": "Mathematics III"},
    "college": null,
    "year": 2024,
    "file_size": 1843200,
    "published_at": "2026-06-08T09:30:00Z"
  }],
  "page": 1,
  "page_size": 24,
  "total": 1
}
```

Downloads return a short-lived URL:

```json
{"url":"https://...","expires_in":300}
```

## Contributions

Bearer authentication and CSRF are required.

```http
POST /api/v1/uploads
Authorization: Bearer <access-token>
X-CSRF-Token: <csrf-cookie-value>
Content-Type: multipart/form-data
```

Fields are `title`, `resource_type_id`, `branch_id`, `semester_id`,
`subject_id`, optional `college_id`, optional `year`, and one or more `files`.

```json
{
  "id": "e8fd78bb-ce54-447f-b542-9962e5537bf5",
  "status": "pending",
  "message": "Upload queued for review"
}
```

`GET /uploads/mine` returns only the authenticated user's submissions and
moderation status.

## Reports

```http
POST /api/v1/resources/{resource_id}/reports
Content-Type: application/json
```

```json
{"reason":"wrong_year","details":"This paper is from 2023."}
```

Reasons: `incorrect_subject`, `duplicate`, `wrong_year`, `corrupted`, `spam`.

## Admin

Admin endpoints require `role=admin`.

```text
GET    /admin/uploads
POST   /admin/uploads/{id}/approve
POST   /admin/uploads/{id}/reject
GET    /admin/reports
PATCH  /admin/reports/{id}
DELETE /admin/resources/{id}
GET    /admin/users
PATCH  /admin/users/{id}/ban
GET    /admin/branches
POST   /admin/branches
PATCH  /admin/branches/{id}
GET    /admin/subjects
POST   /admin/subjects
PATCH  /admin/subjects/{id}
GET    /admin/colleges
POST   /admin/colleges
PATCH  /admin/colleges/{id}
```

Approve:

```json
{"status":"approved","published_at":"2026-06-08T10:00:00Z"}
```

Reject request:

```json
{"reason":"The pages are incomplete."}
```

Validation errors use FastAPI's `422` format. Authentication errors use `401`,
authorization errors `403`, moderation races `409`, and rate limits `429` with
`Retry-After`.
