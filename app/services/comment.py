from typing import Annotated
from fastapi import Depends

from app.dependencies import (
    CommentAccessContext,
    PaginationParams,
    TaskAccessContext,
)
from app.repositories.comment import CommentRepository, get_comment_repository
from app.schemas.comment import (
    CommentCreate,
    CommentListResponse,
    CommentResponse,
    CommentUpdate,
)


class CommentService:
    def __init__(self, repository: CommentRepository) -> None:
        self.repository = repository

    async def create_comment(
        self,
        access: TaskAccessContext,
        data: CommentCreate,
    ) -> CommentResponse:
        comment = await self.repository.create_comment(
            task_id=access.task.id,
            author_id=access.current_user.id,
            content=data.content,
        )
        return CommentResponse.model_validate(comment)

    async def list_comments(
        self,
        access: TaskAccessContext,
        pagination: PaginationParams,
    ) -> CommentListResponse:
        items, total = await self.repository.list_comments(
            access.task.id,
            pagination=pagination,
        )
        return CommentListResponse(
            items=[CommentResponse.model_validate(item) for item in items],
            total=total,
        )

    async def get_comment(
        self,
        access: CommentAccessContext,
    ) -> CommentResponse:
        return CommentResponse.model_validate(access.comment)

    async def update_comment(
        self,
        access: CommentAccessContext,
        data: CommentUpdate,
    ) -> CommentResponse:
        updated = await self.repository.update_comment(
            access.comment,
            data.content,
        )
        return CommentResponse.model_validate(updated)

    async def delete_comment(
        self,
        access: CommentAccessContext,
    ) -> None:
        await self.repository.delete_comment(access.comment)


def get_comment_service(
    repository: Annotated[CommentRepository, Depends(get_comment_repository)],
) -> CommentService:
    return CommentService(repository=repository)
