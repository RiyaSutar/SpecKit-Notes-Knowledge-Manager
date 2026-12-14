"""Validated on-disk and in-memory note records."""

from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr, field_validator, model_validator


class Note(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    id: StrictStr = Field(frozen=True)
    title: StrictStr
    content: StrictStr
    created_at: datetime = Field(frozen=True)
    category: StrictStr | None = None
    tags: list[StrictStr] = Field(default_factory=list)
    is_favourite: StrictBool = False

    @field_validator("id")
    @classmethod
    def valid_id(cls, value: str) -> str:
        UUID(value)
        return value

    @field_validator("title", "content")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value

    @field_validator("created_at")
    @classmethod
    def utc_time(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() != timedelta(0):
            raise ValueError("must be a UTC timestamp")
        return value

    @field_validator("created_at", mode="before")
    @classmethod
    def timestamp_type(cls, value: object) -> object:
        if not isinstance(value, (str, datetime)):
            raise ValueError("must be an ISO 8601 timestamp")
        if isinstance(value, str):
            if not any(separator in value for separator in ("T", "t", " ")):
                raise ValueError("must be an ISO 8601 timestamp")
            try:
                datetime.fromisoformat(value)
            except ValueError as error:
                raise ValueError("must be an ISO 8601 timestamp") from error
        return value

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        labels = [tag.strip() for tag in value]
        if any(not label for label in labels) or len(set(labels)) != len(labels):
            raise ValueError("tags must be distinct and nonblank")
        return labels


class Collection(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    schema_version: Literal[1]
    notes: list[Note]

    @field_validator("schema_version", mode="before")
    @classmethod
    def integer_version(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("schema version must be an integer")
        return value

    @model_validator(mode="after")
    def unique_ids(self) -> "Collection":
        ids = [note.id for note in self.notes]
        if len(set(ids)) != len(ids):
            raise ValueError("note IDs must be unique")
        return self
