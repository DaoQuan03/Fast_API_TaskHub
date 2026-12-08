from typing import ClassVar
from pydantic import BaseModel, ConfigDict, model_validator

from app.core.messages import FIELD_CANNOT_BE_NULL


class BaseSchema(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        from_attributes=True,
    )


class BaseUpdateSchema(BaseSchema):
    non_nullable_fields: ClassVar[tuple[str, ...]] = ()

    @model_validator(mode="before")
    @classmethod
    def reject_null_for_non_nullable_fields(cls, data: object) -> object:
        if isinstance(data, dict):
            for field in cls.non_nullable_fields:
                if field in data and data[field] is None:
                    raise ValueError(FIELD_CANNOT_BE_NULL.format(field=field))
        return data
