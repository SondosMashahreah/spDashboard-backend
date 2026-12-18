from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator


class Address(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr

    @field_validator("email")
    @classmethod
    def canonical_email(cls, value):
        return value.lower()


class Credentials(Address):
    password: SecretStr = Field(min_length=15, max_length=128)


class Registration(Credentials):
    code: str = Field(pattern=r"^[0-9]{6}$")


class Profile(BaseModel):
    id: UUID
    email: str
