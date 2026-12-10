Day 10：改造现有 agent-backend

今天不只是用 Python 列表模拟历史消息，而是要让你的项目真正支持：
- 创建新会话。
- 继续已有会话。
- 保存历史消息。
- 根据会话 ID 获取历史消息。
- 将历史消息传给 LLM。
- 返回本轮回答。

agent-backend/
├── app/
│   ├── api/
│   │   ├── chat.py
│   │   └── users.py
│   ├── models/
│   │   ├── user.py
│   │   └── conversation.py       # 新增
│   ├── schemas/
│   │   ├── chat.py               # 修改
│   │   └── conversation.py       # 新增
│   ├── services/
│   │   ├── llm_service.py        # 修改
│   │   ├── prompt_service.py
│   │   └── conversation_service.py  # 新增
│   └── ...

2. 数据库设计
今天需要建立两张表。

conversations：会话表
字段	类型	说明
id	Integer	主键
conversation_id	String	唯一会话 ID
title	String	会话标题
created_at	DateTime	创建时间
updated_at	DateTime	更新时间

messages：消息表
字段	类型	说明
id	Integer	主键
conversation_id	String	所属会话 ID
role	String	user / assistant
content	Text	消息内容
created_at	DateTime	消息创建时间

两张表的关系：
Conversation
    |
    | 1:N
    |
    v
Message
    ├── User Message
    ├── Assistant Message
    ├── User Message
    └── Assistant Message


这里建议给 messages.conversation_id 建立外键，并为查询历史消息的字段建立索引。

今天先不增加用户登录和多租户隔离，避免范围扩大。后续可以再将会话和用户关联起来。
3. API 接口设计
今天主要改造原来的 /chat 接口。
POST /chat
请求参数建议：
{
  "conversation_id": null,
  "prompt": "我叫张三，是一名前端工程师",
  "role": "python_expert",
  "temperature": 0.7,
  "top_p": 0.9,
  "max_tokens": 1024
}


其中：
- conversation_id 为空：创建新会话。
- conversation_id 有值：继续已有会话。
- prompt：当前用户输入。
- role：使用 Day09 的角色 Prompt。
响应：
{
  "conversation_id": "conv_xxxxxx",
  "content": "你好，张三！很高兴认识你。",
  "usage": {
    "prompt_tokens": 30,
    "completion_tokens": 15,
    "total_tokens": 45
  }
}


这里的 Token 数值仅为响应结构示例。
GET /chat/{conversation_id}/history
获取某个会话的完整历史记录。

响应示例：
{
  "conversation_id": "conv_xxxxxx",
  "messages": [
    {
      "role": "user",
      "content": "我叫张三，是一名前端工程师"
    },
    {
      "role": "assistant",
      "content": "你好，张三！很高兴认识你。"
    }
  ]
}


4. 核心业务执行逻辑
这是今天最重要的代码逻辑，你需要自己实现。
接收 POST /chat
       |
       v
检查 conversation_id
       |
       +---- 不存在
       |       |
       |       v
       |    创建会话
       |
       +---- 已存在
               |
               v
          查询会话是否存在
               |
               v
          获取历史消息
               |
               v
          获取 System Prompt
               |
               v
       组合 messages 数组
               |
               v
          调用 LLM API
               |
               v
          获取模型回复
               |
               v
          保存本轮消息
          ├── User
          └── Assistant
               |
               v
          返回响应


LLMService 需要怎样调整？
Day08 的 LLMService 只能接收一个 prompt。

现在需要让它支持完整的消息数组。

例如：
messages = [    {"role": "system", "content": system_prompt},    {"role": "user", "content": "我叫张三"},    {"role": "assistant", "content": "你好，张三！"},    {"role": "user", "content": "我叫什么？"},]



你需要思考如何修改：
def chat(...):



使它可以接收 messages，而不是只能接收单个 prompt。

注意：System Prompt 仍然由 Day09 的 PromptService 提供，不要把角色 Prompt 的管理逻辑重新塞进 LLMService。


验收场景
至少完成以下四轮对话：
轮次	用户输入	预期结果
第一轮	我叫张三，是一名前端工程师	模型正常回复
第二轮	我叫什么？	知道用户叫张三
第三轮	我的职业是什么？	知道用户是前端工程师
第四轮	新建另一个会话，问我叫什么	不应该知道之前会话中的名字

最后再验证：
1. 重启 FastAPI 服务。
2. 使用原来的 conversation_id 继续对话。
3. 确认历史消息依然存在。
4. 确认模型仍然能够回答之前的上下文问题。