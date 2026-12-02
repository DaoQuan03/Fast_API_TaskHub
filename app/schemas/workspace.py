from datetime import datetime
from typing import Literal
from pydantic import Field, PositiveInt

from app.core.constants import (
    COLOR_MAX_LENGTH,
    DEFAULT_LABEL_COLOR,
    LABEL_COLOR_PATTERN,
    LABEL_NAME_MAX_LENGTH,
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


class LabelCreate(BaseSchema):
    name: str = Field(
        ...,
        min_length=NAME_MIN_LENGTH,
        max_length=LABEL_NAME_MAX_LENGTH,
    )
    color: str = Field(
        default=DEFAULT_LABEL_COLOR,
        min_length=NAME_MIN_LENGTH,
        max_length=COLOR_MAX_LENGTH,
        pattern=LABEL_COLOR_PATTERN,
    )


class LabelUpdate(BaseUpdateSchema):
    non_nullable_fields = ("name", "color")

    name: str | None = Field(
        default=None,
        min_length=NAME_MIN_LENGTH,
        max_length=LABEL_NAME_MAX_LENGTH,
    )
    color: str | None = Field(
        default=None,
        min_length=NAME_MIN_LENGTH,
        max_length=COLOR_MAX_LENGTH,
        pattern=LABEL_COLOR_PATTERN,
    )


class LabelResponse(BaseSchema):
    id: int
    project_id: int
    name: str
    color: str


class LabelListResponse(BaseSchema):
    items: list[LabelResponse]
    total: int
