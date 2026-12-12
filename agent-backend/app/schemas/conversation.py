from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

class Conversation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conversation_id: str = Field(..., min_length=1, max_length=256, description="会话 ID")
    title: str = Field(default="新会话", min_length=1, max_length=255, description="会话标题")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

class Message(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conversation_id: str = Field(..., min_length=1, max_length=256, description="所属会话 ID")
    role: str = Field(..., min_length=1, max_length=50, description="消息角色")
    content: str = Field(..., min_length=1, description="消息内容")
    created_at: datetime = Field(..., description="创建时间")

class MessageHistory(BaseModel):
    conversation_id: str = Field(..., min_length=1, max_length=256, description="所属会话 ID")
    messages: list[Message] = Field(..., description="消息历史记录")