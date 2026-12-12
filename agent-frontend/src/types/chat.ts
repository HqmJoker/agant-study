export type AgentRole = 'python_expert' | 'translator' | 'code_reviewer'

export interface RoleOption {
  value: AgentRole
  label: string
  description: string
}

export const ROLE_OPTIONS: RoleOption[] = [
  {
    value: 'python_expert',
    label: 'Python 专家',
    description: '原理讲解、工程代码示例与性能优化建议',
  },
  {
    value: 'translator',
    label: '中英翻译专家',
    description: '直白通俗的技术与通用文本中英互译',
  },
  {
    value: 'code_reviewer',
    label: '代码审查专家',
    description: '排查潜在 Bug、安全风险与可维护性问题',
  },
]

export interface ChatRequest {
  conversation_id?: string | null
  prompt: string
  role: AgentRole
  temperature: number
  top_p: number
  max_tokens: number
}

export interface Usage {
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
}

export interface ChatResponse {
  conversation_id: string
  content: string
  usage: Usage
}

export interface HistoryMessageItem {
  conversation_id: string
  role: 'user' | 'assistant' | 'system' | string
  content: string
  created_at: string
}

export interface MessageHistoryResponse {
  conversation_id: string
  messages: HistoryMessageItem[]
}

export interface ConversationMeta {
  conversation_id: string
  title: string
  role?: AgentRole
  created_at?: string
  updated_at: string
}

export type MessageStatus = 'done' | 'streaming' | 'error'

export interface UIMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  createdAt: string
  status: MessageStatus
  errorMessage?: string
  usage?: Usage
}