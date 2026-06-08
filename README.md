# ExamVault

ExamVault is a production-oriented academic archive for Bihar Engineering
University students. Guests can browse, search, download, and report resources.
Google-authenticated contributors can submit PDFs or images for moderation.
Admins manage the archive and its taxonomy.

## Repository

- `frontend/`: Next.js 16 App Router, TypeScript, Tailwind CSS, shadcn-style UI
- `backend/`: FastAPI, SQLAlchemy, Alembic, PostgreSQL, Redis, S3
- `docs/`: architecture, API examples, and deployment guide

## Quick start

1. Copy `.env.example` to `.env` and fill in Google OAuth credentials.
2. Start the stack:

   ```bash
   docker compose up --build
   ```

3. Open `http://localhost:3000`. API docs are at
   `http://localhost:8000/docs`.

LocalStack is used for S3-compatible development storage. PostgreSQL and Redis
are included in Compose.

## Commands

```bash
# Backend
cd backend
uv sync --extra dev
uv run alembic upgrade head
uv run pytest
uv run ruff check .

# Frontend (Node.js 20.9+)
cd frontend
npm install
npm run dev
npm run lint
npm run build
```

See [Architecture](docs/ARCHITECTURE.md), [API](docs/API.md), and
[Deployment](docs/DEPLOYMENT.md).
