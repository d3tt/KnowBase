import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class OrganizationSummary(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    role: str


class UserInfo(BaseModel):
    id: uuid.UUID
    email: str | None
    full_name: str | None


class MeResponse(BaseModel):
    user: UserInfo
    organizations: list[OrganizationSummary]


class OrganizationDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    slug: str
    created_at: datetime
    role: str


class OrganizationUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class MemberOut(BaseModel):
    user_id: uuid.UUID
    email: str | None
    full_name: str | None
    role: str
    joined_at: datetime


class MemberRoleUpdate(BaseModel):
    role: Literal["owner", "admin", "member"]
