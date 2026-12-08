# FastAPI TaskHub

TaskHub is a task and project management backend built with FastAPI, SQLAlchemy 2.x Async, Alembic, JWT Authentication, RBAC, Caching, Background Tasks, and Docker.

## Features
- Layered Architecture (`endpoints` -> `services` -> `repositories` -> `models`)
- JWT Authentication (Access & Refresh Token Rotation, Reuse Detection, Password Change Revocation)
- Role-Based Access Control (Global `ADMIN`/`MEMBER`, Workspace `OWNER`/`EDITOR`/`VIEWER`)
- Workspaces, Projects (Archive/Unarchive), Labels, Tasks, and Comments Management
- SQL Search, Multi-value Filtering, Sorting with `id` Tie-Breaker, Pagination, and In-memory TTL Caching
- FastAPI Background Tasks for user registration, task assignment, and comment notifications
- OpenAPI / Swagger UI (`/docs`) and ReDoc (`/redoc`)
- Docker and Docker Compose setup with PostgreSQL 16

## Local Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

## API Documentation
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health check: `http://localhost:8000/healthy`

## Run Tests
```bash
pytest -v
```

## Docker Setup
```bash
copy .env.example .env
docker compose up --build
```
