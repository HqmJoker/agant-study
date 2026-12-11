Day12 实战任务：结构化信息提取 API

实战目标： 用户输入一段自然语言，调用 LLM 提取简历信息，最终返回符合 Pydantic 模型的数据。
1. 项目结构
新增以下文件：
agent-backend/
└── app/
    ├── api/
    │   └── extract.py          # 新增：结构化提取接口
    ├── schemas/
    │   └── extract.py          # 新增：数据结构定义
    └── services/
        └── extract_service.py  # 新增：提取业务逻辑


2. 第一步：定义 Pydantic Schema
创建 app/schemas/extract.py。

要求定义一个 ResumeInfo：
字段	类型	约束
experience_years	int	大于等于 0
technical_stack	list[str]	技术栈
learning_direction	list[str]	学习方向
career_goal	str	求职目标

额外要求：
- 所有字段必填。
- 不允许额外字段。
- 为字段添加描述。
- 使用 Pydantic V2。
3. 第二步：实现 ExtractService
创建 app/services/extract_service.py。

需要实现：
class ExtractService:    def extract_resume(self, text: str) -> ResumeInfo:        ...



执行流程：
1. 接收用户输入的简历文本。
2. 生成 System Prompt。
3. 调用 LLM API。
4. 获取模型返回的 JSON。
5. 使用 json.loads() 解析。
6. 使用 ResumeInfo.model_validate() 校验。
7. 返回 ResumeInfo。
今天先使用 json_object 模式实现，不强制使用 json_schema，避免你当前第三方兼容平台的功能支持情况影响学习进度。
4. 第三步：实现 FastAPI 接口
创建 app/api/extract.py：
POST /extract/resume


请求示例：
{
  "text": "我有7年前端开发经验，熟悉Vue、TypeScript和Node.js，目前正在学习Python和Agent，希望转型AI应用开发。"
}


预期响应：
{
  "experience_years": 7,
  "technical_stack": [
    "Vue",
    "TypeScript",
    "Node.js"
  ],
  "learning_direction": [
    "Python",
    "Agent"
  ],
  "career_goal": "AI 应用开发工程师"
}


将路由注册到 main.py。
5. 第四步：异常处理
重点考虑：
- 模型 API 请求失败。
- 模型返回空内容。
- JSON 格式解析失败。
- Pydantic 数据验证失败。
不要将所有异常都简单地转换成 HTTP 500，需要合理区分模型服务错误和模型输出格式错误。