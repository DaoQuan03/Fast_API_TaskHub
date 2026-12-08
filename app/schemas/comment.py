from datetime import datetime
from pydantic import Field

from app.core.constants import COMMENT_MAX_LENGTH, NON_EMPTY_STR_MIN_LENGTH
from app.schemas.base import BaseSchema, BaseUpdateSchema


class CommentCreate(BaseSchema):
    content: str = Field(
        ...,
        min_length=NON_EMPTY_STR_MIN_LENGTH,
        max_length=COMMENT_MAX_LENGTH,
    )


class CommentUpdate(BaseUpdateSchema):
    non_nullable_fields = ("content",)

    content: str = Field(
        ...,
        min_length=NON_EMPTY_STR_MIN_LENGTH,
        max_length=COMMENT_MAX_LENGTH,
    )


class CommentResponse(BaseSchema):
    id: int
    task_id: int
    author_id: int
    content: str
    created_at: datetime


class CommentListResponse(BaseSchema):
    items: list[CommentResponse]
    total: int
