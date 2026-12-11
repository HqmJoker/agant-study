今天的项目实战：给 AI Chat 增加流式聊天接口
现在把前面的知识应用到你自己的项目。

你已经有：
- FastAPI。
- LLMService。
- ConversationService。
- PromptService。
- SQLite + SQLAlchemy。
- 多轮对话历史管理。
今天不要推翻这些代码，只增加流式能力。
1. 项目结构
在原有项目上扩展：
agent-backend/
├── app/
│   ├── api/
│   │   └── chat.py
│   ├── services/
│   │   ├── llm_service.py
│   │   └── conversation_service.py
│   └── ...


今天主要修改：
- app/services/llm_service.py
- app/api/chat.py
2. 新增接口
保留原来的：
POST /chat


新增：
POST /chat/stream


请求参数继续使用你之前的 ChatRequest：
{
  "conversation_id": null,
  "prompt": "请介绍一下 Python 的生成器",
  "role": "python_expert",
  "temperature": 0.7,
  "top_p": 0.9,
  "max_tokens": 1024
}


3. 接口执行流程
1. 接收聊天请求
   
   接收 prompt、role、conversation_id 等参数。
2. 读取历史对话
   
   如果 conversation_id 存在，查询之前保存的消息。
3. 组装 messages
   
   System Prompt + 历史消息 + 当前 User 消息。
4. 请求模型
   
   设置 stream=True。
5. 持续返回内容
   
   使用生成器 yield SSE 格式的数据。
6. 保存对话
   
   将完整 User 消息和 Assistant 回复保存到数据库。
7. 结束流
   
   发送结束标记。

4. LLMService 需要实现什么？
建议增加一个方法：
def chat_stream(    self,    prompt: str,    role: str,    db: Session,    conversation_id: str | None = None,    temperature: float = 0.7,    top_p: float = 0.9,    max_tokens: int = 1024,):    ...



注意：这是同步 OpenAI SDK，因此你可以先使用同步生成器，不必为了流式输出立即改成 async def 和异步 SDK。

方法内部重点完成：
1. 参数校验。
2. 查询历史消息。
3. 组装 System、User、历史消息。
4. 调用模型，设置 stream=True。
5. 遍历 chunk，获取 delta.content。
6. 使用 yield 逐段产生内容。
7. 拼接完整 Assistant 回复。
8. 模型正常结束后保存 User 和 Assistant 消息。
这里有一个重要的工程要求：

模型生成过程中，不要把每个 chunk 都单独保存成一条 Message。

例如模型返回：
你
好
，
我
是
Python 专家


数据库应该保存一条完整的 Assistant 消息：
你好，我是 Python 专家


也就是：使用字符串累积内容，正常生成结束后再保存完整消息。

另外，流式响应一旦开始发送 HTTP 响应，通常就无法再修改 HTTP 状态码。因此模型调用发生错误时，需要通过 SSE 的错误事件通知前端，而不能指望像普通接口那样返回一个新的 502 响应。

你可以定义：
event: error
data: {"message":"模型服务暂时不可用"}


还需要考虑客户端中途断开连接：不要把不完整的 Assistant 回复当作完整答案保存。第一版可以先明确中断时的处理策略，后续再增加消息状态管理。
5. API 层需要实现什么？
在 app/api/chat.py 中新增：
@router.post("/stream")def chat_stream(    request: ChatRequest,    db: Session = Depends(get_db)):    return StreamingResponse(        llm_service.chat_stream(            ...        ),        media_type="text/event-stream",        headers={            "Cache-Control": "no-cache",            "X-Accel-Buffering": "no",        }    )



这里省略的部分由你自己完成，重点是理解：
- 为什么 API 返回 StreamingResponse？
- 为什么 Service 返回生成器？
- 为什么需要 media_type="text/event-stream"？