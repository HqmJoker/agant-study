from pydantic import BaseModel, Field, ConfigDict

class ResumeRequest(BaseModel):
    text: str = Field(..., min_length=1, description="简历原始文本")

class ResumeInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    experience_years: int = Field(..., ge=0, description="工作年限，必须大于等于0")
    technical_stack: list[str] = Field(..., description="简历中明确提到的技术栈")
    learning_direction: list[str] = Field(..., description="当前正在学习或计划学习的方向")
    career_goal: str = Field(..., description="求职目标")