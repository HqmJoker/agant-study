<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { Edit2, Plus, Trash2, X } from 'lucide-vue-next'
import { createUser, deleteUser, listUsers, updateUser } from '@/api/users'
import { ApiError } from '@/api/http'
import type { UserResponse, UserUpdate } from '@/types/user'

const users = ref<UserResponse[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const loading = ref(false)
const errorMsg = ref('')

const modalOpen = ref(false)
const editingUser = ref<UserResponse | null>(null)
const formError = ref('')
const submitting = ref(false)

const form = reactive({
  username: '',
  age: 25,
  email: '',
  password: '',
})

async function fetchUsers() {
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await listUsers(page.value, pageSize)
    users.value = res.items
    total.value = res.total
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.detail : '加载用户列表失败'
  } finally {
    loading.value = false
  }
}

onMounted(fetchUsers)

function openCreateModal() {
  editingUser.value = null
  form.username = ''
  form.age = 25
  form.email = ''
  form.password = ''
  formError.value = ''
  modalOpen.value = true
}

function openEditModal(user: UserResponse) {
  editingUser.value = user
  form.username = user.username
  form.age = user.age
  form.email = user.email
  form.password = ''
  formError.value = ''
  modalOpen.value = true
}

async function handleSubmit() {
  formError.value = ''
  submitting.value = true
  try {
    if (!editingUser.value) {
      await createUser({
        username: form.username.trim(),
        age: Number(form.age),
        email: form.email.trim(),
        password: form.password,
      })
    } else {
      const payload: UserUpdate = {}
      if (form.username.trim() !== editingUser.value.username) {
        payload.username = form.username.trim()
      }
      if (Number(form.age) !== editingUser.value.age) {
        payload.age = Number(form.age)
      }
      if (form.email.trim() !== editingUser.value.email) {
        payload.email = form.email.trim()
      }
      if (form.password) {
        payload.password = form.password
      }
      if (Object.keys(payload).length === 0) {
        formError.value = '至少修改一个字段（空 PATCH 会被后端拒绝）'
        submitting.value = false
        return
      }
      await updateUser(editingUser.value.id, payload)
    }

    modalOpen.value = false
    await fetchUsers()
  } catch (err) {
    formError.value = err instanceof ApiError ? err.detail : '操作失败'
  } finally {
    submitting.value = false
  }
}

async function handleDelete(user: UserResponse) {
  if (!window.confirm(`确认删除用户「${user.username}」？`)) return
  try {
    await deleteUser(user.id)
    await fetchUsers()
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.detail : '删除失败'
  }
}
</script>

<template>
  <div class="users-page">
    <header class="page-header">
      <div>
        <h2>用户管理 (Day 06)</h2>
        <p>SQLite 持久化验证 · 支持分页查询、唯一性约束校验与部分更新 PATCH</p>
      </div>
      <button type="button" class="btn btn-primary" @click="openCreateModal">
        <Plus :size="15" />
        新建用户
      </button>
    </header>

    <div v-if="errorMsg" class="err-box">{{ errorMsg }}</div>

    <div class="table-card">
      <table class="data-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>用户名</th>
            <th>年龄</th>
            <th>邮箱</th>
            <th style="width: 150px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading">
            <td colspan="5" class="center-cell">加载中...</td>
          </tr>
          <tr v-else-if="users.length === 0">
            <td colspan="5" class="center-cell">暂无用户数据</td>
          </tr>
          <tr v-for="u in users" :key="u.id">
            <td>#{{ u.id }}</td>
            <td>{{ u.username }}</td>
            <td>{{ u.age }}</td>
            <td>{{ u.email }}</td>
            <td>
              <div class="row-actions">
                <button type="button" class="btn btn-ghost" @click="openEditModal(u)">
                  <Edit2 :size="14" />
                  编辑
                </button>
                <button type="button" class="btn btn-ghost del" @click="handleDelete(u)">
                  <Trash2 :size="14" />
                  删除
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="pagination">
      <span>共 {{ total }} 条</span>
      <div class="page-btns">
        <button
          type="button"
          class="btn"
          :disabled="page <= 1"
          @click="page--; fetchUsers()"
        >
          上一页
        </button>
        <span>第 {{ page }} 页</span>
        <button
          type="button"
          class="btn"
          :disabled="page * pageSize >= total"
          @click="page++; fetchUsers()"
        >
          下一页
        </button>
      </div>
    </div>

    <!-- 新建/编辑弹窗 -->
    <div v-if="modalOpen" class="modal-mask" @click.self="modalOpen = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>{{ editingUser ? `编辑用户 #${editingUser.id}` : '新建用户' }}</h3>
          <button type="button" class="btn btn-ghost" @click="modalOpen = false">
            <X :size="16" />
          </button>
        </div>

        <form class="modal-form" @submit.prevent="handleSubmit">
          <div class="form-item">
            <label>用户名 (3-20 字符)</label>
            <input v-model="form.username" class="input" required minlength="3" maxlength="20" />
          </div>
          <div class="form-item">
            <label>年龄 (1-120)</label>
            <input v-model.number="form.age" type="number" class="input" required min="1" max="120" />
          </div>
          <div class="form-item">
            <label>邮箱</label>
            <input v-model="form.email" type="email" class="input" required />
          </div>
          <div class="form-item">
            <label>{{ editingUser ? '新密码（不改请留空）' : '密码（至少 6 位）' }}</label>
            <input
              v-model="form.password"
              type="password"
              class="input"
              :required="!editingUser"
              minlength="6"
            />
          </div>

          <div v-if="formError" class="err-box">{{ formError }}</div>

          <div class="modal-footer">
            <button type="button" class="btn" @click="modalOpen = false">取消</button>
            <button type="submit" class="btn btn-primary" :disabled="submitting">
              {{ submitting ? '提交中...' : '保存' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.users-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  padding: 20px 24px;
  gap: 16px;
  overflow: auto;
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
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

.table-card {
  background: var(--bg-panel);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
}

.data-table th,
.data-table td {
  padding: 12px 14px;
  text-align: left;
  border-bottom: 1px solid var(--border-color);
}

.data-table th {
  background: var(--bg-card);
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 600;
}

.center-cell {
  text-align: center !important;
  color: var(--text-muted);
  padding: 28px !important;
}

.row-actions {
  display: flex;
  gap: 4px;
}

.row-actions .del:hover {
  color: var(--danger);
}

.pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--text-secondary);
  font-size: 13px;
}

.page-btns {
  display: flex;
  align-items: center;
  gap: 10px;
}

.err-box {
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  background: var(--danger-soft);
  color: #fca5a5;
  font-size: 13px;
}

.modal-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 50;
}

.modal-card {
  width: 420px;
  background: var(--bg-panel);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 16px 18px;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.modal-header h3 {
  margin: 0;
  font-size: 16px;
}

.modal-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.form-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.form-item label {
  font-size: 12px;
  color: var(--text-secondary);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 6px;
}
</style>