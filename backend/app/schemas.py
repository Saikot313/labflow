from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class LabResultIn(BaseModel):
    patient_code: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9\-]+$")
    test_code: str = Field(min_length=2, max_length=16)
    value: float = Field(ge=0, le=100000)
    unit: str = Field(min_length=1, max_length=16)

    @field_validator("test_code")
    @classmethod
    def upper_code(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, v: str) -> str:
        return v.strip()


class LabResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_code: str
    test_code: str
    value: float
    unit: str
    flag: Literal["NORMAL", "LOW", "HIGH", "CRITICAL", "REVIEW"]
    issues: list[str]
    delta_percent: float | None = None
    created_at: datetime


class TokenIn(BaseModel):
    counter: str = Field(min_length=1, max_length=16)


class TokenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    counter: str
    token_no: int
    status: Literal["WAITING", "CALLED", "DONE"]
    created_at: datetime
    called_at: datetime | None = None
    done_at: datetime | None = None


class QueueStats(BaseModel):
    counter: str
    waiting: int
    served_today: int
    avg_wait_seconds: float | None
    avg_service_seconds: float | None

Role = Literal["admin", "technician", "doctor"]


class LoginIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=1, max_length=64)


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-z0-9_.]+$")
    password: str = Field(min_length=8, max_length=64)
    role: Role


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: Role


class LoginOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class WaitEstimate(BaseModel):
    counter: str
    waiting: int
    sample_size: int
    avg_service_seconds: float | None
    estimated_wait_seconds: float | None