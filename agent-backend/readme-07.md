Day 07 实战：实现 Token 估算工具

实现一个简单的 Token 估算工具，具备以下功能：
1. 输入一段文本。
2. 计算文本的 Token 数量。
3. 估算输入 Token 和输出 Token。
4. 根据 Token 数量估算 API 调用成本。

扩展实战：设计 Token 预算

假设 AI Chat：
- 模型上下文窗口：128,000 Tokens。
- System Prompt：2,000 Tokens。
- 历史对话：30,000 Tokens。
- 用户当前输入：5,000 Tokens。
- 预留输出：4,000 Tokens。
那么剩余可用空间：
128000-2000-30000-5000-4000=87000

也就是说，还剩余 87,000 Tokens 的预算。