from typing import Annotated
from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import PaginationParams
from app.models.comment import Comment
from app.repositories.base import BaseRepository


class CommentRepository(BaseRepository[Comment]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Comment, session)

    async def create_comment(
        self,
        *,
        task_id: int,
        author_id: int,
        content: str,
    ) -> Comment:
        comment = Comment(
            task_id=task_id,
            author_id=author_id,
            content=content,
        )
        self.session.add(comment)
        await self.session.flush()
        await self.session.refresh(comment)
        return comment

    async def list_comments(
        self,
        task_id: int,
        pagination: PaginationParams,
    ) -> tuple[list[Comment], int]:
        count_stmt = (
            select(func.count())
            .select_from(Comment)
            .where(Comment.task_id == task_id)
        )
        total = await self.session.scalar(count_stmt)
        stmt = (
            select(Comment)
            .where(Comment.task_id == task_id)
            .order_by(Comment.created_at.asc(), Comment.id.asc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all()), total or 0

    async def update_comment(
        self,
        comment: Comment,
        content: str,
    ) -> Comment:
        comment.content = content
        await self.session.flush()
        await self.session.refresh(comment)
        return comment

    async def delete_comment(self, comment: Comment) -> None:
        await self.session.delete(comment)
        await self.session.flush()


def get_comment_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> CommentRepository:
    return CommentRepository(session=session)
