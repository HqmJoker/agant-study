# agent-backend Day 05 实战：用户管理 API练习

## 一、项目结构

```
agent-backend/

├── readme.md
├── app/
│   ├── main.py                 # 应用入口，创建 FastAPI 实例并挂载路由
│   ├── routers/
│   │   └── users.py            # 用户相关接口路由
│   ├── schemas/
│   │   └── user.py             # 请求/响应数据模型（Pydantic）
│   └── services/
│       └── user_service.py     # 用户业务逻辑，操作内存字典模拟数据库
└── .venv/                      # 虚拟环境（不整理）
```

## 二、app 目录代码内容

### app/main.py

```python
from fastapi import FastAPI
from app.routers import users

app = FastAPI(
    title="Agent Backend API",
    description="用户管理服务",
    version="1.0.0"
)
app.include_router(users.router)

@app.get("/")
def read_root():
    return {"Hello": "World"}
```

### app/routers/users.py

```python
from fastapi import APIRouter, HTTPException
from app.schemas.user import UserCreate, UserUpdate, UserPage, UserPageParams, UserResponse
from app.services import user_service 

router = APIRouter(prefix="/users", tags=["users"])   

@router.post("", response_model=UserResponse) 
async def creater_user(user: UserCreate):
    try:
        return user_service.creater_user(user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("", response_model=UserPage) 
async def get_user_list(params: UserPageParams):
    return user_service.list_users(params)

@router.get("/{user_id}", response_model=UserResponse)
async def get_user_detail(user_id: int):
    try:
        return user_service.get_user(user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user: UserUpdate):
    try:
        return user_service.update_user(user_id, user)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{user_id}", status_code=204)
async def delete_user(user_id: int):
    try:
        user_service.delete_user(user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


```

### app/schemas/user.py

```python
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
    page: int | None = Field(default=1, ge=1)
    page_size: int | None = Field(default=10, ge=1, le=120)
    
class UserPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[UserResponse]
```

### app/services/user_service.py

```python
from app.schemas.user import  UserCreate, UserUpdate, UserResponse, UserPage, UserPageParams

users_db: dict[int, dict] = {}
_id_counter = 0

def creater_user(data: UserCreate) -> UserResponse:
    global _id_counter
    # 校验用户名是否存在
    for user in users_db.values():
        if data.username == user.username:
            raise ValueError("用户名已存在")

    _id_counter += 1
    user = data.model_dump()
    user["id"] = _id_counter
    users_db[_id_counter] = user
    print("用户创建成功")
    return UserResponse.model_validate(user)

def list_users(params: UserPageParams) -> UserPage:
    page = params.page
    page_size = params.page_size
    data = list(users_db.values())
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "total": len(users_db), 
        "page": page, 
        "page_size": page_size, 
        "items": data[start:end]
    }

def get_user(user_id: int) -> UserResponse:
    if user_id not in users_db:
        raise ValueError("用户不存在")
    print("用户获取成功")
    userInfo = users_db[user_id]
    return UserResponse.model_validate(userInfo)
    
def update_user(user_id: int, user: UserUpdate) -> UserResponse:
    if user_id not in users_db:
        raise ValueError("用户不存在")
        
    update_data = user.model_dump(exclude_unset=True)

    if "username" in update_data:
        for uid, user in users_db.items():
            if uid != user_id and user["username"] == update_data["username"]:
                raise ValueError("用户名已存在")

    users_db[user_id].update(update_data)

    return UserResponse.model_validate(users_db[user_id])

def delete_user(user_id: int):
    if user_id not in users_db:
        raise ValueError("用户不存在")
    print("用户删除成功")
    del users_db[user_id]
```