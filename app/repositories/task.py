from typing import Annotated, Any
from fastapi import Depends
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.dependencies import PaginationParams
from app.models.enums import SortOrder, TaskSortBy, UserRole
from app.models.label import Label, TaskLabel
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.models.workspace import WorkspaceMember
from app.repositories.base import BaseRepository
from app.schemas.task import TaskFilterParams


class TaskRepository(BaseRepository[Task]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Task, session)

    async def create(self, **data: Any) -> Task:
        obj = self.model(**data)
        self.session.add(obj)
        await self.session.flush()
        stmt = (
            select(Task)
            .options(selectinload(Task.labels))
            .where(Task.id == obj.id)
        )
        loaded = await self.session.scalar(stmt)
        return loaded or obj

    async def update(self, obj: Task, data: dict[str, Any]) -> Task:
        for field, value in data.items():
            setattr(obj, field, value)
        await self.session.flush()
        stmt = (
            select(Task)
            .options(selectinload(Task.labels))
            .where(Task.id == obj.id)
            .execution_options(populate_existing=True)
        )
        loaded = await self.session.scalar(stmt)
        return loaded or obj

    async def get_filtered_tasks(
        self,
        *,
        current_user: User,
        pagination: PaginationParams,
        filters: TaskFilterParams,
    ) -> tuple[list[Task], int]:
        conditions: list[Any] = []
        if filters.q:
            pattern = f"%{filters.q}%"
            conditions.append(
                or_(
                    Task.title.ilike(pattern),
                    Task.description.ilike(pattern),
                )
            )
        if filters.project_id is not None:
            conditions.append(Task.project_id == filters.project_id)
        if filters.status:
            conditions.append(Task.status.in_(filters.status))
        if filters.priority:
            conditions.append(Task.priority.in_(filters.priority))
        if filters.assignee_id is not None:
            conditions.append(Task.assignee_id == filters.assignee_id)
        if filters.label_id is not None:
            conditions.append(Task.labels.any(Label.id == filters.label_id))
        if filters.due_from is not None:
            conditions.append(Task.due_date >= filters.due_from)
        if filters.due_to is not None:
            conditions.append(Task.due_date <= filters.due_to)

        if current_user.role != UserRole.ADMIN and filters.project_id is None:
            member_project_ids = (
                select(Project.id)
                .join(
                    WorkspaceMember,
                    WorkspaceMember.workspace_id == Project.workspace_id,
                )
                .where(WorkspaceMember.user_id == current_user.id)
            )
            conditions.append(
                or_(
                    Task.project_id.in_(member_project_ids),
                    (Task.project_id.is_(None))
                    & (
                        (Task.created_by == current_user.id)
                        | (Task.assignee_id == current_user.id)
                    ),
                )
            )

        count_stmt = select(func.count()).select_from(Task)
        list_stmt = select(Task).options(selectinload(Task.labels))
        if conditions:
            count_stmt = count_stmt.where(*conditions)
            list_stmt = list_stmt.where(*conditions)

        sort_column = self._get_sort_column(filters.sort_by)
        if filters.sort_order == SortOrder.DESC:
            primary_order = sort_column.desc()
        else:
            primary_order = sort_column.asc()

        total = await self.session.scalar(count_stmt)
        list_stmt = (
            list_stmt.order_by(primary_order, Task.id.asc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.scalars(list_stmt)
        return list(result.all()), total or 0

    def _get_sort_column(self, sort_by: TaskSortBy) -> Any:
        if sort_by == TaskSortBy.DUE_DATE:
            return Task.due_date
        if sort_by == TaskSortBy.PRIORITY:
            return Task.priority
        if sort_by == TaskSortBy.TITLE:
            return Task.title
        return Task.created_at

    async def is_workspace_member(
        self,
        workspace_id: int,
        user_id: int,
    ) -> bool:
        stmt = select(WorkspaceMember.user_id).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        return (await self.session.scalar(stmt)) is not None

    async def clear_task_labels(self, task_id: int) -> None:
        stmt = delete(TaskLabel).where(TaskLabel.task_id == task_id)
        await self.session.execute(stmt)
        await self.session.flush()


def get_task_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TaskRepository:
    return TaskRepository(session=session)
