from typing import Annotated
from fastapi import APIRouter, BackgroundTasks, Depends, status

from app.dependencies import (
    CommentModifyDep,
    CommentReadDep,
    PaginationDep,
    TaskReadDep,
    TaskWriteActiveDep,
)
from app.schemas.comment import (
    CommentCreate,
    CommentListResponse,
    CommentResponse,
    CommentUpdate,
)
from app.services.background import notify_comment_added
from app.services.comment import CommentService, get_comment_service

task_comments_router = APIRouter()
comments_router = APIRouter()

CommentServiceDep = Annotated[CommentService, Depends(get_comment_service)]

AUTH_RESPONSES = {
    status.HTTP_401_UNAUTHORIZED: {"description": "Unauthorized"},
}
ACCESS_RESPONSES = {
    **AUTH_RESPONSES,
    status.HTTP_403_FORBIDDEN: {"description": "Forbidden"},
    status.HTTP_404_NOT_FOUND: {"description": "Resource not found"},
}
WRITE_RESPONSES = {
    **ACCESS_RESPONSES,
    status.HTTP_409_CONFLICT: {"description": "Project is archived"},
    status.HTTP_422_UNPROCESSABLE_ENTITY: {"description": "Validation error"},
}


@task_comments_router.post(
    "/{task_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a comment to a task",
    responses={
        status.HTTP_201_CREATED: {"description": "Comment created successfully"},
        **WRITE_RESPONSES,
    },
)
async def create_comment(
    data: CommentCreate,
    background_tasks: BackgroundTasks,
    access: TaskWriteActiveDep,
    service: CommentServiceDep,
) -> CommentResponse:
    comment = await service.create_comment(access, data)
    background_tasks.add_task(
        notify_comment_added,
        comment.task_id,
        comment.id,
        comment.author_id,
    )
    return comment


@task_comments_router.get(
    "/{task_id}/comments",
    response_model=CommentListResponse,
    summary="List comments of a task",
    responses={
        status.HTTP_200_OK: {"description": "Comments retrieved successfully"},
        **ACCESS_RESPONSES,
    },
)
async def list_comments(
    access: TaskReadDep,
    pagination: PaginationDep,
    service: CommentServiceDep,
) -> CommentListResponse:
    return await service.list_comments(access, pagination=pagination)


@comments_router.get(
    "/{comment_id}",
    response_model=CommentResponse,
    summary="Get comment details by ID",
    responses={
        status.HTTP_200_OK: {"description": "Comment retrieved successfully"},
        **ACCESS_RESPONSES,
    },
)
async def get_comment(
    access: CommentReadDep,
    service: CommentServiceDep,
) -> CommentResponse:
    return await service.get_comment(access)


@comments_router.patch(
    "/{comment_id}",
    response_model=CommentResponse,
    summary="Update a comment by ID (Author or Workspace Owner/Admin)",
    responses={
        status.HTTP_200_OK: {"description": "Comment updated successfully"},
        **WRITE_RESPONSES,
    },
)
async def update_comment(
    data: CommentUpdate,
    access: CommentModifyDep,
    service: CommentServiceDep,
) -> CommentResponse:
    return await service.update_comment(access, data)


@comments_router.delete(
    "/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a comment by ID (Author or Workspace Owner/Admin)",
    responses={
        status.HTTP_204_NO_CONTENT: {"description": "Comment deleted successfully"},
        **WRITE_RESPONSES,
    },
)
async def delete_comment(
    access: CommentModifyDep,
    service: CommentServiceDep,
) -> None:
    await service.delete_comment(access)
