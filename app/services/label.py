from typing import Annotated
from fastapi import Depends

from app.core.cache import cache
from app.core.exceptions import NotFoundException, UnprocessableEntityException
from app.core.messages import (
    LABEL_NOT_FOUND,
    LABEL_NOT_IN_PROJECT,
    TASK_LABEL_NOT_FOUND,
)
from app.dependencies import (
    PaginationParams,
    ProjectAccessContext,
    TaskAccessContext,
)
from app.repositories.label import LabelRepository, get_label_repository
from app.schemas.label import (
    LabelCreate,
    LabelListResponse,
    LabelResponse,
    LabelUpdate,
)
from app.schemas.task import TaskResponse


class LabelService:
    def __init__(self, repository: LabelRepository) -> None:
        self.repository = repository

    async def create_label(
        self,
        access: ProjectAccessContext,
        data: LabelCreate,
    ) -> LabelResponse:
        label = await self.repository.create_label(
            project_id=access.project.id,
            name=data.name,
            color=data.color,
        )
        return LabelResponse.model_validate(label)

    async def list_labels(
        self,
        access: ProjectAccessContext,
        pagination: PaginationParams,
    ) -> LabelListResponse:
        items, total = await self.repository.list_labels(
            access.project.id,
            pagination=pagination,
        )
        return LabelListResponse(
            items=[LabelResponse.model_validate(item) for item in items],
            total=total,
        )

    async def get_label(
        self,
        access: ProjectAccessContext,
        label_id: int,
    ) -> LabelResponse:
        label = await self.repository.get_label_in_project(
            access.project.id,
            label_id,
        )
        if not label:
            raise NotFoundException(LABEL_NOT_FOUND.format(label_id=label_id))
        return LabelResponse.model_validate(label)

    async def update_label(
        self,
        access: ProjectAccessContext,
        label_id: int,
        data: LabelUpdate,
    ) -> LabelResponse:
        label = await self.repository.get_label_in_project(
            access.project.id,
            label_id,
        )
        if not label:
            raise NotFoundException(LABEL_NOT_FOUND.format(label_id=label_id))
        update_data = data.model_dump(exclude_unset=True)
        updated = await self.repository.update_label(label, update_data)
        cache.delete_prefix("tasks:")
        return LabelResponse.model_validate(updated)

    async def delete_label(
        self,
        access: ProjectAccessContext,
        label_id: int,
    ) -> None:
        label = await self.repository.get_label_in_project(
            access.project.id,
            label_id,
        )
        if not label:
            raise NotFoundException(LABEL_NOT_FOUND.format(label_id=label_id))
        await self.repository.delete_label(label)
        cache.delete_prefix("tasks:")

    async def list_task_labels(
        self,
        access: TaskAccessContext,
        pagination: PaginationParams,
    ) -> LabelListResponse:
        items, total = await self.repository.list_task_labels(
            access.task.id,
            pagination=pagination,
        )
        return LabelListResponse(
            items=[LabelResponse.model_validate(item) for item in items],
            total=total,
        )

    async def attach_label(
        self,
        access: TaskAccessContext,
        label_id: int,
    ) -> TaskResponse:
        label = await self.repository.get(label_id)
        if not label:
            raise NotFoundException(LABEL_NOT_FOUND.format(label_id=label_id))

        if access.task.project_id is None or label.project_id != access.task.project_id:
            raise UnprocessableEntityException(LABEL_NOT_IN_PROJECT)

        updated_task = await self.repository.attach_label(access.task.id, label_id)
        cache.delete_prefix("tasks:")
        return TaskResponse.model_validate(updated_task)

    async def detach_label(
        self,
        access: TaskAccessContext,
        label_id: int,
    ) -> None:
        removed = await self.repository.detach_label(access.task.id, label_id)
        if not removed:
            raise NotFoundException(
                TASK_LABEL_NOT_FOUND.format(
                    label_id=label_id,
                    task_id=access.task.id,
                )
            )
        cache.delete_prefix("tasks:")


def get_label_service(
    repository: Annotated[LabelRepository, Depends(get_label_repository)],
) -> LabelService:
    return LabelService(repository=repository)
