from pydantic import Field

from app.core.constants import (
    COLOR_MAX_LENGTH,
    DEFAULT_LABEL_COLOR,
    LABEL_COLOR_PATTERN,
    LABEL_NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
)
from app.schemas.base import BaseSchema, BaseUpdateSchema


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
