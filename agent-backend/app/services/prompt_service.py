from app.prompts import PYTHON_EXPERT_PROMPT, TRANSLATOR_PROMPT, CODE_REVIEW_PROMPT, RESUME_ANALYSIS_PROMPT

class PromptService:
    def __init__(self):
        self.role_prompt = {
            "python_expert": PYTHON_EXPERT_PROMPT,
            "translator": TRANSLATOR_PROMPT,
            "code_reviewer": CODE_REVIEW_PROMPT,
            "resume_analysis": RESUME_ANALYSIS_PROMPT,
        }

    def get_system_prompt(self, role: str) -> str:
        """
        根据角色获取对应的 System Prompt。
        """
        if role not in self.role_prompt:
            raise ValueError(f"无效的角色名称: {role}")

        return self.role_prompt[role]
