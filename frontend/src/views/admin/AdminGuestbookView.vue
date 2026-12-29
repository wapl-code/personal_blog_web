<template>
  <div class="admin-page">
    <div class="admin-toolbar">
      <div class="segmented" role="group" aria-label="留言状态筛选">
        <button
          v-for="option in statusOptions"
          :key="option.value"
          type="button"
          :aria-pressed="statusFilter === option.value"
          @click="changeFilter(option.value)"
        >
          {{ option.label }}
        </button>
      </div>
      <p class="admin-count">{{ total ? `共 ${total} 条留言` : '' }}</p>
    </div>

    <ActionError :message="formError" @dismiss="formError = ''" />

    <LoadError v-if="error" :message="error" :busy="loading" @retry="loadMessages" />
    <div v-else-if="loading" class="admin-list" role="status">
      <span class="visually-hidden">正在加载留言……</span>
      <div v-for="n in 5" :key="n" class="message">
        <span class="skeleton avatar-skeleton"></span>
        <div class="message-body">
          <span class="skeleton sk-line" :style="{ maxWidth: '220px' }"></span>
          <span class="skeleton sk-line" :style="{ maxWidth: `${520 - (n % 3) * 90}px` }"></span>
        </div>
      </div>
    </div>
    <EmptyState
      v-else-if="!messages.length"
      :title="emptyTitle"
      text="管理员通过审核的留言会显示在前台留言板。"
    />

    <div v-else class="admin-list">
      <article v-for="message in messages" :key="message.id" class="message">
        <InitialAvatar :name="message.author_name" :src="message.author_avatar_url || ''" />
        <div class="message-body">
          <header class="message-head">
            <strong>{{ message.author_name }}</strong>
            <span
              class="badge"
              :class="message.status === 'approved' ? 'is-success' : 'is-accent'"
            >
              {{ message.status === 'approved' ? '已通过' : '待审核' }}
            </span>
            <span class="meta">
              <span class="message-email">{{ message.author_email }}</span>
              <time :datetime="message.created_at">
                {{ formatDateTime(message.created_at) }}
              </time>
            </span>
          </header>

          <p class="message-text">{{ message.content }}</p>

          <div v-if="message.admin_reply" class="message-reply">
            <p class="meta">
              <span>管理员回复</span>
              <time v-if="message.replied_at" :datetime="message.replied_at">
                {{ formatDateTime(message.replied_at) }}
              </time>
            </p>
            <p class="message-text">{{ message.admin_reply }}</p>
          </div>

          <div v-if="replyEditingId === message.id" class="field reply-editor">
            <textarea
              v-model="replyDraft"
              class="input"
              rows="3"
              maxlength="2000"
              aria-label="回复内容"
              placeholder="输入回复内容……"
              :disabled="busyId === message.id"
            ></textarea>
            <p class="field-hint">回复会显示在留言下方；留言通过审核后才会公开。</p>
            <div class="reply-actions">
              <button
                type="button"
                class="btn btn-primary btn-sm"
                :disabled="busyId === message.id"
                @click="saveReply(message)"
              >
                {{ busyId === message.id ? '保存中……' : '保存回复' }}
              </button>
              <button
                type="button"
                class="btn btn-ghost btn-sm"
                :disabled="busyId === message.id"
                @click="cancelReply"
              >
                取消
              </button>
            </div>
          </div>
        </div>

        <div class="admin-row-actions message-actions">
          <button
            type="button"
            class="btn btn-sm"
            :class="message.status === 'approved' ? 'btn-ghost' : 'btn-secondary'"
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
            class="btn btn-ghost btn-sm"
            :disabled="busyId === message.id"
            @click="startReply(message)"
          >
            {{ message.admin_reply ? '修改回复' : '回复' }}
          </button>
          <button
            type="button"
            class="btn btn-sm is-quiet-danger"
            :disabled="busyId === message.id"
            @click="removeMessage(message)"
          >
            删除
          </button>
        </div>
      </article>
    </div>

    <ListPager
      v-if="!loading"
      :page="page"
      :total-pages="totalPages"
      label="留言分页"
      @change="goToPage"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  deleteGuestbookMessage,
  listAdminGuestbook,
  updateGuestbookMessage
} from '../../api/guestbook.js'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import InitialAvatar from '../../components/ui/InitialAvatar.vue'
import { usePendingStore } from '../../stores/pending.js'
import { formatDateTime } from '../../utils/date.js'
import ActionError from './ActionError.vue'

const pendingStore = usePendingStore()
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
  void pendingStore.refresh()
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

// 作者在审核期间改了留言时，重新读取列表，让管理员看到新内容再处理。
async function showFailure(exception, fallback) {
  if (exception?.code === 'GUESTBOOK_CHANGED') await loadMessages()
  formError.value = exception?.message || fallback
}

async function toggleStatus(message) {
  busyId.value = message.id
  formError.value = ''
  try {
    await updateGuestbookMessage(message.id, {
      status: message.status === 'pending' ? 'approved' : 'pending',
      expected_updated_at: message.updated_at
    })
    await refreshAfterMutation()
  } catch (exception) {
    if (exception?.status !== 401) {
      await showFailure(exception, '审核状态更新失败，请稍后再试')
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
    await updateGuestbookMessage(message.id, {
      reply: normalized,
      expected_updated_at: message.updated_at
    })
    replyEditingId.value = null
    replyDraft.value = ''
    await refreshAfterMutation()
  } catch (exception) {
    if (exception?.status !== 401) {
      await showFailure(exception, '回复保存失败，请稍后再试')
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
.message {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: var(--sp-2) var(--sp-3);
  align-items: start;
  padding: var(--sp-4) 0;
  border-bottom: 1px solid var(--line);
  --avatar-size: 32px;
}
.avatar-skeleton {
  width: 32px;
  height: 32px;
  border-radius: 50%;
}
.message-body {
  min-width: 0;
}
.message-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 2px var(--sp-3);
  min-height: 32px;
}
.message-head strong,
.message-email {
  overflow-wrap: anywhere;
}
.message-text {
  max-width: 72ch;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.message-reply {
  margin-top: var(--sp-3);
  padding-left: var(--sp-4);
  border-left: 2px solid var(--line-strong);
}
.message-reply .message-text {
  color: var(--text-2);
}
.reply-editor {
  max-width: 640px;
  margin-top: var(--sp-3);
}
.reply-actions {
  display: flex;
  gap: var(--sp-2);
}
@media (max-width: 1100px) {
  .message-actions {
    grid-column: 2;
    /* 第一个按钮的文字与正文左边对齐。 */
    margin-left: calc(-1 * var(--sp-3));
  }
  .message-actions:has(> .btn-secondary) {
    margin-left: 0;
  }
}
@media (max-width: 700px) {
  .message {
    padding-bottom: var(--sp-2);
  }
  .message-actions {
    grid-column: 1 / -1;
  }
}
</style>
