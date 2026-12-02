from datetime import datetime
from typing import Literal
from pydantic import Field, PositiveInt

from app.core.constants import (
    DEFAULT_LIMIT,
    DEFAULT_PAGE,
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
)
from app.models.enums import ProjectStatus, WorkspaceRole
from app.schemas.base import BaseSchema, BaseUpdateSchema

AssignableWorkspaceRole = Literal[WorkspaceRole.EDITOR, WorkspaceRole.VIEWER]


class WorkspaceBase(BaseSchema):
    name: str = Field(
        ...,
        min_length=NAME_MIN_LENGTH,
        max_length=NAME_MAX_LENGTH,
    )


class WorkspaceCreate(WorkspaceBase):
    pass


class WorkspaceUpdate(BaseUpdateSchema):
    non_nullable_fields = ("name",)

    name: str | None = Field(
        default=None,
        min_length=NAME_MIN_LENGTH,
        max_length=NAME_MAX_LENGTH,
    )


class WorkspaceResponse(WorkspaceBase):
    id: int
    owner_id: int
    created_at: datetime


class WorkspaceListResponse(BaseSchema):
    items: list[WorkspaceResponse]
    total: int
    page: int = DEFAULT_PAGE
    limit: int = DEFAULT_LIMIT
    total_pages: int = 0


class WorkspaceMemberCreate(BaseSchema):
    user_id: PositiveInt
    role: AssignableWorkspaceRole = Field(default=WorkspaceRole.VIEWER)


class WorkspaceMemberUpdate(BaseUpdateSchema):
    non_nullable_fields = ("role",)

    role: AssignableWorkspaceRole


class WorkspaceMemberResponse(BaseSchema):
    workspace_id: int
    user_id: int
    role: WorkspaceRole


class WorkspaceMemberListResponse(BaseSchema):
    items: list[WorkspaceMemberResponse]
    total: int
    page: int = DEFAULT_PAGE
    limit: int = DEFAULT_LIMIT
    total_pages: int = 0


class ProjectCreate(BaseSchema):
    name: str = Field(
        ...,
        min_length=NAME_MIN_LENGTH,
        max_length=NAME_MAX_LENGTH,
    )
    description: str | None = None


class ProjectUpdate(BaseUpdateSchema):
    non_nullable_fields = ("name",)

    name: str | None = Field(
        default=None,
        min_length=NAME_MIN_LENGTH,
        max_length=NAME_MAX_LENGTH,
    )
    description: str | None = None


class ProjectResponse(BaseSchema):
    id: int
    workspace_id: int
    name: str
    description: str | None = None
    status: ProjectStatus
    created_at: datetime


class ProjectListResponse(BaseSchema):
    items: list[ProjectResponse]
    total: int
    page: int = DEFAULT_PAGE
    limit: int = DEFAULT_LIMIT
    total_pages: int = 0
