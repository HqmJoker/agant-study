<script setup lang="ts">
import { computed, ref } from 'vue'
import { AlertCircle, Bot, Check, Copy, User } from 'lucide-vue-next'
import { renderMarkdown } from '@/utils/markdown'
import type { UIMessage } from '@/types/chat'

const props = defineProps<{
  message: UIMessage
}>()

const copied = ref(false)

const renderedHtml = computed(() => {
  if (props.message.role === 'user') return ''
  return renderMarkdown(props.message.content)
})

async function copyFullMessage() {
  if (!props.message.content) return
  await navigator.clipboard.writeText(props.message.content)
  copied.value = true
  setTimeout(() => {
    copied.value = false
  }, 1500)
}

async function handleBodyClick(event: MouseEvent) {
  const target = event.target as HTMLElement | null
  if (!target || !target.classList.contains('copy-code-btn')) return

  const codeEl = target.closest('.code-block')?.querySelector('code')
  if (!codeEl?.textContent) return

  await navigator.clipboard.writeText(codeEl.textContent)
  const original = target.textContent
  target.textContent = '已复制'
  setTimeout(() => {
    target.textContent = original || '复制'
  }, 1500)
}
</script>

<template>
  <div class="msg-row" :class="message.role">
    <div class="avatar" :class="message.role">
      <User v-if="message.role === 'user'" :size="16" />
      <Bot v-else :size="16" />
    </div>

    <div class="bubble-wrap">
      <div class="bubble-meta">
        <span class="role-name">{{ message.role === 'user' ? '你' : 'Assistant' }}</span>
        <span v-if="message.usage" class="usage-badge">
          {{ message.usage.total_tokens }} tokens
        </span>
        <button
          v-if="message.role === 'assistant' && message.content"
          type="button"
          class="copy-msg-btn"
          @click="copyFullMessage"
        >
          <Check v-if="copied" :size="12" />
          <Copy v-else :size="12" />
          <span>{{ copied ? '已复制' : '复制' }}</span>
        </button>
      </div>

      <div class="bubble" :class="[message.role, { error: message.status === 'error' }]">
        <template v-if="message.role === 'user'">
          <div class="user-text">{{ message.content }}</div>
        </template>

        <template v-else>
          <div
            v-if="message.content"
            class="markdown-body"
            v-html="renderedHtml"
            @click="handleBodyClick"
          />
          <div v-else-if="message.status === 'streaming'" class="thinking">
            正在思考并生成回复...
          </div>

          <span v-if="message.status === 'streaming' && message.content" class="cursor-blink" />

          <div v-if="message.status === 'error'" class="error-banner">
            <AlertCircle :size="15" />
            <span>{{ message.errorMessage || '生成失败' }}</span>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.msg-row {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  max-width: 860px;
  width: 100%;
  margin: 0 auto;
}

.msg-row.user {
  flex-direction: row-reverse;
}

.avatar {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2px;
}

.avatar.user {
  background: var(--accent);
  color: #fff;
}

.avatar.assistant {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  color: #93c5fd;
}

.bubble-wrap {
  max-width: calc(100% - 48px);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.msg-row.user .bubble-wrap {
  align-items: flex-end;
}

.bubble-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--text-muted);
}

.usage-badge {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  padding: 1px 6px;
  border-radius: 999px;
  font-size: 11px;
}

.copy-msg-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border: none;
  background: transparent;
  color: var(--text-muted);
  font-size: 11px;
  padding: 2px 4px;
}

.copy-msg-btn:hover {
  color: var(--text-primary);
}

.bubble {
  padding: 12px 15px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-color);
  background: var(--bg-panel);
}

.bubble.user {
  background: rgba(79, 124, 255, 0.16);
  border-color: rgba(79, 124, 255, 0.35);
}

.bubble.error {
  border-color: rgba(239, 68, 68, 0.5);
}

.user-text {
  white-space: pre-wrap;
  word-break: break-word;
}

.thinking {
  color: var(--text-muted);
  font-style: italic;
}

.cursor-blink {
  display: inline-block;
  width: 7px;
  height: 15px;
  background: var(--accent);
  vertical-align: middle;
  margin-left: 3px;
  animation: blink 1s steps(2, start) infinite;
}

@keyframes blink {
  to {
    visibility: hidden;
  }
}

.error-banner {
  margin-top: 8px;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  background: var(--danger-soft);
  color: #fca5a5;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}
</style>