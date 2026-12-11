from app.schemas.extract import ResumeInfo
from app.services.llm_service import LLMService

class ExtractServices:
    def __init__(self):
        self.llm_service = LLMService()

    def extract_resume(self, text: str) -> ResumeInfo:
        return self.llm_service.extract_resume(text)
