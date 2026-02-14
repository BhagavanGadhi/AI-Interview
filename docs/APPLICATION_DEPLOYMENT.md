# Application Deployment Guide

## Run Locally (Windows)
1. Install dependencies:
```powershell
pip install -r requirements.txt
```
2. Start API:
```powershell
powershell -ExecutionPolicy Bypass -File .\start_api.ps1
```
3. Start UI in another terminal:
```powershell
powershell -ExecutionPolicy Bypass -File .\start_ui.ps1
```

## API Endpoints
- `GET /health`
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/analyze`
- `POST /api/v1/ai-answer`
- `POST /api/v1/resume/profile`
- `POST /api/v1/resume/evaluate`

Swagger UI:
- `http://localhost:8000/docs`

## Docker
Build:
```powershell
docker build -t ai-interview-platform .
```
Run:
```powershell
docker run -p 8000:8000 --env-file .env ai-interview-platform
```

## Public Access Options
1. Render/Railway/Fly.io: deploy FastAPI container.
2. Azure App Service: deploy container and set env vars.
3. AWS ECS/Fargate: production with load balancer.

## Required Environment Variables
- `OPENAI_API_KEY` (optional but recommended for AI answer/explanations)
- `OPENAI_MODEL` (optional, default `gpt-4o-mini`)
- `DATABASE_URL` (default: `sqlite:///./ai_interview.db`, production: PostgreSQL URL)
- `JWT_SECRET_KEY` (required in production)
- `JWT_ALGORITHM` (default: `HS256`)
- `JWT_EXPIRE_MINUTES` (default: `120`)

## Auth Flow
1. Register via `/api/v1/auth/register` or login via `/api/v1/auth/login`.
2. Copy `access_token` from response.
3. Send header for protected endpoints:
   - `Authorization: Bearer <access_token>`
