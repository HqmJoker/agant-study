from pydantic import BaseModel, Field, EmailStr
"""
- id：自动生成。
- username：3–20 个字符，必填。
- age：1–120。
- email：合法邮箱。
- password：至少 6 位。
要求请求模型和响应模型分开，响应中不能包含 password。
"""
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=20)
    age: int = Field(ge=1, le=120)
    email: EmailStr
    password: str = Field(min_length=6)

class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=20)
    age: int | None = Field(default=None, ge=1, le=120)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=6)

class UserResponse(BaseModel):
    id: int
    username: str
    age: int
    email: EmailStr

class UserPageParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)
    
class UserPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[UserResponse]

class UserNotFoundError(Exception):
    pass

class DuplicateUsernameError(Exception):
    pass
