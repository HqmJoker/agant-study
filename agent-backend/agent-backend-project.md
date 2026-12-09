# Agent Backend 项目结构与代码说明

AI Agent 后端服务（FastAPI + SQLAlchemy + SQLite），包含用户管理、LLM 接入、Token 估算等能力。

- Day 06：将用户管理 API 改造为数据库版本
- Day 07：实现 Token 估算与上下文预算工具
- Day 08：LLM API 接入与模型参数封装

## 一、项目结构

```
agent-backend/
├── app/
│   ├── main.py                 # 应用入口，创建 FastAPI 实例并注册路由
│   ├── database.py             # 数据库引擎、Session、Base 与 get_db 依赖
│   ├── exceptions.py           # 自定义业务异常
│   ├── api/
│   │   ├── chat.py             # 聊天（LLM 调用）路由
│   │   └── users.py            # 用户相关 HTTP 路由
│   ├── models/
│   │   ├── __init__.py
│   │   └── user.py             # UserTable 数据表模型
│   ├── schemas/
│   │   ├── chat.py             # 聊天请求/响应模型
│   │   └── user.py             # 用户请求/响应模型
│   ├── services/
│   │   ├── llm_service.py      # 大模型调用封装
│   │   └── user_service.py     # 用户业务逻辑
│   └── utils/
│       ├── context_budget.py   # 上下文 Token 预算计算
│       └── token_counter.py    # Token 计数与成本估算
├── data/
│   └── app.db                  # SQLite 数据库文件
├── requirements.txt            # 依赖清单
├── .gitignore
├── readme-06.md                # Day 06 说明
├── readme-07.md                # Day 07 说明
└── readme-08.md                # Day 08 说明
```

### 用户接口一览

| 接口 | 方法 | 要求 |
| --- | --- | --- |
| /users | POST | 创建用户 |
| /users | GET | 分页查询用户 |
| /users/{id} | GET | 查询用户详情 |
| /users/{id} | PATCH | 修改用户 |
| /users/{id} | DELETE | 删除用户 |

### 聊天接口

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| /chat | POST | 调用大模型返回回复内容与 Token 用量 |

### 用户业务约束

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
from app.api import users, chat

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
app.include_router(chat.router)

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
```

### 4. app/api/chat.py

```python
from fastapi import APIRouter
from openai import APIConnectionError, APIStatusError, APITimeoutError

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm_service import LLMService

router = APIRouter(prefix = "/chat", tags = ["chat"])

llm_service = LLMService()

@router.post("", response_model = ChatResponse, status_code = 200)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        resp = llm_service.chat(
            prompt = request.prompt,
            temperature = request.temperature,
            top_p = request.top_p,
            max_tokens = request.max_tokens,
        )
        return ChatResponse.model_validate(resp)

    except APITimeoutError as e:
        raise RuntimeError("模型请求超时") from e
    except APIConnectionError as e:
        raise RuntimeError("模型服务连接失败") from e
    except APIStatusError as e:
        raise RuntimeError(f"模型服务返回错误，状态码：{e.status_code}") from e
    except Exception as e:
        raise HTTPException(status_code = 500, detail = str(e))
```

### 5. app/api/users.py

```python
from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.schemas.user import UserCreate, UserUpdate, UserPage, UserResponse
from app.exceptions import UserNotFoundError, UserCreateError, UserUpdateError, DuplicateUsernameError, DuplicateEmailError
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
    except UserNotFoundError as e:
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
        raise HTTPException(status_code = 500, detail = str(e))
```

### 6. app/models/__init__.py

```python
# （空文件）
```

### 7. app/models/user.py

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

    id: Mapped[int] = mapped_column(Integer, primary_key = True)
    username: Mapped[str] = mapped_column(String(20), unique = True, index = True, nullable = False)
    age: Mapped[int] = mapped_column(Integer, nullable = False)
    email: Mapped[str] = mapped_column(String(255), unique = True, index = True, nullable = False)
    password: Mapped[str] = mapped_column(String(255), nullable = False)
```

### 8. app/schemas/chat.py

```python
from pydantic import BaseModel, Field, ConfigDict

class ChatRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    prompt: str = Field(..., nullable = False)
    temperature: float = Field(default = 0.7, ge = 0, le = 2)
    top_p: float = Field(default = 0.9, ge = 0, le = 1)
    max_tokens: int = Field(default = 1024, ge = 0)

class Usage(BaseModel):
    prompt_tokens: int = Field(..., ge=0)
    completion_tokens: int = Field(..., ge=0)
    total_tokens: int = Field(..., ge=0)

class ChatResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    content: str = Field(..., description="模型回复内容")
    usage: Usage = Field(..., description="token 用量")
```

### 9. app/schemas/user.py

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

### 10. app/services/llm_service.py

```python

import os

from dotenv import load_dotenv
from openai import (
    OpenAI,
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
)

load_dotenv()

class LLMService:
    def __init__(self) -> None:
        api_key = os.environ.get("API_KEY")
        base_url = os.environ.get("BASE_URL")
        model = os.environ.get("MODEL")

        if not api_key:
            raise ValueError("缺少模型 API_KEY")

        if not base_url:
            raise ValueError("缺少模型请求地址")

        if not model:
            raise ValueError("缺少模型 MODEL")

        self.client = OpenAI(
            api_key = api_key,
            base_url = base_url,
            timeout = 30.0,
        )

        self.model = model

    def chat(
        self,
        prompt: str,
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: int = 1024,
    ) -> dict:

        # 参数校验
        if not prompt.strip():
            raise ValueError("Prompt 不能为空")

        if not 0 <= temperature <= 2:
            raise ValueError("temperature 参数不合法")

        if not 0 < top_p <= 1:
            raise ValueError("top_p 参数不合法")

        if max_tokens <= 0:
            raise ValueError("max_tokens 必须大于 0")

        try:
            resp = self.client.chat.completions.create(
                model = self.model,
                messages = [
                    {"role": "user", "content": prompt}
                ],
                temperature = temperature,
                top_p = top_p,
                max_tokens = max_tokens,
            )

        except APITimeoutError as e:
            raise RuntimeError("模型请求超时") from e

        except APIConnectionError as e:
            raise RuntimeError("模型服务连接失败") from e

        except APIStatusError as e:
            raise RuntimeError(f"模型服务返回错误，状态码：{e.status_code}") from e

        # 提取模型回复
        content = resp.choices[0].message.content or ""

        # 提取 Token 使用量
        usage = resp.usage

        return {
            "content": content,
            "usage": {
                "prompt_tokens": usage.prompt_tokens if usage else 0,
                "completion_tokens": usage.completion_tokens if usage else 0,
                "total_tokens": usage.total_tokens if usage else 0,
            }
        }

if __name__ == "__main__":
    llm_service = LLMService()

    result = llm_service.chat(
        prompt="请用最简单的语言解释什么是 Agent",
        temperature=0.7,
        top_p=0.9,
        max_tokens=1024,
    )

    print("模型回复：", result["content"])
    print("Token 使用量：", result["usage"])
```

### 11. app/services/user_service.py

```python
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from sqlalchemy.exc import SQLAlchemyError

from app.schemas.user import  UserCreate, UserUpdate, UserResponse, UserPage
from app.exceptions import UserNotFoundError, DuplicateUsernameError, DuplicateEmailError, UserCreateError, UserUpdateError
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
            check_duplicate_username(update_data["username"], db, user_id)
        if "email" in update_data:
            check_duplicate_email(update_data["email"], db, user_id)

        for key, value in update_data.items():
            if value:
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
    try:
        db.delete(user)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def check_duplicate_username(username: str, db: Session, exclude_user_id: int | None = None):
    query = select(UserTable).where(UserTable.username == username)
    if exclude_user_id is not None:
        query = query.where(UserTable.id != exclude_user_id)

    existing_username = db.execute(query).scalars().first()  
    if existing_username:
        raise DuplicateUsernameError("用户名重复")

def check_duplicate_email(email: str, db: Session, exclude_user_id: int | None = None):
    query = select(UserTable).where(UserTable.email == email)

    if exclude_user_id is not None:
        query = query.where(UserTable.id != exclude_user_id)

    existing_email = db.execute(query).scalars().first()  
    if existing_email:
        raise DuplicateEmailError("邮箱已重复")
```

### 12. app/utils/context_budget.py

```python

def calculate_context_budget(
    context_limit: int,
    system_tokens: int,
    history_tokens: int,
    user_tokens: int,
    reserved_output_tokens: int,
):
    """计算上下文剩余 Token 预算"""

    values = {
        "context_limit": context_limit,
        "system_tokens": system_tokens,
        "history_tokens": history_tokens,
        "user_tokens": user_tokens,
        "reserved_output_tokens": reserved_output_tokens,
    }

    for name, value in values.items():
        if value < 0:
            raise ValueError(f"{name} 不能为负数")

    used_tokens = (
        system_tokens
        + history_tokens
        + user_tokens
        + reserved_output_tokens
    )

    remaining_tokens = context_limit - used_tokens

    return {
        "context_limit": context_limit,
        "used_tokens": used_tokens,
        "remaining_tokens": max(remaining_tokens, 0),
        "exceeded_tokens": max(-remaining_tokens, 0)
    }


if __name__ == "__main__":
    result = calculate_context_budget(
        context_limit=128000,
        system_tokens=2000,
        history_tokens=30000,
        user_tokens=5000,
        reserved_output_tokens=4000,
    )

    print(result)
```

### 13. app/utils/token_counter.py

```python
import tiktoken

class TokenCounter:
    """Token 数量计算工具"""

    def __init__(self, encoding_name="cl100k_base"):
        try:
            self.encoding = tiktoken.get_encoding(encoding_name)
        except ValueError as e:
            raise ValueError(f"不支持的 Tokenizer 编码：{encoding_name}") from e
        self.encoding = tiktoken.get_encoding(encoding_name)

    def count_tokens(self, text: str) -> int:
        """计算文本 Token 数量"""
        if not text:
            return 0

        tokens = self.encoding.encode(text)
        return len(tokens)

    def estimate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        input_price: float,
        output_price: float,
    ) -> float:
        """估算 API 调用成本，价格单位为美元 / 100万 Tokens"""
        if min(input_tokens, output_tokens) < 0:
            raise ValueError("Token 数量不能为负数")

        if min(input_price, output_price) < 0:
            raise ValueError("Token 单价不能为负数")
        input_cost = input_tokens / 1_000_000 * input_price
        output_cost = output_tokens / 1_000_000 * output_price

        return round(input_cost + output_cost, 8)


if __name__ == "__main__":
    counter = TokenCounter()

    text = "你好，我正在学习 Agent 开发。"

    tokens = counter.count_tokens(text)

    print("原始文本：", text)
    print("Token 数量：", tokens)

    cost = counter.estimate_cost(
        input_tokens=tokens,
        output_tokens=100,
        input_price=1,
        output_price=4,
    )

    print("预估调用成本：", cost, "USD")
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
tiktoken
python-dotenv
openai
```

### .gitignore

```
__pycache__/
*.py[cod]
.venv/
data/*.db
.env
```
