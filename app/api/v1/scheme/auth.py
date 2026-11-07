from pydantic import Field, EmailStr, BaseModel


class AuthRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class AuthLoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    created_at: str
    is_admin: bool
