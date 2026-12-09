from pydantic import BaseModel, Field, EmailStr, ConfigDict
"""
- id：自动生成。
- username：3–20 个字符，必填。
- age：1–120。
- email：合法邮箱。
- password：至少 6 位。
要求请求模型和响应模型分开，响应中不能包含 password。
"""
class UserCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    username: str = Field(min_length=3, max_length=20)
    age: int = Field(ge=1, le=120)
    email: EmailStr
    password: str = Field(min_length=6)

class UserUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    username: str | None = Field(default=None, min_length=3, max_length=20)
    age: int | None = Field(default=None, ge=1, le=120)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=6)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    age: int
    email: EmailStr

class UserPage(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    total: int
    page: int
    page_size: int
    items: list[UserResponse]
