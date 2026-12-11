from fastapi import APIRouter, HTTPException
import logging

from app.services.extract_services import ExtractServices
from app.exceptions import LLMTimeoutError, LLMConnectionError, LLMProviderError, JSONParseError
from app.schemas.extract import ResumeRequest

logger = logging.getLogger(__name__)

extract_services = ExtractServices()

router = APIRouter(prefix="/extract", tags=["extract"])

@router.post("/resume")
def extract_resume(request: ResumeRequest):
    try:
        return extract_services.extract_resume(request.text)
    except LLMTimeoutError as e:
        raise HTTPException(status_code=504, detail="模型请求超时") from e

    except LLMConnectionError as e:
        raise HTTPException(status_code=502, detail="模型服务连接失败") from e

    except LLMProviderError as e:
        logger.warning("模型服务异常：%s", e)
        raise HTTPException(status_code=502, detail="模型服务暂时不可用") from e

    except JSONParseError as e:
        raise HTTPException(status_code=502, detail="模型输出格式错误") from e

    except Exception as e:
        logger.exception("简历提取发生未知异常")
        raise HTTPException(status_code=500, detail="服务器内部错误") from e

