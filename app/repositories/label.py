from typing import Annotated
from fastapi import Depends
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.exceptions import ConflictException
from app.core.messages import LABEL_ALREADY_EXISTS, TASK_LABEL_ALREADY_ATTACHED
from app.dependencies import PaginationParams
from app.models.label import Label, TaskLabel
from app.models.task import Task
from app.repositories.base import BaseRepository


class LabelRepository(BaseRepository[Label]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Label, session)

    async def create_label(
        self,
        *,
        project_id: int,
        name: str,
        color: str,
    ) -> Label:
        label = Label(project_id=project_id, name=name, color=color)
        self.session.add(label)
        try:
            await self.session.flush()
            await self.session.refresh(label)
            return label
        except IntegrityError:
            await self.session.rollback()
            raise ConflictException(LABEL_ALREADY_EXISTS)

    async def list_labels(
        self,
        project_id: int,
        pagination: PaginationParams,
    ) -> tuple[list[Label], int]:
        count_stmt = (
            select(func.count())
            .select_from(Label)
            .where(Label.project_id == project_id)
        )
        total = await self.session.scalar(count_stmt)
        stmt = (
            select(Label)
            .where(Label.project_id == project_id)
            .order_by(Label.id.asc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all()), total or 0

    async def get_label_in_project(
        self,
        project_id: int,
        label_id: int,
    ) -> Label | None:
        stmt = select(Label).where(
            Label.id == label_id,
            Label.project_id == project_id,
        )
        return await self.session.scalar(stmt)

    async def update_label(
        self,
        label: Label,
        data: dict[str, object],
    ) -> Label:
        for field, value in data.items():
            setattr(label, field, value)
        try:
            await self.session.flush()
            await self.session.refresh(label)
            return label
        except IntegrityError:
            await self.session.rollback()
            raise ConflictException(LABEL_ALREADY_EXISTS)

    async def delete_label(self, label: Label) -> None:
        await self.session.delete(label)
        await self.session.flush()

    async def list_task_labels(
        self,
        task_id: int,
        pagination: PaginationParams,
    ) -> tuple[list[Label], int]:
        count_stmt = (
            select(func.count())
            .select_from(Label)
            .join(TaskLabel, TaskLabel.label_id == Label.id)
            .where(TaskLabel.task_id == task_id)
        )
        total = await self.session.scalar(count_stmt)
        stmt = (
            select(Label)
            .join(TaskLabel, TaskLabel.label_id == Label.id)
            .where(TaskLabel.task_id == task_id)
            .order_by(Label.id.asc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all()), total or 0

    async def attach_label(self, task_id: int, label_id: int) -> Task:
        link = TaskLabel(task_id=task_id, label_id=label_id)
        self.session.add(link)
        try:
            await self.session.flush()
        except IntegrityError:
            await self.session.rollback()
            raise ConflictException(TASK_LABEL_ALREADY_ATTACHED)

        stmt = (
            select(Task)
            .options(selectinload(Task.labels))
            .where(Task.id == task_id)
            .execution_options(populate_existing=True)
        )
        task = await self.session.scalar(stmt)
        assert task is not None
        return task

    async def detach_label(self, task_id: int, label_id: int) -> bool:
        stmt = delete(TaskLabel).where(
            TaskLabel.task_id == task_id,
            TaskLabel.label_id == label_id,
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return (result.rowcount or 0) > 0


def get_label_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> LabelRepository:
    return LabelRepository(session=session)
