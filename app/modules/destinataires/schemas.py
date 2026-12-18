"""Recipient request and response schemas."""

from pydantic import BaseModel, ConfigDict, Field


class RecipientCreate(BaseModel):
    """Fields required to register a recipient."""

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    phone: str = Field(min_length=1, max_length=30)
    address: str = Field(min_length=1, max_length=255)


class RecipientUpdate(BaseModel):
    """Fields that can be changed for a recipient."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, min_length=3, max_length=255)
    phone: str | None = Field(default=None, min_length=1, max_length=30)
    address: str | None = Field(default=None, min_length=1, max_length=255)


class RecipientResponse(BaseModel):
    """Recipient data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: str
    phone: str
    address: str
