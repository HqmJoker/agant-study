import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import {
  fetchConversationsFromServer,
  getConversationHistory,
  sendChat,
  streamChat,
} from '@/api/chat'
import { ApiError } from '@/api/http'
import { useConfigStore } from './configStore'
import {
  calculateContextBudget,
  estimateCostUsd,
  estimateTextTokens,
} from '@/utils/tokenEstimator'
import type { ConversationMeta, UIMessage, Usage } from '@/types/chat'

const CONV_STORAGE_KEY = 'agent_workbench_conversations_v1'

function createLocalId(): string {
  return `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
}

function loadLocalConversations(): ConversationMeta[] {
  try {
    const raw = localStorage.getItem(CONV_STORAGE_KEY)
    return raw ? (JSON.parse(raw) as ConversationMeta[]) : []
  } catch {
    return []
  }
}

function saveLocalConversations(list: ConversationMeta[]) {
  localStorage.setItem(CONV_STORAGE_KEY, JSON.stringify(list))
}

export const useChatStore = defineStore('chat', () => {
  const configStore = useConfigStore()

  const conversations = ref<ConversationMeta[]>(loadLocalConversations())
  const activeConversationId = ref<string | null>(null)
  const messages = ref<UIMessage[]>([])
  const isGenerating = ref(false)
  const isLoadingHistory = ref(false)
  const lastUsage = ref<Usage | null>(null)
  const draftPrompt = ref('')

  let abortController: AbortController | null = null

  const activeConversation = computed(() =>
    conversations.value.find((c) => c.conversation_id === activeConversationId.value) || null
  )

  const contextBudget = computed(() => {
    const systemTokens = 350
    const historyTokens = messages.value.reduce(
      (sum, msg) => sum + estimateTextTokens(msg.content),
      0
    )
    const userTokens = estimateTextTokens(draftPrompt.value)
    return calculateContextBudget({
      context_limit: configStore.contextLimit,
      system_tokens: systemTokens,
      history_tokens: historyTokens,
      user_tokens: userTokens,
      reserved_output_tokens: configStore.max_tokens,
    })
  })

  const estimatedCost = computed(() => {
    const inputTokens = lastUsage.value
      ? lastUsage.value.prompt_tokens
      : Math.max(0, contextBudget.value.used_tokens - configStore.max_tokens)
    const outputTokens = lastUsage.value
      ? lastUsage.value.completion_tokens
      : estimateTextTokens(
          messages.value.filter((m) => m.role === 'assistant').slice(-1)[0]?.content || ''
        )

    return estimateCostUsd({
      input_tokens: inputTokens,
      output_tokens: outputTokens,
      input_price_per_1m: configStore.inputPricePer1M,
      output_price_per_1m: configStore.outputPricePer1M,
    })
  })

  function upsertConversationMeta(conversationId: string, firstPrompt: string) {
    const now = new Date().toISOString()
    const trimmed = firstPrompt.trim()
    const title = trimmed.length > 30 ? `${trimmed.slice(0, 30)}...` : trimmed || '新对话'
    const idx = conversations.value.findIndex((c) => c.conversation_id === conversationId)

    if (idx === -1) {
      conversations.value.unshift({
        conversation_id: conversationId,
        title,
        role: configStore.role,
        created_at: now,
        updated_at: now,
      })
    } else {
      conversations.value[idx] = {
        ...conversations.value[idx],
        role: configStore.role,
        updated_at: now,
      }
      const [item] = conversations.value.splice(idx, 1)
      conversations.value.unshift(item)
    }

    saveLocalConversations(conversations.value)
  }

  async function syncConversations() {
    const serverList = await fetchConversationsFromServer()
    if (serverList !== null) {
      const localRoleMap = new Map(
        conversations.value
          .filter((c) => c.role)
          .map((c) => [c.conversation_id, c.role])
      )
      conversations.value = serverList.map((item) => ({
        ...item,
        role: item.role ?? localRoleMap.get(item.conversation_id),
      }))
      saveLocalConversations(conversations.value)
    }
  }

  function startNewConversation() {
    stopGeneration()
    activeConversationId.value = null
    messages.value = []
    lastUsage.value = null
  }

  async function selectConversation(conversationId: string) {
    if (activeConversationId.value === conversationId && messages.value.length > 0) {
      return
    }
    stopGeneration()
    activeConversationId.value = conversationId
    isLoadingHistory.value = true
    lastUsage.value = null

    try {
      const history = await getConversationHistory(conversationId)
      messages.value = history.messages
        .filter((m) => m.role === 'user' || m.role === 'assistant')
        .map((m, idx) => ({
          id: `${conversationId}_${idx}`,
          role: m.role as 'user' | 'assistant',
          content: m.content,
          createdAt: m.created_at,
          status: 'done',
        }))

      const matched = conversations.value.find((c) => c.conversation_id === conversationId)
      if (matched?.role) {
        configStore.role = matched.role
      }
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : '加载历史记录失败'
      messages.value = [
        {
          id: createLocalId(),
          role: 'assistant',
          content: '',
          createdAt: new Date().toISOString(),
          status: 'error',
          errorMessage: msg,
        },
      ]
    } finally {
      isLoadingHistory.value = false
    }
  }

  function removeLocalConversation(conversationId: string) {
    conversations.value = conversations.value.filter(
      (c) => c.conversation_id !== conversationId
    )
    saveLocalConversations(conversations.value)
    if (activeConversationId.value === conversationId) {
      startNewConversation()
    }
  }

  function stopGeneration() {
    if (abortController) {
      abortController.abort()
      abortController = null
    }
    isGenerating.value = false
    const lastMsg = messages.value[messages.value.length - 1]
    if (lastMsg && lastMsg.role === 'assistant' && lastMsg.status === 'streaming') {
      lastMsg.status = 'done'
      if (!lastMsg.content) {
        lastMsg.content = '（已停止生成）'
      }
    }
  }

  async function sendMessage(rawPrompt: string) {
    const prompt = rawPrompt.trim()
    if (!prompt || isGenerating.value) return

    const userMsg: UIMessage = {
      id: createLocalId(),
      role: 'user',
      content: prompt,
      createdAt: new Date().toISOString(),
      status: 'done',
    }

    const assistantMsg: UIMessage = {
      id: createLocalId(),
      role: 'assistant',
      content: '',
      createdAt: new Date().toISOString(),
      status: 'streaming',
    }

    messages.value.push(userMsg, assistantMsg)
    isGenerating.value = true

    const payload = {
      conversation_id: activeConversationId.value,
      prompt,
      role: configStore.role,
      temperature: configStore.temperature,
      top_p: configStore.top_p,
      max_tokens: configStore.max_tokens,
    }

    const targetMsg = messages.value[messages.value.length - 1]

    if (!configStore.streamEnabled) {
      try {
        const resp = await sendChat(payload)
        targetMsg.content = resp.content
        targetMsg.status = 'done'
        targetMsg.usage = resp.usage
        lastUsage.value = resp.usage

        activeConversationId.value = resp.conversation_id
        upsertConversationMeta(resp.conversation_id, prompt)
      } catch (err) {
        targetMsg.status = 'error'
        targetMsg.errorMessage = err instanceof ApiError ? err.detail : '请求失败，请检查后端服务'
      } finally {
        isGenerating.value = false
      }
      return
    }

    abortController = new AbortController()
    try {
      await streamChat(
        payload,
        {
          onChunk: (chunk) => {
            targetMsg.content += chunk
          },
          onMeta: (meta) => {
            if (meta.conversation_id) {
              activeConversationId.value = meta.conversation_id
              upsertConversationMeta(meta.conversation_id, prompt)
            }
          },
          onError: (_type, message) => {
            targetMsg.status = 'error'
            targetMsg.errorMessage = message
          },
          onDone: () => {
            if (targetMsg.status === 'streaming') {
              targetMsg.status = 'done'
            }
            if (activeConversationId.value) {
              upsertConversationMeta(activeConversationId.value, prompt)
            }
          },
        },
        abortController.signal
      )
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        targetMsg.status = 'done'
      } else {
        targetMsg.status = 'error'
        targetMsg.errorMessage = err instanceof ApiError ? err.detail : '流式连接失败'
      }
    } finally {
      abortController = null
      isGenerating.value = false
      if (targetMsg.status === 'streaming') {
        targetMsg.status = 'done'
      }
    }
  }

  return {
    conversations,
    activeConversationId,
    activeConversation,
    messages,
    isGenerating,
    isLoadingHistory,
    lastUsage,
    draftPrompt,
    contextBudget,
    estimatedCost,
    syncConversations,
    startNewConversation,
    selectConversation,
    removeLocalConversation,
    stopGeneration,
    sendMessage,
  }
})