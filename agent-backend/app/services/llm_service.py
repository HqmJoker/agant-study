
import os
import json
from dotenv import load_dotenv
from openai import OpenAI, APIConnectionError, APIStatusError, APITimeoutError
from sqlalchemy.orm import Session
from fastapi.responses import StreamingResponse

from app.exceptions import LLMTimeoutError, LLMConnectionError, LLMProviderError, ConversationNotFoundError
from app.schemas.chat import ChatResponse, Usage
from app.schemas.conversation import MessageHistory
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
            messages = []
            if conversation_id:
                history = conversation_service.get_history_msg(db, conversation_id)
                messages = [
                    {
                        "role": msg.role,
                        "content": msg.content
                    }
                    for msg in history
                ]
            # 结束只读事务
            db.rollback()
            
            system_prompt = prompt_service.get_system_prompt(role)
            messages.insert(0, {"role": "system", "content": system_prompt})

            user_msg = {"role": "user", "content": prompt}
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
            new_msg = [
                {**user_msg, "conversation_id": conversation_id},
                {"role": "assistant", "content": content, "conversation_id": conversation_id},
            ]
            conversation_id = conversation_service.save_msg(db, conversation_id, new_msg)
            
            # 提取 Token 使用量
            usage = resp.usage

            return ChatResponse(
                conversation_id = conversation_id,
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

        except ConversationNotFoundError as e:
            raise

    async def chat_stream(
        self,
        prompt: str,
        role: str,
        db: Session,
        conversation_id: str | None = None,
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: int = 1024,
    ) -> StreamingResponse:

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
            messages = []
            if conversation_id:
                history = conversation_service.get_history_msg(db, conversation_id)
                messages = [
                    {
                        "role": msg.role,
                        "content": msg.content
                    }
                    for msg in history
                ]
            # 结束只读事务
            db.rollback()
            
            system_prompt = prompt_service.get_system_prompt(role)
            messages.insert(0, {"role": "system", "content": system_prompt})

            user_msg = {"role": "user", "content": prompt}
            messages.append(user_msg)

            try:
                resp = self.client.chat.completions.create(
                    model = self.model,
                    messages = messages,
                    temperature = temperature,
                    top_p = top_p,
                    max_tokens = max_tokens,
                    stream=True,
                )
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e), 'type': 'stream_error'})}\n\n"
                return                      # ← 关键：终止，不保存

            content =  ""

            try:
                for chunk in resp:
                        if chunk.choices and chunk.choices[0].delta.content:
                            cur_content = chunk.choices[0].delta.content
                            content += cur_content
                            if cur_content:
                                yield cur_content
                            
            except Exception as e:
                error_data = {"error": str(e), "type": "stream_error"}
                yield f"data: {json.dumps(error_data)}\n\n"
                return # 防止程序继续往下走
                
            new_msg = [
                {**user_msg, "conversation_id": conversation_id},
                {"role": "assistant", "content": content, "conversation_id": conversation_id},
            ]

            conversation_id = conversation_service.save_msg(db, conversation_id, new_msg)

        except APITimeoutError as e:
            raise LLMTimeoutError("模型请求超时") from e

        except APIConnectionError as e:
            raise LLMConnectionError("模型服务连接失败") from e

        except APIStatusError as e:
            raise LLMProviderError(f"模型服务返回错误，状态码：{e.status_code}") from e

        except ConversationNotFoundError as e:
            raise

    def get_history_msg(self, db: Session, conversation_id: str) -> MessageHistory:
        messages = conversation_service.get_history_msg(db, conversation_id)
        return MessageHistory(conversation_id = conversation_id, messages = messages)
