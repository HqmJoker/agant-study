<script setup lang="ts">
import { ref } from 'vue'
import { AlertCircle, Briefcase, Code2, Cpu, FileText, Loader2, Target } from 'lucide-vue-next'
import { extractResume } from '@/api/extract'
import { ApiError } from '@/api/http'
import type { ResumeInfo } from '@/types/extract'

const resumeText = ref('')
const result = ref<ResumeInfo | null>(null)
const isLoading = ref(false)
const errorMessage = ref('')
const showRawJson = ref(false)

const sampleResumes = [
  {
    label: '示例：高级前端转 AI Agent',
    text: `张伟，7年高级前端开发经验，精通 Vue 3、TypeScript、Node.js、D3.js 及复杂数据可视化系统研发。
近两个月系统学习 Python、FastAPI、SQLAlchemy、OpenAI API、Prompt Engineering 与 Pydantic 结构化输出，
正在深入学习 RAG（LangChain、Qdrant）和 LangGraph 多 Agent 工作流编排。
求职目标：AI 应用开发工程师 / AI Agent 全栈开发工程师。`,
  },
  {
    label: '示例：应届生简历',
    text: `李明，计算机科学与技术本科应届毕业生，熟悉 Python、PyTorch 和 Linux 常用命令，
目前正在学习大模型微调与向量数据库检索技术。希望应聘大模型应用开发实习或初级后端岗位。`,
  },
]

function fillSample(text: string) {
  resumeText.value = text
  errorMessage.value = ''
}

async function handleExtract() {
  const text = resumeText.value.trim()
  if (!text || isLoading.value) return

  isLoading.value = true
  errorMessage.value = ''

  try {
    result.value = await extractResume({ text })
  } catch (err) {
    result.value = null
    if (err instanceof ApiError) {
      errorMessage.value = `[HTTP ${err.status}] ${err.detail}`
    } else {
      errorMessage.value = '请求失败，请检查后端服务是否已启动'
    }
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div class="extract-page">
    <header class="page-header">
      <div>
        <h2>结构化简历信息提取 (Day 12)</h2>
        <p>调用 POST /extract/resume（JSON Object 模式 + Pydantic ResumeInfo 严格校验）</p>
      </div>
      <div class="sample-actions">
        <button
          v-for="(item, idx) in sampleResumes"
          :key="idx"
          type="button"
          class="btn"
          @click="fillSample(item.text)"
        >
          <FileText :size="14" />
          {{ item.label }}
        </button>
      </div>
    </header>

    <div class="extract-grid">
      <!-- 左侧输入 -->
      <section class="panel-box">
        <div class="box-header">
          <span>简历原始文本</span>
          <span class="char-count">{{ resumeText.length }} 字</span>
        </div>

        <textarea
          v-model="resumeText"
          class="textarea resume-input"
          placeholder="在此粘贴候选人简历正文，或点击右上角填入测试样本..."
        />

        <div class="box-footer">
          <button
            type="button"
            class="btn"
            :disabled="!resumeText || isLoading"
            @click="resumeText = ''"
          >
            清空
          </button>
          <button
            type="button"
            class="btn btn-primary"
            :disabled="!resumeText.trim() || isLoading"
            @click="handleExtract"
          >
            <Loader2 v-if="isLoading" :size="15" class="spin" />
            <span>{{ isLoading ? '正在提取...' : '开始结构化提取' }}</span>
          </button>
        </div>
      </section>

      <!-- 右侧结构化结果 -->
      <section class="panel-box">
        <div class="box-header">
          <span>提取结果 (ResumeInfo)</span>
          <button
            v-if="result"
            type="button"
            class="btn btn-ghost"
            @click="showRawJson = !showRawJson"
          >
            <Code2 :size="14" />
            {{ showRawJson ? '卡片视图' : '查看 JSON' }}
          </button>
        </div>

        <div v-if="errorMessage" class="error-alert">
          <AlertCircle :size="16" />
          <span>{{ errorMessage }}</span>
        </div>

        <div v-else-if="!result && !isLoading" class="empty-result">
          在左侧输入简历文本并点击提取，结果将以结构化卡片形式呈现。
        </div>

        <div v-else-if="isLoading" class="empty-result">
          正在调用大模型并校验 Schema...
        </div>

        <pre v-else-if="showRawJson && result" class="raw-json">{{ JSON.stringify(result, null, 2) }}</pre>

        <div v-else-if="result" class="cards-wrap">
          <div class="info-card">
            <div class="card-title">
              <Briefcase :size="15" />
              <span>工作年限</span>
            </div>
            <div class="years-badge">{{ result.experience_years }} 年</div>
          </div>

          <div class="info-card">
            <div class="card-title">
              <Target :size="15" />
              <span>求职目标</span>
            </div>
            <div class="goal-text">{{ result.career_goal }}</div>
          </div>

          <div class="info-card">
            <div class="card-title">
              <Cpu :size="15" />
              <span>明确提到的技术栈 ({{ result.technical_stack.length }})</span>
            </div>
            <div v-if="result.technical_stack.length === 0" class="empty-tags">未提及</div>
            <div v-else class="tag-list">
              <span v-for="tech in result.technical_stack" :key="tech" class="tag tech">
                {{ tech }}
              </span>
            </div>
          </div>

          <div class="info-card">
            <div class="card-title">
              <FileText :size="15" />
              <span>学习方向 ({{ result.learning_direction.length }})</span>
            </div>
            <div v-if="result.learning_direction.length === 0" class="empty-tags">未提及</div>
            <div v-else class="tag-list">
              <span v-for="dir in result.learning_direction" :key="dir" class="tag dir">
                {{ dir }}
              </span>
            </div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.extract-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  padding: 20px 24px;
  gap: 16px;
  overflow: hidden;
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.page-header h2 {
  margin: 0;
  font-size: 18px;
}

.page-header p {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--text-secondary);
}

.sample-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.extract-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.panel-box {
  background: var(--bg-panel);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
}

.box-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
  font-size: 13px;
  color: var(--text-secondary);
}

.char-count {
  font-weight: 400;
  color: var(--text-muted);
}

.resume-input {
  flex: 1;
  resize: none;
  line-height: 1.6;
}

.box-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.error-alert {
  padding: 12px;
  border-radius: var(--radius-sm);
  background: var(--danger-soft);
  border: 1px solid rgba(239, 68, 68, 0.35);
  color: #fca5a5;
  display: flex;
  align-items: center;
  gap: 8px;
}

.empty-result {
  margin: auto;
  color: var(--text-muted);
  text-align: center;
  padding: 20px;
}

.raw-json {
  flex: 1;
  margin: 0;
  padding: 12px;
  background: #0d1117;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-color);
  overflow: auto;
  font-family: var(--font-mono);
  font-size: 13px;
  color: #93c5fd;
}

.cards-wrap {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.info-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  padding: 12px 14px;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.years-badge {
  font-size: 22px;
  font-weight: 700;
  color: #9bb8ff;
}

.goal-text {
  font-size: 14px;
  font-weight: 500;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tag {
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
}

.tag.tech {
  background: var(--accent-soft);
  color: #9bb8ff;
  border: 1px solid rgba(79, 124, 255, 0.3);
}

.tag.dir {
  background: rgba(34, 197, 94, 0.14);
  color: #86efac;
  border: 1px solid rgba(34, 197, 94, 0.3);
}

.empty-tags {
  color: var(--text-muted);
  font-size: 13px;
}

.spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>