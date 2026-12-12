<script setup lang="ts">
import { onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Bot,
  FileSearch,
  MessageSquare,
  Plus,
  Trash2,
  Users,
} from 'lucide-vue-next'
import { useChatStore } from '@/stores/chatStore'

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()

onMounted(() => {
  chatStore.syncConversations()
})

function handleNewChat() {
  chatStore.startNewConversation()
  if (route.path !== '/chat') {
    router.push('/chat')
  }
}

async function handleSelectConversation(id: string) {
  if (route.path !== '/chat') {
    await router.push('/chat')
  }
  await chatStore.selectConversation(id)
}
</script>

<template>
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-icon">
        <Bot :size="20" />
      </div>
      <div>
        <div class="brand-title">Agent Workbench</div>
        <div class="brand-sub">Week 2 · AI Chat & Extract</div>
      </div>
    </div>

    <nav class="nav-list">
      <RouterLink to="/chat" class="nav-item" active-class="active">
        <MessageSquare :size="16" />
        <span>AI 对话工作台</span>
      </RouterLink>
      <RouterLink to="/extract" class="nav-item" active-class="active">
        <FileSearch :size="16" />
        <span>结构化简历提取</span>
      </RouterLink>
      <RouterLink to="/users" class="nav-item" active-class="active">
        <Users :size="16" />
        <span>用户管理 (Day 06)</span>
      </RouterLink>
    </nav>

    <div class="conv-section">
      <div class="conv-header">
        <span>历史会话</span>
        <button class="btn-new" type="button" @click="handleNewChat">
          <Plus :size="14" />
          新对话
        </button>
      </div>

      <div class="conv-list">
        <div v-if="chatStore.conversations.length === 0" class="conv-empty">
          暂无会话记录，点击上方「新对话」开始
        </div>

        <div
          v-for="item in chatStore.conversations"
          :key="item.conversation_id"
          class="conv-item"
          :class="{ active: chatStore.activeConversationId === item.conversation_id }"
          @click="handleSelectConversation(item.conversation_id)"
        >
          <div class="conv-title" :title="item.title">{{ item.title }}</div>
          <button
            type="button"
            class="conv-del"
            title="从本地列表移除"
            @click.stop="chatStore.removeLocalConversation(item.conversation_id)"
          >
            <Trash2 :size="13" />
          </button>
        </div>
      </div>
    </div>

    <div class="sidebar-footer">
      <span class="roadmap-tag">后续扩展：RAG 检索 / LangGraph</span>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: 260px;
  flex-shrink: 0;
  height: 100%;
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  padding: 14px 12px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 6px 14px;
  border-bottom: 1px solid var(--border-color);
}

.brand-icon {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: var(--accent-soft);
  color: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
}

.brand-title {
  font-weight: 600;
  font-size: 14px;
}

.brand-sub {
  font-size: 11px;
  color: var(--text-muted);
}

.nav-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 12px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 9px 10px;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  text-decoration: none;
  transition: all 0.15s ease;
}

.nav-item:hover {
  background: var(--bg-hover);
  color: var(--text-primary);
}

.nav-item.active {
  background: var(--accent-soft);
  color: #9bb8ff;
  font-weight: 500;
}

.conv-section {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  margin-top: 18px;
}

.conv-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  color: var(--text-muted);
  padding: 0 4px 8px;
}

.btn-new {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  color: var(--text-primary);
  border-radius: var(--radius-sm);
  padding: 3px 8px;
  font-size: 12px;
}

.btn-new:hover {
  border-color: var(--accent);
}

.conv-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.conv-empty {
  font-size: 12px;
  color: var(--text-muted);
  padding: 16px 8px;
  text-align: center;
}

.conv-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  color: var(--text-secondary);
  transition: background 0.15s ease;
}

.conv-item:hover {
  background: var(--bg-hover);
  color: var(--text-primary);
}

.conv-item.active {
  background: var(--bg-card);
  color: var(--text-primary);
  border: 1px solid var(--border-color);
}

.conv-title {
  flex: 1;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
}

.conv-del {
  opacity: 0;
  border: none;
  background: transparent;
  color: var(--text-muted);
  padding: 2px;
  display: flex;
  align-items: center;
}

.conv-item:hover .conv-del {
  opacity: 1;
}

.conv-del:hover {
  color: var(--danger);
}

.sidebar-footer {
  padding-top: 10px;
  border-top: 1px solid var(--border-color);
}

.roadmap-tag {
  display: block;
  text-align: center;
  font-size: 11px;
  color: var(--text-muted);
  background: var(--bg-panel);
  padding: 6px;
  border-radius: var(--radius-sm);
}
</style>