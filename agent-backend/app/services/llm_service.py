
import os
import json
import logging
from dotenv import load_dotenv
from openai import OpenAI, APIConnectionError, APIStatusError, APITimeoutError
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.exceptions import LLMTimeoutError, LLMConnectionError, LLMProviderError, JSONParseError
from app.schemas.chat import ChatResponse, Usage
from app.schemas.conversation import MessageHistory, Conversation
from app.schemas.extract import ResumeInfo
from app.services.conversation_service import ConversationService
from app.services.prompt_service import PromptService

load_dotenv()
logger = logging.getLogger(__name__)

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

    def chat_stream(
        self,
        prompt: str,
        role: str,
        db: Session,
        conversation_id: str | None = None,
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: int = 1024,
    ):
        if not 0 <= temperature <= 2:
            raise ValueError("temperature 参数不合法")

        if not 0 < top_p <= 1:
            raise ValueError("top_p 参数不合法")

        if max_tokens <= 0:
            raise ValueError("max_tokens 必须大于 0")

        messages = self.prepare_chat_messages(prompt, role, db, conversation_id)
        user_msg = {"role": "user", "content": prompt}
        messages.append(user_msg)

        def generate():
            content =  ""
            try:
                with self.client.chat.completions.create(
                    model = self.model,
                    messages = messages,
                    temperature = temperature,
                    top_p = top_p,
                    max_tokens = max_tokens,
                    stream=True,
                ) as resp:
                    for chunk in resp:
                        if not chunk.choices:
                            continue
                        cur_content = chunk.choices[0].delta.content
                        if not cur_content:  
                            continue
                        content += cur_content
                        yield self.format_sse({"content": cur_content})
                                    
                    new_msg = [
                        {**user_msg, "conversation_id": conversation_id},
                        {"role": "assistant", "content": content, "conversation_id": conversation_id},
                    ]
                
                try:
                    saved_conv_id = conversation_service.save_msg(db, conversation_id, new_msg)
                    yield f"event: meta\ndata: {json.dumps({'conversation_id': saved_conv_id}, ensure_ascii=False)}\n\n"
                except Exception as e:
                    logger.exception("保存聊天记录失败")
                    yield self.format_error("save_error", "模型回复生成成功，但聊天记录保存失败")
                    return

                yield self.format_sse("[DONE]")
            except APITimeoutError as e:
                logger.warning("模型流式请求超时：%s", e)
                yield self.format_error("timeout", "模型请求超时")
                return
            except APIConnectionError as e:
                logger.warning("模型流式连接失败：%s", e)
                yield self.format_error("connection_error", "模型服务连接失败")
                return
            except APIStatusError as e:
                logger.warning("模型服务返回错误：%s", e)
                yield self.format_error("provider_error", "模型服务暂时不可用")
                return
            except Exception:
                logger.exception("模型流式生成发生未知异常")
                yield self.format_error("stream_error", "模型生成过程中发生异常")
        return generate()
    def list_conversations(self, db: Session) -> list[Conversation]:
        return conversation_service.list_conversations(db)
    def get_history_msg(self, db: Session, conversation_id: str) -> MessageHistory:
        messages = conversation_service.get_history_msg(db, conversation_id)
        return MessageHistory(conversation_id = conversation_id, messages = messages)
    
    def prepare_chat_messages(self, prompt: str, role: str, db: Session, conversation_id: str | None,):
        if not prompt.strip():
            raise ValueError("Prompt 不能为空")

        system_prompt = prompt_service.get_system_prompt(role)

        messages = []

        if conversation_id:
            history = conversation_service.get_history_msg(db, conversation_id)

            messages = [
                {"role": msg.role, "content": msg.content}
                for msg in history
            ]

            db.rollback()

        messages.insert(0, {"role": "system", "content": system_prompt})

        return messages

    def extract_resume(self, text: str) -> ResumeInfo:
        if not text.strip():
            raise ValueError("简历内容不能为空")

        system_prompt = prompt_service.get_system_prompt("resume_analysis")
        json_instruction = (
            "\n\n请仅输出如下 JSON 结构，不要包含多余文字："
            '{"experience_years": int, "technical_stack": [str], '
            '"learning_direction": [str], "career_goal": str}'
        )
        messages = [
            {"role": "system", "content": system_prompt + json_instruction},
            {"role": "user", "content": text},
        ]
        try:
            resp = self.client.chat.completions.create(
                model = self.model,
                messages = messages,
                temperature = 0.7,
                top_p = 0.9,
                max_tokens = 1024,
                response_format = {"type": "json_object"},
            )

            if not resp.choices:
                raise LLMProviderError("模型未返回有效结果")

            content = resp.choices[0].message.content

            if not content:
                raise LLMProviderError("模型返回内容为空")

            try:
                data = json.loads(content)
            except json.JSONDecodeError as e:
                raise JSONParseError("模型回复解析 JSON 失败") from e

            try:
                return ResumeInfo.model_validate(data)
            except ValidationError as e:
                raise JSONParseError("模型回复数据校验失败") from e

        except APITimeoutError as e:
            raise LLMTimeoutError("模型请求超时") from e

        except APIConnectionError as e:
            raise LLMConnectionError("模型服务连接失败") from e

        except APIStatusError as e:
            raise LLMProviderError(f"模型服务返回错误，状态码：{e.status_code}") from e

        except (JSONParseError, LLMProviderError):
            raise

        except Exception as e:
            raise LLMProviderError("模型服务发生未知异常") from e

    @staticmethod
    def format_sse(data: dict | str) -> str:
        if isinstance(data, dict):
            data = json.dumps(data, ensure_ascii=False)
        return f"data: {data}\n\n"
    @staticmethod
    def format_error(error_type: str, message: str) -> str:
        data = {
            "type": error_type,
            "error": message,
        }
        return f"event: error\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"