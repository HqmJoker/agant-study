# Agent Backend 项目结构与代码说明

Day 06 实战：将 Day 05 用户管理 API 改造为数据库版本（FastAPI + SQLAlchemy + SQLite）。

## 一、项目结构

```
agent-backend/
├── app/
│   ├── main.py                 # 应用入口，创建 FastAPI 实例并注册路由
│   ├── database.py             # 数据库引擎、Session、Base 与 get_db 依赖
│   ├── exceptions.py           # 自定义业务异常
│   ├── models/
│   │   ├── __init__.py
│   │   └── user.py             # UserTable 数据表模型
│   ├── routers/
│   │   └── users.py            # 用户相关 HTTP 路由
│   ├── schemas/
│   │   └── user.py             # Pydantic 请求/响应模型
│   └── services/
│       └── user_service.py     # 用户业务逻辑
├── data/
│   └── app.db                  # SQLite 数据库文件
├── requirements.txt            # 依赖清单
├── .gitignore
└── readme.md
```

### 接口一览

| 接口 | 方法 | 要求 |
| --- | --- | --- |
| /users | POST | 创建用户 |
| /users | GET | 分页查询用户 |
| /users/{id} | GET | 查询用户详情 |
| /users/{id} | PATCH | 修改用户 |
| /users/{id} | DELETE | 删除用户 |

### 业务约束

1. 用户名不能重复。
2. 邮箱不能重复。
3. 用户创建时必须校验用户名、年龄、邮箱和密码。
4. 用户更新时只修改提交的字段。
5. 空 PATCH 请求应拒绝。
6. 用户不存在时返回 404。
7. 用户名或邮箱重复时返回 400 或 409。
8. 密码不能出现在 API 响应中。
9. 使用 `Depends(get_db)` 注入 Session。
10. 数据必须真正保存到 SQLite，重启服务后仍然存在。

工程要求：

- 数据库的唯一约束必须真正定义在 Model 中，不能只依赖 Python 查询判断重复，因为并发情况下仍可能出现竞争条件。
- 写入发生异常时需要 rollback，不能让数据库 Session 停留在失败事务状态。

---

## 二、app 目录代码内容

### 1. app/main.py

```python
from fastapi import FastAPI
from app.routers import users

from app.database import Base, engine
from app.models import user # 如果没有user表，会自动创建user表

from pathlib import Path

Path("./data").mkdir(exist_ok = True)

Base.metadata.create_all(bind = engine)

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

### 2. app/database.py

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = "sqlite:///./data/app.db"

engine = create_engine(
    DATABASE_URL,
    connect_args = {"check_same_thread": False}
)

SessionLocal = sessionmaker(bind = engine, autocommit = False, autoflush = False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### 3. app/exceptions.py

```python
class UserNotFoundError(Exception):
    pass

class DuplicateUsernameError(Exception):
    pass

class DuplicateEmailError(Exception):
    pass

class UserCreateError(Exception):
    pass

class UserQueryError(Exception):
    pass

class UserUpdateError(Exception):
    pass

class SQLAlchemyError(Exception):
    pass
```

### 4. app/models/__init__.py

```python
# （空文件）
```

### 5. app/models/user.py

```python
from app.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, String

"""
1. 用户名不能重复。
2. 邮箱不能重复。
"""
class UserTable(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key = True, index = True)
    username: Mapped[str] = mapped_column(String(30), unique = True, index = True, nullable = False)
    age: Mapped[int] = mapped_column(Integer, nullable = False)
    email: Mapped[str] = mapped_column(String(255), unique = True, index = True, nullable = False)
    password: Mapped[str] = mapped_column(String(255), nullable = False)
```

### 6. app/routers/users.py

```python
from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.orm import Session

from app.schemas.user import UserCreate, UserUpdate, UserPage, UserResponse
from app.exceptions import UserNotFoundError, UserCreateError, UserUpdateError, DuplicateUsernameError, DuplicateEmailError, SQLAlchemyError
from app.services import user_service 

from app.database import get_db

router = APIRouter(prefix="/users", tags=["users"])   

@router.post("", response_model = UserResponse, status_code=201)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    try:
        return user_service.create_user(user, db)
    except UserCreateError as e:
        raise HTTPException(status_code = 400, detail = str(e))
    except DuplicateUsernameError as e:
        raise HTTPException(status_code = 409, detail = str(e))
    except DuplicateEmailError as e:
        raise HTTPException(status_code = 409, detail = str(e))
    except ValueError as e:
        raise HTTPException(status_code = 400, detail = str(e))

@router.get("", response_model = UserPage) 
async def get_user_list(
    page: int = Query(default = 1, ge = 1),
    page_size: int = Query(default = 10, ge = 1, le = 100),
    db: Session = Depends(get_db)
):
    return user_service.list_users(page, page_size, db)

@router.get("/{user_id}", response_model = UserResponse)
async def get_user_detail(user_id: int, db: Session = Depends(get_db)):
    try:
        return user_service.get_user(user_id, db)
    except ValueError as e:
        raise HTTPException(status_code = 404, detail = str(e))

@router.patch("/{user_id}", response_model = UserResponse)
async def update_user(user_id: int, user: UserUpdate, db: Session = Depends(get_db)):
    try:
        return user_service.update_user(user_id, user, db)
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except DuplicateUsernameError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except DuplicateEmailError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except UserUpdateError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{user_id}", status_code=204)
async def delete_user(user_id: int, db: Session = Depends(get_db)):
    try:
        user_service.delete_user(user_id, db)
    except UserNotFoundError as e:
        raise HTTPException(status_code = 404, detail = str(e))
    except SQLAlchemyError as e:
        raise HTTPException(status_code = 404, detail = str(e))
```

### 7. app/schemas/user.py

```python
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
```

### 8. app/services/user_service.py

```python
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.schemas.user import  UserCreate, UserUpdate, UserResponse, UserPage
from app.exceptions import UserNotFoundError, DuplicateUsernameError, DuplicateEmailError, UserCreateError, UserUpdateError, SQLAlchemyError
from app.models.user import UserTable

"""
1. 用户名不能重复。
2. 邮箱不能重复。
3. 用户创建时必须校验用户名、年龄、邮箱和密码。
4. 用户更新时只修改提交的字段。
5. 空 PATCH 请求应拒绝。
6. 用户不存在时返回 404。
7. 用户名或邮箱重复时返回 400 或 409。
8. 密码不能出现在 API 响应中。
"""
def create_user(data: UserCreate, db: Session) -> UserResponse:
    try:
        check_duplicate_username(data.username, db)
        check_duplicate_email(data.email, db)

        user = UserTable(
            username = data.username,
            age = data.age,
            email = data.email,
            password = data.password,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return UserResponse.model_validate(user)

    except (DuplicateUsernameError, DuplicateEmailError):
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise UserCreateError(f"创建用户失败: {e}")

def list_users(page: int, page_size: int, db: Session) -> UserPage:
    # 统计所有用户数量
    total = db.execute(select(func.count(UserTable.id))).scalar()

    user_list_sql = (
        select(UserTable)
        .order_by(UserTable.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    user_list = db.execute(user_list_sql).scalars().all()
    items = [UserResponse.model_validate(u) for u in user_list]
    
    return UserPage(
        total = total,
        page = page,
        page_size = page_size,
        items = items
    )

def get_user(user_id: int, db: Session) -> UserResponse:
    user = db.get(UserTable, user_id)

    if not user:
        raise UserNotFoundError("用户不存在")
    return UserResponse.model_validate(user)

def update_user(user_id: int, user: UserUpdate, db: Session) -> UserResponse:
    update_data = user.model_dump(exclude_unset=True)
    if not update_data:
        raise ValueError("至少需要提供一个更新字段")

    table_user = db.get(UserTable, user_id)

    if not table_user:
        raise UserNotFoundError("用户不存在")

    try:
        if "username" in update_data:
            check_duplicate_username(update_data["username"], db)
        if "email" in update_data:
            check_duplicate_email(update_data["email"], db)

        for key, value in update_data.items():
            if value is not None:
                setattr(table_user, key, value)

        db.commit()
        db.refresh(table_user)
        return UserResponse.model_validate(table_user)
        
    except (DuplicateUsernameError, DuplicateEmailError):
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise UserUpdateError(f"更新用户失败: {e}")

def delete_user(user_id: int, db: Session):
    user = db.get(UserTable, user_id)
    if not user:
        raise UserNotFoundError("用户不存在")
    db.delete(user)
    try:
        db.delete(user)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise SQLAlchemyError("用户删除失败")


def check_duplicate_username(username: str,db: Session):
    query = select(UserTable).where(UserTable.username == username)
    existing_username = db.execute(query).scalars().first()  
    if existing_username:
        raise DuplicateUsernameError("用户名重复")

def check_duplicate_email(email: str, db: Session):
    query = select(UserTable).where(UserTable.email == email)
    existing_email = db.execute(query).scalars().first()  
    if existing_email:
        raise DuplicateEmailError("邮箱已重复")
```

---

## 三、其他文件

### requirements.txt

```
fastapi
uvicorn[standard]
sqlalchemy
pydantic
email-validator
```

### .gitignore

```
__pycache__/
*.py[cod]
.venv
```
