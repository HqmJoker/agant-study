import { ApiError, request } from './http'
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
 * 若后端已实现 GET /chat/conversations 接口，返回列表（空库时返回 []）；
 * 若后端未实现或不可用，返回 null 交由前端 localStorage 兜底。
 */
export async function fetchConversationsFromServer(): Promise<ConversationMeta[] | null> {
  try {
    return await request<ConversationMeta[]>('/chat/conversations')
  } catch (err) {
    if (err instanceof ApiError && (err.status === 404 || err.status === 405)) {
      return null
    }
    return null
  }
}