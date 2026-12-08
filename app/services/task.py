from typing import Annotated
from fastapi import Depends

from app.core.cache import cache, make_cache_key
from app.core.config import settings
from app.core.constants import WORKSPACE_READ_ROLES, WORKSPACE_WRITE_ROLES
from app.core.exceptions import UnprocessableEntityException
from app.core.messages import (
    ASSIGNEE_NOT_FOUND,
    ASSIGNEE_NOT_IN_WORKSPACE,
    PERSONAL_TASK_ASSIGNEE_INVALID,
)
from app.dependencies import (
    PaginationParams,
    TaskAccessContext,
    resolve_project_access,
)
from app.models.enums import UserRole
from app.models.project import Project
from app.models.user import User
from app.repositories.task import TaskRepository, get_task_repository
from app.repositories.user import UserRepository, get_user_repository
from app.schemas.base import calculate_total_pages
from app.schemas.task import (
    TaskCreate,
    TaskFilterParams,
    TaskListResponse,
    TaskResponse,
    TaskUpdate,
)


class TaskService:
    def __init__(
        self,
        repository: TaskRepository,
        user_repository: UserRepository,
    ) -> None:
        self.repository = repository
        self.user_repository = user_repository

    async def create_task(
        self,
        data: TaskCreate,
        current_user: User,
    ) -> TaskResponse:
        target_project: Project | None = None
        if data.project_id is not None:
            project_access = await resolve_project_access(
                data.project_id,
                current_user,
                self.repository.session,
                WORKSPACE_WRITE_ROLES,
                require_active=True,
            )
            target_project = project_access.project

        if data.assignee_id is not None:
            await self._validate_assignee(
                target_project=target_project,
                assignee_id=data.assignee_id,
                current_user=current_user,
            )

        task_dict = data.model_dump()
        task_dict["created_by"] = current_user.id
        created = await self.repository.create(**task_dict)
        cache.delete_prefix("tasks:")
        return TaskResponse.model_validate(created)

    async def list_tasks(
        self,
        *,
        current_user: User,
        pagination: PaginationParams,
        filters: TaskFilterParams,
    ) -> TaskListResponse:
        if filters.project_id is not None:
            await resolve_project_access(
                filters.project_id,
                current_user,
                self.repository.session,
                WORKSPACE_READ_ROLES,
                require_active=False,
            )

        cache_key = make_cache_key(
            "tasks",
            user_id=current_user.id,
            role=current_user.role.value,
            page=pagination.page,
            limit=pagination.limit,
            q=filters.q,
            status=filters.status,
            priority=filters.priority,
            assignee_id=filters.assignee_id,
            project_id=filters.project_id,
            label_id=filters.label_id,
            due_from=filters.due_from,
            due_to=filters.due_to,
            sort_by=filters.sort_by.value,
            sort_order=filters.sort_order.value,
        )
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        items, total = await self.repository.get_filtered_tasks(
            current_user=current_user,
            pagination=pagination,
            filters=filters,
        )
        response = TaskListResponse(
            items=[TaskResponse.model_validate(item) for item in items],
            total=total,
            page=pagination.page,
            limit=pagination.limit,
            total_pages=calculate_total_pages(total, pagination.limit),
        )
        cache.set(cache_key, response, settings.CACHE_TTL_SECONDS)
        return response

    async def get_task(self, access: TaskAccessContext) -> TaskResponse:
        return TaskResponse.model_validate(access.task)

    async def update_task(
        self,
        access: TaskAccessContext,
        data: TaskUpdate,
    ) -> TaskResponse:
        update_data = data.model_dump(exclude_unset=True)
        old_project_id = access.task.project_id
        target_project = access.project
        project_changed = False

        if "project_id" in update_data:
            new_project_id = update_data["project_id"]
            if new_project_id != old_project_id:
                project_changed = True
            if new_project_id is None:
                target_project = None
            else:
                new_proj_access = await resolve_project_access(
                    new_project_id,
                    access.current_user,
                    self.repository.session,
                    WORKSPACE_WRITE_ROLES,
                    require_active=True,
                )
                target_project = new_proj_access.project

        target_assignee_id = update_data.get("assignee_id", access.task.assignee_id)
        if target_assignee_id is not None:
            await self._validate_assignee(
                target_project=target_project,
                assignee_id=target_assignee_id,
                current_user=access.current_user,
            )

        if project_changed:
            await self.repository.clear_task_labels(access.task.id)

        updated = await self.repository.update(access.task, update_data)
        cache.delete_prefix("tasks:")
        return TaskResponse.model_validate(updated)

    async def delete_task(
        self,
        access: TaskAccessContext,
    ) -> None:
        await self.repository.delete(access.task)
        cache.delete_prefix("tasks:")

    async def _validate_assignee(
        self,
        *,
        target_project: Project | None,
        assignee_id: int,
        current_user: User,
    ) -> None:
        if target_project is not None:
            is_member = await self.repository.is_workspace_member(
                target_project.workspace_id,
                assignee_id,
            )
            if not is_member:
                raise UnprocessableEntityException(ASSIGNEE_NOT_IN_WORKSPACE)
            return

        assignee_user = await self.user_repository.get(assignee_id)
        if not assignee_user:
            raise UnprocessableEntityException(ASSIGNEE_NOT_FOUND)
        if current_user.role != UserRole.ADMIN and assignee_id != current_user.id:
            raise UnprocessableEntityException(PERSONAL_TASK_ASSIGNEE_INVALID)


def get_task_service(
    repository: Annotated[TaskRepository, Depends(get_task_repository)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> TaskService:
    return TaskService(
        repository=repository,
        user_repository=user_repository,
    )
