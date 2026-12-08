import re
from pydantic import Field, field_validator

from app.core.constants import (
    DEFAULT_LABEL_COLOR,
    LABEL_COLOR_PATTERN,
    LABEL_NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
)
from app.core.messages import INVALID_LABEL_COLOR
from app.schemas.base import BaseSchema, BaseUpdateSchema


def validate_hex_color(value: str | None) -> str | None:
    if value is None:
        return None
    if not re.fullmatch(LABEL_COLOR_PATTERN, value):
        raise ValueError(INVALID_LABEL_COLOR)
    return value


class LabelCreate(BaseSchema):
    name: str = Field(
        ...,
        min_length=NAME_MIN_LENGTH,
        max_length=LABEL_NAME_MAX_LENGTH,
    )
    color: str = Field(default=DEFAULT_LABEL_COLOR)

    @field_validator("color")
    @classmethod
    def check_color(cls, value: str) -> str:
        checked = validate_hex_color(value)
        return checked if checked is not None else DEFAULT_LABEL_COLOR


class LabelUpdate(BaseUpdateSchema):
    non_nullable_fields = ("name", "color")

    name: str | None = Field(
        default=None,
        min_length=NAME_MIN_LENGTH,
        max_length=LABEL_NAME_MAX_LENGTH,
    )
    color: str | None = None

    @field_validator("color")
    @classmethod
    def check_color(cls, value: str | None) -> str | None:
        return validate_hex_color(value)


class LabelResponse(BaseSchema):
    id: int
    project_id: int
    name: str
    color: str


class LabelListResponse(BaseSchema):
    items: list[LabelResponse]
    total: int
