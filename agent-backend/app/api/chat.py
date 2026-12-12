import logging
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import json

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm_service import LLMService
from app.exceptions import LLMTimeoutError, LLMConnectionError, LLMProviderError, ConversationNotFoundError
from app.database import get_db
from app.schemas.conversation import MessageHistory, Conversation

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
    
    except ConversationNotFoundError as e:
        logger.warning("会话不存在：%s", e)

        raise HTTPException(
            status_code=404,
            detail="会话不存在",
        ) from e

    except Exception:
        logger.exception("聊天接口发生未知异常")

        raise HTTPException(
            status_code=500,
            detail="服务器内部错误",
        )

@router.post("/stream")
def chat_stream(request: ChatRequest, db: Session = Depends(get_db)) -> StreamingResponse:

    try:
        return StreamingResponse(
            llm_service.chat_stream(
                prompt=request.prompt,
                role=request.role,
                db=db,
                conversation_id=request.conversation_id,
                temperature=request.temperature,
                top_p=request.top_p,
                max_tokens=request.max_tokens,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            }
        )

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
    
    except ConversationNotFoundError as e:
        logger.warning("会话不存在：%s", e)

        raise HTTPException(
            status_code=404,
            detail="会话不存在",
        ) from e

    except Exception:
        logger.exception("聊天接口发生未知异常")

        raise HTTPException(
            status_code=500,
            detail="服务器内部错误",
        )

@router.get("/conversations", response_model=list[Conversation])
def list_conversations(db: Session = Depends(get_db)) -> list[Conversation]:
    return llm_service.list_conversations(db)

@router.get("/{conversation_id}/history", response_model = MessageHistory)
def get_history(conversation_id: str, db: Session = Depends(get_db)) -> MessageHistory:
    try:
        msgs = llm_service.get_history_msg(db, conversation_id)
    except ConversationNotFoundError:
        raise HTTPException(status_code=404, detail="会话不存在")
    return msgs

@router.post("/test")
def stream():
    def generate_stream():
        for text in ["你好", "我是", "Python", "专家"]:
            yield f"data: {json.dumps({'content': text}, ensure_ascii=False)}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )
