# Production Deployment

## Recommended topology

- Frontend: Vercel, rooted at `frontend/`
- API and cleanup process: Railway or a small VPS
- Database: managed PostgreSQL with automated backups and point-in-time recovery
- Cache: managed Redis with TLS
- Storage: private S3 bucket with lifecycle rules
- DNS/CDN/WAF: Cloudflare

## Frontend

Set `NEXT_PUBLIC_API_URL` to the public API `/api/v1` URL and
`INTERNAL_API_URL` to the same URL for Vercel server rendering. Deploy the
`frontend` directory. Node.js 20.9 or newer is required.

Use a custom frontend and API domain under the same registrable domain (for
example `examvault.example` and `api.examvault.example`) so browser cookie
protections remain reliable. Avoid relying on third-party cookies between a
provider-owned Vercel domain and a provider-owned backend domain.

## Backend

Build `backend/Dockerfile`, run `alembic upgrade head` as the release command,
then run:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers
```

Run cleanup daily:

```bash
python -m app.tasks.cleanup
```

Use at least two API replicas after traffic justifies it. Do not run migrations
from every replica.

## AWS

1. Create a private bucket with block-public-access enabled and versioning on.
2. Add a CORS rule permitting the API and frontend origins.
3. Grant the API IAM principal only `GetObject`, `PutObject`, `DeleteObject`,
   and `CopyObject` within this bucket.
4. Add lifecycle deletion for abandoned `pending/` objects after the configured
   retention window as a second line of defense.
5. Configure S3 request budgets and AWS billing alarms.

## Security checklist

- Use a 32-byte or longer random `JWT_SECRET`.
- Set `COOKIE_SECURE=true`.
- Restrict `FRONTEND_URL` and Google OAuth redirect URIs exactly.
- Terminate TLS at the platform or Cloudflare.
- Enable Cloudflare rate limiting for uploads, reports, and auth endpoints.
- Rotate AWS and Google credentials and keep them out of build artifacts.
- Back up PostgreSQL and test restoration.
- Monitor 4xx/5xx rates, S3 bytes, upload count, and cleanup failures.
- Run dependency and container scans in CI.
