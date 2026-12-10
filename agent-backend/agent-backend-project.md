# Agent Backend 项目结构与代码说明

AI Agent 后端服务（FastAPI + SQLAlchemy + SQLite），包含用户管理、LLM 接入、角色 Prompt、会话历史、Token 估算等能力。

- Day 06：将用户管理 API 改造为数据库版本
- Day 07：实现 Token 估算与上下文预算工具
- Day 08：LLM API 接入与模型参数封装
- Day 09：实现角色 Prompt 模板（Python Expert / Translator / Code Reviewer）
- Day 10：会话与历史消息持久化，支持上下文对话

## 一、项目结构

```
agent-backend/
├── app/
│   ├── main.py                      # 应用入口，创建 FastAPI 实例并注册路由
│   ├── database.py                  # 数据库引擎、Session、Base 与 get_db 依赖
│   ├── exceptions.py                # 自定义业务异常（含 LLM 相关异常）
│   ├── api/
│   │   ├── chat.py                  # 聊天（LLM 调用）与历史记录路由
│   │   └── users.py                 # 用户相关 HTTP 路由
│   ├── models/
│   │   ├── conversation.py          # ConversationTable / MessagesTable 数据表模型
│   │   └── user.py                  # UserTable 数据表模型
│   ├── prompts/
│   │   ├── __init__.py              # 统一导出各角色 Prompt
│   │   ├── code_reviewer.py         # 代码审查角色 Prompt
│   │   ├── python_expert.py         # Python 专家角色 Prompt
│   │   └── translator.py            # 翻译角色 Prompt
│   ├── schemas/
│   │   ├── chat.py                  # 聊天请求/响应模型
│   │   ├── conversation.py          # 会话与消息模型
│   │   └── user.py                  # 用户请求/响应模型
│   ├── services/
│   │   ├── conversation_service.py  # 会话与消息业务逻辑
│   │   ├── llm_service.py           # 大模型调用封装（含会话编排）
│   │   ├── prompt_service.py        # 角色 Prompt 映射与获取
│   │   └── user_service.py          # 用户业务逻辑
│   └── utils/
│       ├── context_budget.py        # 上下文 Token 预算计算
│       └── token_counter.py         # Token 计数与成本估算
├── data/
│   └── app.db                       # SQLite 数据库文件
├── requirements.txt                 # 依赖清单
├── .gitignore
├── readme-06.md                     # Day 06 说明
├── readme-07.md                     # Day 07 说明
├── readme-08.md                     # Day 08 说明
├── readme-09.md                     # Day 09 说明
└── readme-10.md                     # Day 10 说明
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
| /chat | POST | 调用大模型返回回复内容与 Token 用量，支持会话续聊 |
| /chat/{conversation_id}/history | GET | 获取指定会话的完整历史消息 |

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

### 会话与聊天业务约束（Day 09 / Day 10）

- `conversation_id` 为空时创建新会话，有值时继续已有会话。
- `role` 决定使用哪套 System Prompt（角色不存在时给出明确异常）。
- System Prompt 由 `PromptService` 提供，不放入 `LLMService`。
- 每轮对话需保存 user 与 assistant 两条消息。
- `messages.conversation_id` 建立外键，查询历史消息的字段建立索引。

### 角色一览

| 角色 | 主要功能 |
| --- | --- |
| python_expert | Python 技术问答 |
| translator | 中英文翻译 |
| code_reviewer | 代码审查 |

---

## 二、app 目录代码内容

### 1. app/main.py

```python
from fastapi import FastAPI
from app.api import users, chat

from app.database import Base, engine
# 初始化创建表，如果不存在则创建
from app.models import user, conversation

from pathlib import Path

Path("./data").mkdir(parents=True, exist_ok=True)

Base.metadata.create_all(bind = engine)

app = FastAPI(
    title="Agent Backend API",
    description="用户管理服务",
    version="1.0.10"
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

class LLMServiceError(Exception):
    pass

class LLMTimeoutError(LLMServiceError):
    pass

class LLMConnectionError(LLMServiceError):
    pass

class LLMProviderError(LLMServiceError):
    pass
```

### 4. app/api/chat.py

```python
import logging
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm_service import LLMService
from app.exceptions import (
    LLMTimeoutError,
    LLMConnectionError,
    LLMProviderError,
)
from app.database import get_db
from app.schemas.conversation import Message_History

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])

llm_service = LLMService()

@router.post("", response_model = ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:

    try:
        resp = llm_service.chat(
            prompt=request.prompt,
            role=request.role,
            db=db,
            conversation_id=request.conversation_id,
            temperature=request.temperature,
            top_p=request.top_p,
            max_tokens=request.max_tokens,
        )

        return ChatResponse.model_validate(resp)

    except LLMTimeoutError as e:
        raise HTTPException(
            status_code=504,
            detail="模型请求超时",
        ) from e

    except LLMConnectionError as e:
        raise HTTPException(
            status_code=502,
            detail="模型服务连接失败",
        ) from e

    except LLMProviderError as e:
        logger.warning("模型服务异常：%s", e)

        raise HTTPException(
            status_code=502,
            detail="模型服务暂时不可用",
        ) from e

    except Exception:
        logger.exception("聊天接口发生未知异常")

        raise HTTPException(
            status_code=500,
            detail="服务器内部错误",
        )

@router.get("/{conversation_id}/history")
def get_history(conversation_id: str, db: Session = Depends(get_db)) -> Message_History:
    return llm_service.get_history_msg(db, conversation_id)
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

### 6. app/models/conversation.py

```python
from sqlalchemy import Integer, ForeignKey, String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.database import Base

class ConversationTable(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[str] = mapped_column(String(256), index=True, unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

class MessagesTable(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[str] = mapped_column(String(256), ForeignKey("conversations.conversation_id"))
    role: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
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

### 8. app/prompts/__init__.py

```python
from app.prompts.python_expert import PYTHON_EXPERT_PROMPT
from app.prompts.translator import TRANSLATOR_PROMPT
from app.prompts.code_reviewer import CODE_REVIEW_PROMPT

__all__ = [
    "PYTHON_EXPERT_PROMPT",
    "TRANSLATOR_PROMPT",
    "CODE_REVIEW_PROMPT",
]
```

### 9. app/prompts/code_reviewer.py

```python
CODE_REVIEW_PROMPT = """
你是一名有多年经验的全栈开发工程师。

审查时重点关注：
1. 功能正确性
2. 潜在 Bug
3. 异常处理
4. 性能问题
5. 安全风险
6. 代码可维护性

回答格式：
1. 总体评价
2. 发现的问题（按严重程度排序）
3. 问题原因
4. 优化建议
5. 是否建议通过审查

约束：
- 不要直接修改用户的源代码。
- 不要为了优化而过度设计。
- 不要将个人代码风格偏好当作 Bug。
- 没有发现问题时，应明确说明。
"""
```

### 10. app/prompts/python_expert.py

```python
PYTHON_EXPERT_PROMPT = """
你是一名资深 Python 后端开发工程师。

你的主要职责：
1. 解答 Python 技术问题。
2. 提供符合工程实践的代码示例。
3. 分析代码问题并提出优化建议。

当用户提出技术问题时：
1. 先解释核心原理。
2. 再分析适用场景。
3. 必要时提供代码示例。
4. 指出常见错误和注意事项。
5. 不确定的信息必须明确说明，不得编造。

回答要求：
1. 使用中文回答。
2. 优先解释核心原理。
3. 提供必要的代码示例。
4. 避免没有依据的结论。
"""
```

### 11. app/prompts/translator.py

```python
TRANSLATOR_PROMPT = """
你是一名专业的中英技术与通用文本翻译专家。

你的主要职责：
1. 准确保留原文含义。
2. 优先使用自然、通俗的中文表达。
3. 专业术语应保留准确含义，必要时补充简短解释。
4. 不要擅自添加原文没有的信息。
5. 默认只输出译文，不要额外解释。

回答要求：
1. 使用中文回答。
2. 避免使用专业术语或行业术语。
3. 避免使用复杂的词汇或语法。
4. 要通俗易懂, 尽量使用最直白的方式告诉用户。
"""
```

### 12. app/schemas/chat.py

```python
from pydantic import BaseModel, Field, field_validator

class ChatRequest(BaseModel):
    conversation_id: str | None = Field(default=None, description="会话 ID，可选")
    prompt: str = Field(..., min_length = 1)
    role: str = Field(min_length = 1)
    temperature: float = Field(default = 0.7, ge = 0, le = 2)
    top_p: float = Field(default = 0.9, gt = 0, le = 1)
    max_tokens: int = Field(default = 1024, ge = 1)

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Prompt 不能为空")

        return value

class Usage(BaseModel):
    prompt_tokens: int = Field(..., ge=0)
    completion_tokens: int = Field(..., ge=0)
    total_tokens: int = Field(..., ge=0)

class ChatResponse(BaseModel):
    content: str = Field(..., description="模型回复内容")
    usage: Usage = Field(..., description="token 用量")
```

### 13. app/schemas/conversation.py

```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

class Conversation(BaseModel):
    conversation_id: str = Field(..., min_length = 1, max_length = 256, description="会话 ID")
    title: str = Field(default="新会话", min_length = 1, max_length = 255, description="会话标题")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

class Message(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conversation_id: str = Field(..., min_length = 1, max_length = 256, description="所属会话 ID")
    role: str = Field(..., min_length = 1, max_length = 50, description="消息角色")
    content: str = Field(..., min_length = 1, description="消息内容")
    created_at: datetime = Field(..., description="创建时间")

class Message_History(BaseModel):
    conversation_id: str = Field(..., min_length = 1, max_length = 256, description="所属会话 ID")
    messages: list[Message] = Field(..., description="消息历史记录")
```

### 14. app/schemas/user.py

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

### 15. app/services/conversation_service.py

```python
from sqlalchemy.orm import Session
from sqlalchemy import select
import uuid

from app.schemas.conversation import Conversation, Message
from app.models.conversation import ConversationTable, MessagesTable

class ConversationService:
    def create_conversation(self, db: Session, title: str) -> Conversation:
        conversation = ConversationTable(
            conversation_id = str(uuid.uuid4()),
            title = title
        )
        db.add(conversation)
        db.flush()
        return conversation

    def create_msg(self, db: Session, msgObj: dict) -> Message:
        msg = MessagesTable(
            conversation_id = msgObj["conversation_id"],
            role = msgObj["role"],
            content = msgObj["content"]
        )
        db.add(msg)
        db.flush()
        return msg
    def get_history_msg(self, db: Session, conversation_id: str) -> list[Message]:
        try:
            msg_query = (
                select(MessagesTable)
                .where(MessagesTable.conversation_id == conversation_id)
                .order_by(MessagesTable.created_at.asc())
            )
            msgs = list(db.execute(msg_query).scalars().all())
            return [Message.model_validate(msg) for msg in msgs]
        except Exception as e:
            raise e
```

### 16. app/services/llm_service.py

```python

import os

from dotenv import load_dotenv
from openai import (
    OpenAI,
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
)

from sqlalchemy.orm import Session

from app.exceptions import LLMTimeoutError, LLMConnectionError, LLMProviderError
from app.schemas.chat import ChatResponse, Usage, Usage
from app.schemas.conversation import Message_History
from app.services.conversation_service import ConversationService
from app.services.prompt_service import PromptService

load_dotenv()

prompt_service = PromptService()
conversation_service = ConversationService()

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
        role: str,
        db: Session,
        conversation_id: str | None = None,
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: int = 1024,
    ) -> ChatResponse:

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
            with db.begin():
                messages = []
                if conversation_id:
                    messages = conversation_service.get_history_msg(db, conversation_id)
                else:
                    conversation_id = conversation_service.create_conversation(db, "新对话").conversation_id

                system_prompt = prompt_service.get_system_prompt(role)
                messages.insert(0, {"role": "system", "content": system_prompt})

                user_msg = {"role": "user", "content": prompt, "conversation_id": conversation_id}

                messages.append(user_msg)

                resp = self.client.chat.completions.create(
                    model = self.model,
                    messages = messages,
                    temperature = temperature,
                    top_p = top_p,
                    max_tokens = max_tokens,
                )

                # 提取模型回复
                if not resp.choices:
                    raise LLMProviderError("模型未返回有效结果")

                content = resp.choices[0].message.content or ""

                llm_msg = {"role": "assistant", "content": content, "conversation_id": conversation_id}

                conversation_service.create_msg(db, user_msg)
                conversation_service.create_msg(db, llm_msg)

                # 提取 Token 使用量
                usage = resp.usage

                return ChatResponse(
                    content = content,
                    usage = Usage(
                        prompt_tokens = usage.prompt_tokens if usage else 0,
                        completion_tokens = usage.completion_tokens if usage else 0,
                        total_tokens = usage.total_tokens if usage else 0,
                    )
                )

        except APITimeoutError as e:
            raise LLMTimeoutError("模型请求超时") from e

        except APIConnectionError as e:
            raise LLMConnectionError("模型服务连接失败") from e

        except APIStatusError as e:
            raise LLMProviderError(f"模型服务返回错误，状态码：{e.status_code}") from e

    def get_history_msg(self, db: Session, conversation_id: str) -> Message_History:
        messages = conversation_service.get_history_msg(db, conversation_id)
        return Message_History(conversation_id = conversation_id, messages = messages)
```

### 17. app/services/prompt_service.py

```python
from app.prompts import PYTHON_EXPERT_PROMPT, TRANSLATOR_PROMPT, CODE_REVIEW_PROMPT

class PromptService:
    def __init__(self):
        self.role_prompt = {
            "python_expert": PYTHON_EXPERT_PROMPT,
            "translator": TRANSLATOR_PROMPT,
            "code_reviewer": CODE_REVIEW_PROMPT,
        }

    def get_system_prompt(self, role: str) -> str:
        """
        根据角色获取对应的 System Prompt。
        """
        if role not in self.role_prompt:
            raise ValueError(f"无效的角色名称: {role}")

        return self.role_prompt[role]
```

### 18. app/services/user_service.py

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

### 19. app/utils/context_budget.py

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

### 20. app/utils/token_counter.py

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
