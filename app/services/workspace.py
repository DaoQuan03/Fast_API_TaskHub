from typing import Annotated
from fastapi import Depends

from app.core.constants import DEFAULT_LIMIT, DEFAULT_PAGE
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.messages import (
    CANNOT_REMOVE_OR_DEMOTE_WORKSPACE_OWNER,
    USER_NOT_FOUND,
    WORKSPACE_MEMBER_NOT_FOUND,
)
from app.models.user import User
from app.models.workspace import Workspace
from app.repositories.user import UserRepository, get_user_repository
from app.repositories.workspace import WorkspaceRepository, get_workspace_repository
from app.schemas.workspace import (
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
        return WorkspaceResponse.model_validate(workspace)

    async def list_workspaces(
        self,
        current_user: User,
        *,
        page: int = DEFAULT_PAGE,
        limit: int = DEFAULT_LIMIT,
    ) -> WorkspaceListResponse:
        items, total = await self.repository.get_multi_for_user(
            current_user.id,
            page=page,
            limit=limit,
        )
        return WorkspaceListResponse(
            items=[WorkspaceResponse.model_validate(item) for item in items],
            total=total,
        )

    async def get_workspace(self, workspace: Workspace) -> WorkspaceResponse:
        return WorkspaceResponse.model_validate(workspace)

    async def update_workspace(
        self,
        workspace: Workspace,
        data: WorkspaceUpdate,
    ) -> WorkspaceResponse:
        update_data = data.model_dump(exclude_unset=True)
        updated = await self.repository.update(workspace, update_data)
        return WorkspaceResponse.model_validate(updated)

    async def delete_workspace(self, workspace: Workspace) -> None:
        await self.repository.delete(workspace)

    async def list_members(
        self,
        workspace: Workspace,
        *,
        page: int = DEFAULT_PAGE,
        limit: int = DEFAULT_LIMIT,
    ) -> WorkspaceMemberListResponse:
        items, total = await self.repository.list_members(
            workspace.id,
            page=page,
            limit=limit,
        )
        return WorkspaceMemberListResponse(
            items=[WorkspaceMemberResponse.model_validate(item) for item in items],
            total=total,
        )

    async def add_member(
        self,
        workspace: Workspace,
        data: WorkspaceMemberCreate,
    ) -> WorkspaceMemberResponse:
        target_user = await self.user_repository.get(data.user_id)
        if not target_user:
            raise NotFoundException(USER_NOT_FOUND.format(user_id=data.user_id))

        member = await self.repository.add_member(
            workspace_id=workspace.id,
            user_id=data.user_id,
            role=data.role,
        )
        return WorkspaceMemberResponse.model_validate(member)

    async def update_member_role(
        self,
        workspace: Workspace,
        target_user_id: int,
        data: WorkspaceMemberUpdate,
    ) -> WorkspaceMemberResponse:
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
        workspace: Workspace,
        target_user_id: int,
    ) -> None:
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


def get_workspace_service(
    repository: Annotated[WorkspaceRepository, Depends(get_workspace_repository)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> WorkspaceService:
    return WorkspaceService(
        repository=repository,
        user_repository=user_repository,
    )
