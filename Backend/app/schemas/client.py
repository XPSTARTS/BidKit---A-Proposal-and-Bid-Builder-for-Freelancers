from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class ClientCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120, examples=["Sarah Jenkins"])
    email: EmailStr = Field(..., examples=["sarah@northstarlabs.io"])
    company: str | None = Field(default=None, max_length=150, examples=["Northstar Labs"])
    phone: str | None = Field(default=None, max_length=40, examples=["+1-415-555-0192"])
    notes: str | None = Field(default=None, max_length=1000, examples=["Prefers weekly milestone updates."])


class ClientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: EmailStr | None = None
    company: str | None = Field(default=None, max_length=150)
    phone: str | None = Field(default=None, max_length=40)
    notes: str | None = Field(default=None, max_length=1000)


class ClientResponse(BaseModel):
    id: int
    user_id: int
    name: str
    email: str
    company: str | None
    phone: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}