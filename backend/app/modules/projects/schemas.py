import uuid
from datetime import date
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

from app.modules.accounts.router import Email

Role = Literal["analyst", "viewer"]


class ProjectIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field("", max_length=5000)
    research_questions: list[str] = Field(default=[], max_length=20)
    languages: list[str] = Field(default=[], max_length=10)
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def dates_in_order(self) -> Self:
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("End date is before start date")
        return self


class ProjectUpdate(ProjectIn):
    version: int


class InviteIn(BaseModel):
    email: Email
    role: Role


class RoleIn(BaseModel):
    role: Role


class MemberOut(BaseModel):
    user_id: uuid.UUID | None
    email: str
    role: str
