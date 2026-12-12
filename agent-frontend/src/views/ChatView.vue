<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import {
  ArrowDown,
  PanelRightClose,
  PanelRightOpen,
  Send,
  Sparkles,
  Square,
} from 'lucide-vue-next'
import MessageBubble from '@/components/chat/MessageBubble.vue'
import ChatInspector from '@/components/chat/ChatInspector.vue'
import { useChatStore } from '@/stores/chatStore'
import { useConfigStore } from '@/stores/configStore'
import { useAutoScroll } from '@/composables/useAutoScroll'
import { ROLE_OPTIONS } from '@/types/chat'

const chatStore = useChatStore()
const configStore = useConfigStore()

const scrollContainerRef = ref<HTMLElement | null>(null)
const { isAtBottom, handleScroll, scrollToBottom } = useAutoScroll(scrollContainerRef)

const currentRoleLabel = computed(
  () => ROLE_OPTIONS.find((r) => r.value === configStore.role)?.label || configStore.role
)

const starterPrompts = [
  '解释一下 Python asyncio 的事件循环原理，并给一个并发请求示例。',
  '把这段话翻译成通俗中文：RAG improves LLM factuality by grounding responses in retrieved external knowledge.',
  '帮我做一段 Python 代码审查：在 SQLAlchemy 事务中先查询后开启 begin() 有什么风险？',
]

watch(
  () => [
    chatStore.messages.length,
    chatStore.messages[chatStore.messages.length - 1]?.content,
  ],
  () => {
    scrollToBottom(false)
  }
)

function handleSend() {
  const text = chatStore.draftPrompt.trim()
  if (!text || chatStore.isGenerating) return
  chatStore.draftPrompt = ''
  chatStore.sendMessage(text)
  scrollToBottom(true)
}

function handleKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    handleSend()
  }
}

function useStarterPrompt(prompt: string) {
  chatStore.draftPrompt = prompt
  handleSend()
}
</script>

<template>
  <div class="chat-page">
    <div class="chat-main">
      <header class="chat-header">
        <div class="header-left">
          <h2 class="page-title">
            {{ chatStore.activeConversation?.title || '新对话' }}
          </h2>
          <span class="role-pill">{{ currentRoleLabel }}</span>
          <span class="mode-pill">
            {{ configStore.streamEnabled ? 'SSE 流式' : '标准响应' }}
          </span>
        </div>

        <button
          type="button"
          class="btn btn-ghost"
          @click="configStore.inspectorOpen = !configStore.inspectorOpen"
        >
          <PanelRightClose v-if="configStore.inspectorOpen" :size="16" />
          <PanelRightOpen v-else :size="16" />
          <span>{{ configStore.inspectorOpen ? '收起面板' : '参数面板' }}</span>
        </button>
      </header>

      <div ref="scrollContainerRef" class="message-list" @scroll="handleScroll">
        <div v-if="chatStore.isLoadingHistory" class="empty-state">
          正在加载历史对话...
        </div>

        <div v-else-if="chatStore.messages.length === 0" class="welcome-box">
          <div class="welcome-icon">
            <Sparkles :size="24" />
          </div>
          <h3>开始 AI 工程对话</h3>
          <p>支持多轮上下文持久化、角色 System Prompt 切换、SSE 流式输出与 Markdown 渲染。</p>

          <div class="starter-list">
            <button
              v-for="(item, index) in starterPrompts"
              :key="index"
              type="button"
              class="starter-card"
              @click="useStarterPrompt(item)"
            >
              {{ item }}
            </button>
          </div>
        </div>

        <template v-else>
          <MessageBubble
            v-for="msg in chatStore.messages"
            :key="msg.id"
            :message="msg"
          />
        </template>

        <button
          v-if="!isAtBottom && chatStore.messages.length > 0"
          type="button"
          class="scroll-bottom-btn"
          @click="scrollToBottom(true)"
        >
          <ArrowDown :size="14" />
          回到底部
        </button>
      </div>

      <footer class="composer-wrap">
        <div class="composer">
          <textarea
            v-model="chatStore.draftPrompt"
            class="composer-input"
            rows="3"
            placeholder="输入你的问题...（Enter 发送，Shift + Enter 换行）"
            @keydown="handleKeydown"
          />
          <div class="composer-actions">
            <span class="hint">
              已用上下文约 {{ chatStore.contextBudget.used_tokens }} /
              {{ configStore.contextLimit }} tokens
            </span>

            <button
              v-if="chatStore.isGenerating"
              type="button"
              class="btn btn-danger"
              @click="chatStore.stopGeneration"
            >
              <Square :size="14" />
              停止生成
            </button>

            <button
              v-else
              type="button"
              class="btn btn-primary"
              :disabled="!chatStore.draftPrompt.trim()"
              @click="handleSend"
            >
              <Send :size="14" />
              发送
            </button>
          </div>
        </div>
      </footer>
    </div>

    <ChatInspector v-if="configStore.inspectorOpen" />
  </div>
</template>

<style scoped>
.chat-page {
  display: flex;
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.chat-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  height: 100%;
  position: relative;
}

.chat-header {
  height: 54px;
  flex-shrink: 0;
  padding: 0 20px;
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--bg-panel);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.page-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 340px;
}

.role-pill,
.mode-pill {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid var(--border-color);
  background: var(--bg-card);
  color: var(--text-secondary);
}

.role-pill {
  color: #9bb8ff;
  border-color: rgba(79, 124, 255, 0.35);
  background: var(--accent-soft);
}

.message-list {
  flex: 1;
  overflow-y: auto;
  padding: 24px 20px;
  display: flex;
  flex-direction: column;
  gap: 20px;
  position: relative;
}

.empty-state {
  margin: auto;
  color: var(--text-muted);
}

.welcome-box {
  margin: auto;
  max-width: 660px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.welcome-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: var(--accent-soft);
  color: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 12px;
}

.welcome-box h3 {
  margin: 0 0 6px;
  font-size: 18px;
}

.welcome-box p {
  margin: 0 0 20px;
  color: var(--text-secondary);
}

.starter-list {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.starter-card {
  text-align: left;
  padding: 12px 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-color);
  background: var(--bg-panel);
  color: var(--text-secondary);
  transition: all 0.15s ease;
}

.starter-card:hover {
  border-color: var(--accent);
  color: var(--text-primary);
  background: var(--bg-card);
}

.scroll-bottom-btn {
  position: sticky;
  bottom: 10px;
  align-self: center;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid var(--border-color);
  background: var(--bg-card);
  color: var(--text-primary);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
}

.composer-wrap {
  padding: 12px 20px 18px;
  border-top: 1px solid var(--border-color);
  background: var(--bg-app);
}

.composer {
  max-width: 860px;
  margin: 0 auto;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  background: var(--bg-panel);
  padding: 10px 12px;
  transition: border-color 0.15s ease;
}

.composer:focus-within {
  border-color: var(--accent);
}

.composer-input {
  width: 100%;
  border: none;
  background: transparent;
  resize: none;
  outline: none;
  color: var(--text-primary);
  line-height: 1.5;
}

.composer-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 8px;
}

.hint {
  font-size: 12px;
  color: var(--text-muted);
}
</style>