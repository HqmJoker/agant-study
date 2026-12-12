import { request } from './http'
import { postSSE, type SSECallbacks } from './sse'
import type {
  ChatRequest,
  ChatResponse,
  ConversationMeta,
  MessageHistoryResponse,
} from '@/types/chat'

export function sendChat(payload: ChatRequest): Promise<ChatResponse> {
  return request<ChatResponse>('/chat', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function streamChat(
  payload: ChatRequest,
  callbacks: SSECallbacks,
  signal?: AbortSignal
): Promise<void> {
  return postSSE('/chat/stream', payload, callbacks, signal)
}

export function getConversationHistory(conversationId: string): Promise<MessageHistoryResponse> {
  return request<MessageHistoryResponse>(`/chat/${encodeURIComponent(conversationId)}/history`)
}

/**
 * 若后端已补充 GET /chat/conversations 接口，则优先使用后端列表；
 * 否则静默返回 null，由前端 localStorage 兜底。
 */
export async function fetchConversationsFromServer(): Promise<ConversationMeta[] | null> {
  try {
    return await request<ConversationMeta[]>('/chat/conversations')
  } catch {
    return null
  }
}