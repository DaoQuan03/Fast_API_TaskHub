from typing import Annotated
from fastapi import Depends

from app.core.cache import cache, make_cache_key
from app.core.config import settings
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.messages import (
    CANNOT_REMOVE_OR_DEMOTE_WORKSPACE_OWNER,
    USER_NOT_FOUND,
    WORKSPACE_MEMBER_NOT_FOUND,
)
from app.dependencies import (
    PaginationParams,
    ProjectAccessContext,
    WorkspaceAccessContext,
)
from app.models.enums import ProjectStatus
from app.models.user import User
from app.repositories.user import UserRepository, get_user_repository
from app.repositories.workspace import WorkspaceRepository, get_workspace_repository
from app.schemas.base import calculate_total_pages
from app.schemas.workspace import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
    WorkspaceCreate,
    WorkspaceListResponse,
    WorkspaceMemberCreate,
    WorkspaceMemberListResponse,
    WorkspaceMemberResponse,
    WorkspaceMemberUpdate,
    WorkspaceResponse,
    WorkspaceUpdate,
)


class WorkspaceService:
    def __init__(
        self,
        repository: WorkspaceRepository,
        user_repository: UserRepository,
    ) -> None:
        self.repository = repository
        self.user_repository = user_repository

    async def create_workspace(
        self,
        data: WorkspaceCreate,
        current_user: User,
    ) -> WorkspaceResponse:
        workspace = await self.repository.create_with_owner(
            name=data.name,
            owner_id=current_user.id,
        )
        cache.delete_prefix("workspaces:")
        return WorkspaceResponse.model_validate(workspace)

    async def list_workspaces(
        self,
        current_user: User,
        pagination: PaginationParams,
        *,
        q: str | None = None,
    ) -> WorkspaceListResponse:
        cache_key = make_cache_key(
            "workspaces",
            user_id=current_user.id,
            page=pagination.page,
            limit=pagination.limit,
            q=q,
        )
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        items, total = await self.repository.get_multi_for_user(
            current_user.id,
            pagination=pagination,
            q=q,
        )
        response = WorkspaceListResponse(
            items=[WorkspaceResponse.model_validate(item) for item in items],
            total=total,
            page=pagination.page,
            limit=pagination.limit,
            total_pages=calculate_total_pages(total, pagination.limit),
        )
        cache.set(cache_key, response, settings.CACHE_TTL_SECONDS)
        return response

    async def get_workspace(
        self,
        access: WorkspaceAccessContext,
    ) -> WorkspaceResponse:
        return WorkspaceResponse.model_validate(access.workspace)

    async def update_workspace(
        self,
        access: WorkspaceAccessContext,
        data: WorkspaceUpdate,
    ) -> WorkspaceResponse:
        update_data = data.model_dump(exclude_unset=True)
        updated = await self.repository.update(access.workspace, update_data)
        cache.delete_prefix("workspaces:")
        return WorkspaceResponse.model_validate(updated)

    async def delete_workspace(
        self,
        access: WorkspaceAccessContext,
    ) -> None:
        await self.repository.delete(access.workspace)
        cache.delete_prefix("workspaces:")
        cache.delete_prefix("projects:")
        cache.delete_prefix("tasks:")

    async def list_members(
        self,
        access: WorkspaceAccessContext,
        pagination: PaginationParams,
    ) -> WorkspaceMemberListResponse:
        items, total = await self.repository.list_members(
            access.workspace.id,
            pagination=pagination,
        )
        return WorkspaceMemberListResponse(
            items=[WorkspaceMemberResponse.model_validate(item) for item in items],
            total=total,
            page=pagination.page,
            limit=pagination.limit,
            total_pages=calculate_total_pages(total, pagination.limit),
        )

    async def add_member(
        self,
        access: WorkspaceAccessContext,
        data: WorkspaceMemberCreate,
    ) -> WorkspaceMemberResponse:
        target_user = await self.user_repository.get(data.user_id)
        if not target_user:
            raise NotFoundException(USER_NOT_FOUND.format(user_id=data.user_id))

        member = await self.repository.add_member(
            workspace_id=access.workspace.id,
            user_id=data.user_id,
            role=data.role,
        )
        cache.delete_prefix("workspaces:")
        cache.delete_prefix("tasks:")
        return WorkspaceMemberResponse.model_validate(member)

    async def update_member_role(
        self,
        access: WorkspaceAccessContext,
        target_user_id: int,
        data: WorkspaceMemberUpdate,
    ) -> WorkspaceMemberResponse:
        workspace = access.workspace
        if workspace.owner_id == target_user_id:
            raise BadRequestException(CANNOT_REMOVE_OR_DEMOTE_WORKSPACE_OWNER)

        member = await self.repository.get_member(workspace.id, target_user_id)
        if not member:
            raise NotFoundException(
                WORKSPACE_MEMBER_NOT_FOUND.format(
                    user_id=target_user_id,
                    workspace_id=workspace.id,
                )
            )

        updated = await self.repository.update_member_role(member, data.role)
        return WorkspaceMemberResponse.model_validate(updated)

    async def remove_member(
        self,
        access: WorkspaceAccessContext,
        target_user_id: int,
    ) -> None:
        workspace = access.workspace
        if workspace.owner_id == target_user_id:
            raise BadRequestException(CANNOT_REMOVE_OR_DEMOTE_WORKSPACE_OWNER)

        member = await self.repository.get_member(workspace.id, target_user_id)
        if not member:
            raise NotFoundException(
                WORKSPACE_MEMBER_NOT_FOUND.format(
                    user_id=target_user_id,
                    workspace_id=workspace.id,
                )
            )

        await self.repository.remove_member(member)
        cache.delete_prefix("workspaces:")
        cache.delete_prefix("tasks:")

    async def create_project(
        self,
        access: WorkspaceAccessContext,
        data: ProjectCreate,
    ) -> ProjectResponse:
        project = await self.repository.create_project(
            workspace_id=access.workspace.id,
            name=data.name,
            description=data.description,
        )
        cache.delete_prefix("projects:")
        return ProjectResponse.model_validate(project)

    async def list_projects(
        self,
        access: WorkspaceAccessContext,
        pagination: PaginationParams,
        *,
        q: str | None = None,
        status: ProjectStatus | None = None,
    ) -> ProjectListResponse:
        cache_key = make_cache_key(
            "projects",
            workspace_id=access.workspace.id,
            page=pagination.page,
            limit=pagination.limit,
            q=q,
            status=status.value if status is not None else None,
        )
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        items, total = await self.repository.list_projects(
            access.workspace.id,
            pagination=pagination,
            q=q,
            status=status,
        )
        response = ProjectListResponse(
            items=[ProjectResponse.model_validate(item) for item in items],
            total=total,
            page=pagination.page,
            limit=pagination.limit,
            total_pages=calculate_total_pages(total, pagination.limit),
        )
        cache.set(cache_key, response, settings.CACHE_TTL_SECONDS)
        return response

    async def get_project(
        self,
        access: ProjectAccessContext,
    ) -> ProjectResponse:
        return ProjectResponse.model_validate(access.project)

    async def update_project(
        self,
        access: ProjectAccessContext,
        data: ProjectUpdate,
    ) -> ProjectResponse:
        update_data = data.model_dump(exclude_unset=True)
        updated = await self.repository.update_project(access.project, update_data)
        cache.delete_prefix("projects:")
        return ProjectResponse.model_validate(updated)

    async def set_project_status(
        self,
        access: ProjectAccessContext,
        status: ProjectStatus,
    ) -> ProjectResponse:
        updated = await self.repository.update_project(
            access.project,
            {"status": status},
        )
        cache.delete_prefix("projects:")
        return ProjectResponse.model_validate(updated)

    async def delete_project(
        self,
        access: ProjectAccessContext,
    ) -> None:
        await self.repository.delete_project(access.project)
        cache.delete_prefix("projects:")
        cache.delete_prefix("tasks:")


def get_workspace_service(
    repository: Annotated[WorkspaceRepository, Depends(get_workspace_repository)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> WorkspaceService:
    return WorkspaceService(
        repository=repository,
        user_repository=user_repository,
    )
