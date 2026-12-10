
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
