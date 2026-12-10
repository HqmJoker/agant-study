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
    conversation_id: str = Field(..., description="会话 ID")
    content: str = Field(..., description="模型回复内容")
    usage: Usage = Field(..., description="token 用量")
