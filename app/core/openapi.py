APP_VERSION = "1.0.0"

APP_DESCRIPTION = (
    "TaskHub REST API built with FastAPI, SQLAlchemy 2.x Async, Alembic, "
    "JWT Authentication, RBAC, Caching, and Background Tasks. "
    "Use the Authorize button with a Bearer access token obtained from POST /api/v1/auth/login."
)

OPENAPI_TAGS = [
    {
        "name": "system",
        "description": "Health check and service status endpoints.",
    },
    {
        "name": "auth",
        "description": "User registration, login, token refresh rotation, logout, and password change.",
    },
    {
        "name": "users",
        "description": "Current user profile and admin user management.",
    },
    {
        "name": "workspaces",
        "description": "Workspace CRUD and member role management.",
    },
    {
        "name": "projects",
        "description": "Project CRUD, archive, and unarchive operations.",
    },
    {
        "name": "labels",
        "description": "Project label management and task-label attachments.",
    },
    {
        "name": "tasks",
        "description": "Task CRUD, search, filtering, sorting, and pagination.",
    },
    {
        "name": "comments",
        "description": "Task comment CRUD with author and workspace owner permissions.",
    },
]
