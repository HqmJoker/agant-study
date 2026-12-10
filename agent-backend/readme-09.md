Day 09：实现角色 Prompt 模板

1. 实现不同角色 Prompt
今天至少实现三个角色。
角色	主要功能
Python Expert	Python 技术问答
Translator	中英文翻译
Code Reviewer	代码审查

2. 实现 PromptService
创建 app/services/prompt_service.py。

要求：
- 根据传入的 role 返回对应 Prompt。
- 至少支持三个角色。
- 角色不存在时，给出明确异常。
- 不要把所有 Prompt 写在一个很长的 if-else 中，考虑使用字典映射。

3. 改造 LLMService
Day 08 的 LLMService 主要接收一个 prompt，现在需要支持传入角色。
```
def chat(
    self,
    prompt: str,
    system_prompt: str,
    temperature: float = 0.7,
    top_p: float = 0.9,
    max_tokens: int = 1024
):
    pass
```
```
messages = [
    {
        "role": "system",
        "content": system_prompt
    },
    {
        "role": "user",
        "content": prompt
    }
]
```
4. 改造 Chat API
请求体可以增加一个 role 参数
