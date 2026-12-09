import logging

from fastapi import APIRouter, HTTPException

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm_service import LLMService
from app.exceptions import (
    LLMTimeoutError,
    LLMConnectionError,
    LLMProviderError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])

llm_service = LLMService()

@router.post("", response_model = ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:

    try:
        resp = llm_service.chat(
            prompt=request.prompt,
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