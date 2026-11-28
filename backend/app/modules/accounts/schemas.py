from datetime import time
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, EmailStr, Field, StringConstraints, field_validator

Password = Annotated[str, StringConstraints(min_length=12, max_length=128)]
Token = Annotated[str, StringConstraints(min_length=20, max_length=128)]
Context = Literal["hormonal_contraception", "pregnancy", "postpartum", "perimenopause"]
Tag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class EmailInput(BaseModel):
    email: EmailStr


class Credentials(EmailInput):
    password: Password


class TokenInput(BaseModel):
    token: Token


class ResetInput(TokenInput):
    password: Password


class VerifyInput(TokenInput):
    password: Password


class PasswordInput(BaseModel):
    password: Password


class ProfileInput(BaseModel):
    timezone: str = Field(min_length=1, max_length=64)
    display_name: str | None = Field(default=None, max_length=80)
    adult_confirmed: Literal[True]
    tracking_consent: Literal[True]
    tracking_only: bool = False
    cycle_context: Context | None = None

    @field_validator("timezone")
    @classmethod
    def known_zone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ValueError, ZoneInfoNotFoundError):
            raise ValueError("Choose an IANA timezone.") from None
        return value


class PreferenceInput(BaseModel):
    usual_cycle_days: int | None = Field(default=None, ge=15, le=120)
    dietary: list[Tag] = Field(default_factory=list, max_length=20)
    exclusions: list[Tag] = Field(default_factory=list, max_length=20)
    reminders_enabled: bool = False
    reminder_offsets: list[Literal[2, 3]] = Field(
        default_factory=lambda: [2], min_length=1, max_length=2
    )
    local_send_time: time = time(9)
    email_detail_opt_in: bool = False

    @field_validator("local_send_time")
    @classmethod
    def wall_clock(cls, value: time) -> time:
        if value.tzinfo or value.second or value.microsecond:
            raise ValueError("Use a local time in HH:MM format.")
        return value

    @field_validator("reminder_offsets")
    @classmethod
    def unique_offsets(cls, value: list[int]) -> list[int]:
        return sorted(set(value))
