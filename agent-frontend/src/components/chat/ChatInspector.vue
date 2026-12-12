<script setup lang="ts">
import { computed } from 'vue'
import { RotateCcw, SlidersHorizontal } from 'lucide-vue-next'
import { useConfigStore } from '@/stores/configStore'
import { useChatStore } from '@/stores/chatStore'
import { ROLE_OPTIONS } from '@/types/chat'

const configStore = useConfigStore()
const chatStore = useChatStore()

const currentRoleDesc = computed(
  () => ROLE_OPTIONS.find((r) => r.value === configStore.role)?.description || ''
)

const budgetPercent = computed(() =>
  Math.round(chatStore.contextBudget.usage_ratio * 100)
)
</script>

<template>
  <aside class="inspector">
    <div class="inspector-header">
      <div class="title">
        <SlidersHorizontal :size="15" />
        <span>模型参数与观测面板</span>
      </div>
      <button
        type="button"
        class="btn-reset"
        title="恢复默认模型参数"
        @click="configStore.resetModelParams"
      >
        <RotateCcw :size="13" />
        重置
      </button>
    </div>

    <div class="inspector-body">
      <!-- 角色选择 (Day 09) -->
      <section class="panel-section">
        <label class="section-label">角色 System Prompt</label>
        <select v-model="configStore.role" class="select">
          <option v-for="item in ROLE_OPTIONS" :key="item.value" :value="item.value">
            {{ item.label }} ({{ item.value }})
          </option>
        </select>
        <p class="helper-text">{{ currentRoleDesc }}</p>
      </section>

      <!-- 流式开关 (Day 11) -->
      <section class="panel-section row-between">
        <div>
          <div class="section-label">SSE 流式输出</div>
          <div class="helper-text">关闭后走 /chat，可返回精确 usage</div>
        </div>
        <label class="switch">
          <input v-model="configStore.streamEnabled" type="checkbox" />
          <span class="slider" />
        </label>
      </section>

      <!-- 模型参数 (Day 08) -->
      <section class="panel-section">
        <div class="param-row">
          <div class="row-between">
            <span class="section-label">Temperature</span>
            <span class="param-val">{{ configStore.temperature }}</span>
          </div>
          <input
            v-model.number="configStore.temperature"
            type="range"
            min="0"
            max="2"
            step="0.1"
            class="range"
          />
        </div>

        <div class="param-row">
          <div class="row-between">
            <span class="section-label">Top-P</span>
            <span class="param-val">{{ configStore.top_p }}</span>
          </div>
          <input
            v-model.number="configStore.top_p"
            type="range"
            min="0.1"
            max="1"
            step="0.05"
            class="range"
          />
        </div>

        <div class="param-row">
          <div class="row-between">
            <span class="section-label">Max Tokens</span>
            <span class="param-val">{{ configStore.max_tokens }}</span>
          </div>
          <input
            v-model.number="configStore.max_tokens"
            type="range"
            min="128"
            max="4096"
            step="128"
            class="range"
          />
        </div>
      </section>

      <!-- 上下文预算与 Token 估算 (Day 07) -->
      <section class="panel-section">
        <div class="row-between">
          <span class="section-label">上下文预算 (预估)</span>
          <span class="param-val">{{ budgetPercent }}%</span>
        </div>

        <div class="progress-track">
          <div
            class="progress-bar"
            :class="{ warning: budgetPercent > 80 }"
            :style="{ width: `${budgetPercent}%` }"
          />
        </div>

        <div class="stat-grid">
          <div class="stat-box">
            <div class="stat-label">已占用</div>
            <div class="stat-value">{{ chatStore.contextBudget.used_tokens }}</div>
          </div>
          <div class="stat-box">
            <div class="stat-label">剩余预算</div>
            <div class="stat-value">{{ chatStore.contextBudget.remaining_tokens }}</div>
          </div>
        </div>

        <div v-if="chatStore.lastUsage" class="usage-card">
          <div class="usage-title">最近一次真实 Token 用量</div>
          <div class="usage-line">
            <span>Prompt</span>
            <span>{{ chatStore.lastUsage.prompt_tokens }}</span>
          </div>
          <div class="usage-line">
            <span>Completion</span>
            <span>{{ chatStore.lastUsage.completion_tokens }}</span>
          </div>
          <div class="usage-line total">
            <span>Total</span>
            <span>{{ chatStore.lastUsage.total_tokens }}</span>
          </div>
        </div>

        <div class="cost-line">
          <span>预估调用成本</span>
          <span>${{ chatStore.estimatedCost }}</span>
        </div>
      </section>

      <!-- 会话信息 -->
      <section class="panel-section">
        <div class="section-label">Conversation ID</div>
        <div class="conv-id-box">
          {{ chatStore.activeConversationId || '尚未生成（发送首条消息后创建）' }}
        </div>
      </section>
    </div>
  </aside>
</template>

<style scoped>
.inspector {
  width: 300px;
  flex-shrink: 0;
  height: 100%;
  background: var(--bg-panel);
  border-left: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
}

.inspector-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-color);
}

.title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 13px;
}

.btn-reset {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border: 1px solid var(--border-color);
  background: var(--bg-card);
  color: var(--text-secondary);
  border-radius: var(--radius-sm);
  padding: 3px 8px;
  font-size: 12px;
}

.btn-reset:hover {
  color: var(--text-primary);
}

.inspector-body {
  flex: 1;
  overflow-y: auto;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.panel-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border-color);
}

.panel-section:last-child {
  border-bottom: none;
}

.panel-section.row-between {
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
}

.row-between {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.section-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.helper-text {
  margin: 0;
  font-size: 12px;
  color: var(--text-muted);
}

.param-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.param-val {
  font-family: var(--font-mono);
  font-size: 12px;
  color: #9bb8ff;
}

.range {
  width: 100%;
  accent-color: var(--accent);
}

.switch {
  position: relative;
  display: inline-block;
  width: 40px;
  height: 22px;
  flex-shrink: 0;
}

.switch input {
  opacity: 0;
  width: 0;
  height: 0;
}

.slider {
  position: absolute;
  inset: 0;
  background-color: #2f374b;
  border-radius: 999px;
  cursor: pointer;
  transition: 0.2s;
}

.slider::before {
  content: '';
  position: absolute;
  height: 16px;
  width: 16px;
  left: 3px;
  bottom: 3px;
  background-color: #fff;
  border-radius: 50%;
  transition: 0.2s;
}

.switch input:checked + .slider {
  background-color: var(--accent);
}

.switch input:checked + .slider::before {
  transform: translateX(18px);
}

.progress-track {
  width: 100%;
  height: 7px;
  border-radius: 999px;
  background: var(--bg-input);
  overflow: hidden;
}

.progress-bar {
  height: 100%;
  background: var(--accent);
  transition: width 0.2s ease;
}

.progress-bar.warning {
  background: var(--warning);
}

.stat-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.stat-box {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  padding: 8px 10px;
}

.stat-label {
  font-size: 11px;
  color: var(--text-muted);
}

.stat-value {
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 600;
  margin-top: 2px;
}

.usage-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  padding: 8px 10px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12px;
}

.usage-title {
  color: var(--text-secondary);
  font-weight: 500;
  margin-bottom: 2px;
}

.usage-line {
  display: flex;
  justify-content: space-between;
  color: var(--text-muted);
  font-family: var(--font-mono);
}

.usage-line.total {
  color: var(--text-primary);
  border-top: 1px dashed var(--border-color);
  padding-top: 4px;
  margin-top: 2px;
}

.cost-line {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: var(--text-secondary);
  font-family: var(--font-mono);
}

.conv-id-box {
  background: var(--bg-input);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  padding: 8px;
  font-size: 12px;
  font-family: var(--font-mono);
  color: var(--text-muted);
  word-break: break-all;
}
</style>