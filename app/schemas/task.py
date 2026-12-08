from datetime import datetime, timezone
from pydantic import Field, PositiveInt, field_validator

from app.core.constants import (
    DEFAULT_LIMIT,
    DEFAULT_PAGE,
    SEARCH_QUERY_MAX_LENGTH,
    TASK_TITLE_MAX_LENGTH,
    TASK_TITLE_MIN_LENGTH,
)
from app.core.messages import DUE_DATE_IN_PAST
from app.models.enums import SortOrder, TaskPriority, TaskSortBy, TaskStatus
from app.schemas.base import BaseSchema, BaseUpdateSchema
from app.schemas.label import LabelResponse


def _validate_due_date_not_past(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    now = datetime.now(timezone.utc)
    compare_val = (
        value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
    )
    if compare_val < now:
        raise ValueError(DUE_DATE_IN_PAST)
    return value


class TaskBase(BaseSchema):
    title: str = Field(
        ...,
        min_length=TASK_TITLE_MIN_LENGTH,
        max_length=TASK_TITLE_MAX_LENGTH,
    )
    description: str | None = None
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM)
    due_date: datetime | None = None
    project_id: PositiveInt | None = None
    assignee_id: PositiveInt | None = None


class TaskCreate(TaskBase):
    @field_validator("due_date")
    @classmethod
    def check_due_date(cls, value: datetime | None) -> datetime | None:
        return _validate_due_date_not_past(value)


class TaskUpdate(BaseUpdateSchema):
    non_nullable_fields = ("title", "status", "priority")

    title: str | None = Field(
        default=None,
        min_length=TASK_TITLE_MIN_LENGTH,
        max_length=TASK_TITLE_MAX_LENGTH,
    )
    description: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: datetime | None = None
    assignee_id: PositiveInt | None = None
    project_id: PositiveInt | None = None

    @field_validator("due_date")
    @classmethod
    def check_due_date(cls, value: datetime | None) -> datetime | None:
        return _validate_due_date_not_past(value)


class TaskResponse(TaskBase):
    id: int
    status: TaskStatus = Field(default=TaskStatus.TODO)
    created_by: int | None = None
    created_at: datetime
    labels: list[LabelResponse] = Field(default_factory=list)


class TaskListResponse(BaseSchema):
    items: list[TaskResponse]
    total: int
    page: int = DEFAULT_PAGE
    limit: int = DEFAULT_LIMIT
    total_pages: int = 0


class TaskFilterParams(BaseSchema):
    q: str | None = Field(default=None, max_length=SEARCH_QUERY_MAX_LENGTH)
    status: list[TaskStatus] | None = None
    priority: list[TaskPriority] | None = None
    assignee_id: PositiveInt | None = None
    project_id: PositiveInt | None = None
    label_id: PositiveInt | None = None
    due_from: datetime | None = None
    due_to: datetime | None = None
    sort_by: TaskSortBy = TaskSortBy.CREATED_AT
    sort_order: SortOrder = SortOrder.ASC
