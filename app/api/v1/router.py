from fastapi import APIRouter
from app.api.v1.endpoints import auth, comment, label, task, users, workspace

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(workspace.router, prefix="/workspaces", tags=["workspaces"])
api_router.include_router(
    workspace.projects_router,
    prefix="/projects",
    tags=["projects"],
)
api_router.include_router(
    label.project_labels_router,
    prefix="/projects",
    tags=["labels"],
)
api_router.include_router(task.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(
    label.task_labels_router,
    prefix="/tasks",
    tags=["labels"],
)
api_router.include_router(
    comment.task_comments_router,
    prefix="/tasks",
    tags=["comments"],
)
api_router.include_router(
    comment.comments_router,
    prefix="/comments",
    tags=["comments"],
)
