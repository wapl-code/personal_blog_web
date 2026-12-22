<template>
  <div class="admin-guestbook">
    <div class="admin-toolbar">
      <div>
        <p class="eyebrow">GUESTBOOK</p>
        <p class="toolbar-meta">共 {{ total }} 条留言</p>
      </div>
      <div class="filter-tabs" role="group" aria-label="留言状态筛选">
        <button
          v-for="option in statusOptions"
          :key="option.value"
          type="button"
          class="filter-tab"
          :class="{ active: statusFilter === option.value }"
          :aria-pressed="statusFilter === option.value"
          @click="changeFilter(option.value)"
        >
          {{ option.label }}
        </button>
      </div>
    </div>

    <p v-if="error" class="admin-message admin-message-error" role="alert">
      {{ error }}
    </p>
    <p v-if="formError" class="admin-message admin-message-error" role="alert">
      {{ formError }}
    </p>

    <p v-if="loading" class="admin-message">正在加载留言……</p>
    <div v-else-if="!messages.length" class="admin-empty">
      <h2>{{ emptyTitle }}</h2>
      <p>管理员通过审核的留言会显示在前台留言板。</p>
    </div>

    <div v-else class="admin-message-list">
      <article
        v-for="message in messages"
        :key="message.id"
        class="admin-message-item"
      >
        <header class="admin-message-head">
          <div class="admin-message-author">
            <img
              v-if="message.author_avatar_url"
              class="author-avatar-image"
              :src="message.author_avatar_url"
              alt=""
              loading="lazy"
            />
            <span v-else class="author-avatar" aria-hidden="true">
              {{ initialOf(message.author_name) }}
            </span>
            <div class="author-info">
              <strong>{{ message.author_name }}</strong>
              <span>{{ message.author_email }}</span>
            </div>
          </div>
          <div class="admin-message-meta">
            <time :datetime="message.created_at">
              {{ formatDateTime(message.created_at) }}
            </time>
            <span class="status-badge" :class="message.status">
              {{ message.status === 'approved' ? '已通过' : '待审核' }}
            </span>
          </div>
        </header>

        <p class="admin-message-content">{{ message.content }}</p>

        <div v-if="message.admin_reply" class="admin-reply-box">
          <div class="admin-reply-head">
            <span>管理员回复</span>
            <time v-if="message.replied_at" :datetime="message.replied_at">
              {{ formatDateTime(message.replied_at) }}
            </time>
          </div>
          <p>{{ message.admin_reply }}</p>
        </div>

        <div
          v-if="replyEditingId === message.id"
          class="reply-editor"
        >
          <textarea
            v-model="replyDraft"
            rows="3"
            maxlength="2000"
            placeholder="输入回复内容……"
            :disabled="busyId === message.id"
          ></textarea>
          <p class="reply-hint">
            回复会显示在留言下方；留言通过审核后才会公开。
          </p>
          <div class="reply-actions">
            <button
              type="button"
              class="secondary-button"
              :disabled="busyId === message.id"
              @click="cancelReply"
            >
              取消
            </button>
            <button
              type="button"
              class="primary-button"
              :disabled="busyId === message.id"
              @click="saveReply(message)"
            >
              {{ busyId === message.id ? '保存中……' : '保存回复' }}
            </button>
          </div>
        </div>

        <div class="admin-message-actions">
          <button
            type="button"
            class="secondary-button"
            :disabled="busyId === message.id"
            @click="toggleStatus(message)"
          >
            {{
              busyId === message.id
                ? '处理中……'
                : message.status === 'approved'
                  ? '设为待审核'
                  : '通过审核'
            }}
          </button>
          <button
            type="button"
            class="ghost-button"
            :disabled="busyId === message.id"
            @click="startReply(message)"
          >
            {{ message.admin_reply ? '修改回复' : '回复' }}
          </button>
          <button
            type="button"
            class="danger-button"
            :disabled="busyId === message.id"
            @click="removeMessage(message)"
          >
            {{ busyId === message.id ? '删除中……' : '删除' }}
          </button>
        </div>
      </article>
    </div>

    <nav
      v-if="!loading && totalPages > 1"
      class="admin-pager"
      aria-label="留言分页"
    >
      <button type="button" :disabled="page <= 1" @click="goToPage(page - 1)">
        上一页
      </button>
      <span>第 {{ page }} / {{ totalPages }} 页</span>
      <button
        type="button"
        :disabled="page >= totalPages"
        @click="goToPage(page + 1)"
      >
        下一页
      </button>
    </nav>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  deleteGuestbookMessage,
  listAdminGuestbook,
  updateGuestbookMessage
} from '../../api/guestbook.js'
import { formatDateTime } from '../../utils/date.js'

const pageSize = 10
const statusOptions = [
  { label: '全部', value: '' },
  { label: '待审核', value: 'pending' },
  { label: '已通过', value: 'approved' }
]

const messages = ref([])
const total = ref(0)
const page = ref(1)
const statusFilter = ref('')
const loading = ref(true)
const error = ref('')
const formError = ref('')
const busyId = ref(null)
const replyEditingId = ref(null)
const replyDraft = ref('')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
const emptyTitle = computed(() => {
  if (statusFilter.value === 'pending') return '没有待审核的留言'
  if (statusFilter.value === 'approved') return '还没有已通过的留言'
  return '还没有留言'
})

function initialOf(name) {
  return String(name || '?').trim().slice(0, 1).toUpperCase() || '?'
}

async function loadMessages() {
  loading.value = true
  error.value = ''
  try {
    const data = await listAdminGuestbook({
      page: page.value,
      page_size: pageSize,
      status: statusFilter.value
    })
    messages.value = data.items
    total.value = data.total
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '留言加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

async function refreshAfterMutation() {
  await loadMessages()
  if (page.value > totalPages.value) {
    page.value = totalPages.value
    await loadMessages()
  }
}

function changeFilter(value) {
  if (statusFilter.value === value) return
  statusFilter.value = value
  page.value = 1
  replyEditingId.value = null
  replyDraft.value = ''
  formError.value = ''
  loadMessages()
}

function goToPage(nextPage) {
  if (nextPage < 1 || nextPage > totalPages.value || loading.value) return
  page.value = nextPage
  replyEditingId.value = null
  loadMessages()
}

async function toggleStatus(message) {
  busyId.value = message.id
  formError.value = ''
  try {
    await updateGuestbookMessage(message.id, {
      status: message.status === 'pending' ? 'approved' : 'pending'
    })
    await refreshAfterMutation()
  } catch (exception) {
    if (exception?.status !== 401) {
      formError.value = exception?.message || '审核状态更新失败，请稍后再试'
    }
  } finally {
    busyId.value = null
  }
}

function startReply(message) {
  replyEditingId.value = message.id
  replyDraft.value = message.admin_reply || ''
  formError.value = ''
}

function cancelReply() {
  replyEditingId.value = null
  replyDraft.value = ''
}

async function saveReply(message) {
  const normalized = replyDraft.value.trim()
  if (!normalized && !message.admin_reply) {
    formError.value = '请输入回复内容。'
    return
  }
  if (
    !normalized &&
    message.admin_reply &&
    !window.confirm('保存空内容会清除已有回复，确定继续吗？')
  ) {
    return
  }
  busyId.value = message.id
  formError.value = ''
  try {
    await updateGuestbookMessage(message.id, { reply: normalized })
    replyEditingId.value = null
    replyDraft.value = ''
    await refreshAfterMutation()
  } catch (exception) {
    if (exception?.status !== 401) {
      formError.value = exception?.message || '回复保存失败，请稍后再试'
    }
  } finally {
    busyId.value = null
  }
}

async function removeMessage(message) {
  if (!window.confirm(`确定删除 ${message.author_name} 的这条留言吗？`)) return
  busyId.value = message.id
  formError.value = ''
  try {
    await deleteGuestbookMessage(message.id)
    await refreshAfterMutation()
  } catch (exception) {
    if (exception?.status !== 401) {
      formError.value = exception?.message || '删除失败，请稍后再试'
    }
  } finally {
    busyId.value = null
  }
}

onMounted(loadMessages)
</script>

<style scoped>
.admin-guestbook {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.admin-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.eyebrow {
  margin: 0 0 6px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 3px;
}
.toolbar-meta {
  margin: 0;
  color: #53677e;
  font-size: 13px;
}
.filter-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 4px;
  border: 1px solid #dbe5f1;
  border-radius: 10px;
  background: #fff;
}
.filter-tab {
  padding: 7px 13px;
  border: none;
  border-radius: 7px;
  background: transparent;
  color: #53677e;
  font: inherit;
  font-size: 13px;
  cursor: pointer;
}
.filter-tab:hover {
  background: #f2f7ff;
  color: #1e3450;
}
.filter-tab.active {
  background: #eaf2ff;
  color: #2563eb;
  font-weight: 600;
}
.admin-message,
.admin-empty {
  margin: 0;
  padding: 20px 22px;
  border: 1px dashed #c7d6e8;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.78);
  color: #53677e;
  font-size: 14px;
  line-height: 1.8;
}
.admin-message-error {
  border-color: #fecaca;
  border-style: solid;
  background: #fff1f2;
  color: #b91c1c;
}
.admin-empty h2 {
  margin: 0 0 8px;
  color: #1e3450;
  font-size: 20px;
}
.admin-empty p {
  margin: 0;
}
.admin-message-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.admin-message-item {
  padding: 20px 22px;
  border: 1px solid #dbe5f1;
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 8px 24px rgba(30, 58, 95, 0.06);
}
.admin-message-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}
.admin-message-author {
  display: flex;
  align-items: center;
  gap: 11px;
  min-width: 0;
}
.author-avatar {
  display: grid;
  width: 38px;
  height: 38px;
  flex: none;
  place-items: center;
  border-radius: 50%;
  background: #eaf2ff;
  color: #2563eb;
  font-size: 15px;
  font-weight: 600;
}
.author-avatar-image {
  width: 38px;
  height: 38px;
  flex: none;
  border: 1px solid #dbe5f1;
  border-radius: 50%;
  object-fit: cover;
}
.author-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.author-info strong {
  color: #172b46;
  font-size: 14px;
}
.author-info span {
  overflow: hidden;
  color: #7a91b2;
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.admin-message-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 9px;
  flex-shrink: 0;
}
.admin-message-meta time {
  color: #7a91b2;
  font-size: 11px;
}
.status-badge {
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11px;
}
.status-badge.pending {
  background: #fff7d6;
  color: #a16207;
}
.status-badge.approved {
  background: #dcfce7;
  color: #15803d;
}
.admin-message-content {
  margin: 13px 0 0;
  color: #2d4058;
  font-size: 14px;
  line-height: 1.75;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.admin-reply-box {
  margin-top: 12px;
  padding: 12px 14px;
  border-left: 3px solid #7db7ff;
  border-radius: 0 10px 10px 0;
  background: #f5f9ff;
}
.admin-reply-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: #2563eb;
  font-size: 11px;
  font-weight: 600;
}
.admin-reply-head time {
  color: #8aa0bc;
  font-weight: 400;
}
.admin-reply-box p {
  margin: 6px 0 0;
  color: #35506e;
  font-size: 13px;
  line-height: 1.7;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.reply-editor {
  margin-top: 14px;
  padding: 14px;
  border: 1px solid #dbe5f1;
  border-radius: 12px;
  background: #f8fbff;
}
.reply-editor textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 9px 11px;
  border: 1px solid #cbd9e9;
  border-radius: 8px;
  outline: none;
  background: #fff;
  color: #172b46;
  font: inherit;
  font-size: 13px;
  line-height: 1.7;
  resize: vertical;
}
.reply-editor textarea:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 3px rgba(96, 165, 250, 0.14);
}
.reply-hint {
  margin: 7px 0 0;
  color: #7a91b2;
  font-size: 11px;
  line-height: 1.6;
}
.reply-actions,
.admin-message-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.reply-actions {
  justify-content: flex-end;
  margin-top: 10px;
}
.admin-message-actions {
  margin-top: 14px;
}
.primary-button,
.secondary-button,
.ghost-button,
.danger-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  padding: 7px 12px;
  border: 1px solid transparent;
  border-radius: 8px;
  font: inherit;
  font-size: 12px;
  text-decoration: none;
  cursor: pointer;
}
.primary-button {
  background: #2563eb;
  color: #fff;
}
.primary-button:hover:not(:disabled) {
  background: #1d4ed8;
}
.secondary-button {
  border-color: #cbd9e9;
  background: #fff;
  color: #1e3450;
}
.secondary-button:hover:not(:disabled) {
  background: #f4f8fd;
}
.ghost-button {
  border-color: #cbd9e9;
  background: #fff;
  color: #1e3450;
}
.ghost-button:hover:not(:disabled) {
  background: #f4f8fd;
}
.danger-button {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.danger-button:hover:not(:disabled) {
  background: #ffe4e6;
}
.primary-button:disabled,
.secondary-button:disabled,
.ghost-button:disabled,
.danger-button:disabled {
  opacity: 0.55;
  cursor: wait;
}
.admin-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  padding: 4px 0;
  color: #53677e;
  font-size: 13px;
}
.admin-pager button {
  padding: 7px 12px;
  border: 1px solid #cbd9e9;
  border-radius: 8px;
  background: #fff;
  color: #1e3450;
  font: inherit;
  cursor: pointer;
}
.admin-pager button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
@media (max-width: 700px) {
  .admin-toolbar,
  .admin-message-head {
    align-items: stretch;
    flex-direction: column;
  }
  .admin-message-meta {
    justify-content: flex-start;
  }
}
</style>
