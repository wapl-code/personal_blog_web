<template>
  <section class="acct-card liquid-glass" :aria-busy="loading">
    <div class="acct-heading">
      <div>
        <h2>我的留言</h2>
        <p class="acct-hint">待审核和已通过的留言都在这里。</p>
      </div>
      <div class="heading-actions">
        <span v-if="loaded" class="message-total">{{ total }} 条</span>
        <RouterLink to="/guestbook" class="acct-link">去留言板</RouterLink>
      </div>
    </div>

    <p v-if="actionError" class="acct-notice is-error" role="alert">{{ actionError }}</p>
    <div role="status">
      <p v-if="notice" class="acct-notice is-success">{{ notice }}</p>
    </div>

    <LoadError v-if="error" :message="error" :busy="loading" @retry="reload()" />
    <div v-else-if="loading && !loaded" class="message-list">
      <p class="visually-hidden" role="status">正在加载你的留言……</p>
      <div v-for="n in 2" :key="n" class="message-skeleton shimmer" aria-hidden="true"></div>
    </div>
    <div v-else-if="loaded && !messages.length" class="messages-empty">
      <strong>还没有留言</strong>
      <span>在留言板留下第一条留言后，可以在这里查看和修改。</span>
    </div>

    <div v-else class="message-list" :class="{ 'is-refreshing': loading }">
      <article
        v-for="message in messages"
        :key="message.id"
        class="own-message"
        :class="{ 'is-editing': editingId === message.id }"
      >
        <header class="own-message-head">
          <span class="status-badge" :class="message.status">
            {{ message.status === 'pending' ? '待审核' : '已通过' }}
          </span>
          <time :datetime="message.created_at">
            {{ formatDateTime(message.created_at) }}
          </time>
        </header>

        <p class="own-message-content">{{ message.content }}</p>

        <div v-if="message.admin_reply" class="own-message-reply">
          <div class="own-reply-head">
            <span>站长回复</span>
            <time v-if="message.replied_at" :datetime="message.replied_at">
              {{ formatDateTime(message.replied_at) }}
            </time>
          </div>
          <p>{{ message.admin_reply }}</p>
        </div>

        <div v-if="editingId === message.id" class="own-message-editor">
          <textarea
            v-model="editContent"
            class="acct-input"
            rows="3"
            maxlength="2000"
            aria-label="修改留言内容"
            :disabled="busy"
          ></textarea>
          <p class="acct-hint">
            修改后会重新进入待审核状态，已有站长回复会被清除。
          </p>
          <div class="own-message-actions">
            <button
              type="button"
              class="acct-secondary"
              :disabled="busy"
              @click="editingId = null"
            >
              取消
            </button>
            <ActionButton
              label="保存修改"
              busy-label="保存中……"
              done-label="已保存"
              :busy="busy"
              @click="saveEdit(message)"
            />
          </div>
        </div>

        <div v-else class="own-message-actions">
          <button
            type="button"
            class="acct-text-button"
            :disabled="busy"
            @click="startEdit(message)"
          >
            编辑
          </button>
          <button
            type="button"
            class="acct-text-button is-danger"
            :disabled="busy"
            @click="removeMessage(message)"
          >
            删除
          </button>
        </div>
      </article>
    </div>

    <ListPager
      v-if="loaded && !error"
      class="messages-pager"
      tone="admin"
      :page="page"
      :total-pages="totalPages"
      :disabled="loading"
      label="我的留言分页"
      @change="changePage"
    />
  </section>
</template>

<script setup>
import { ref } from 'vue'
import {
  deleteOwnGuestbookMessage,
  listOwnGuestbookMessages,
  updateOwnGuestbookMessage
} from '../../api/account.js'
import { errorMessage } from '../../api/http.js'
import { usePagedList } from '../../composables/usePagedList.js'
import { formatDateTime } from '../../utils/date.js'
import ListPager from '../ListPager.vue'
import LoadError from '../LoadError.vue'
import ActionButton from '../community/ActionButton.vue'

const {
  items: messages,
  total,
  page,
  totalPages,
  loading,
  loaded,
  error,
  reload,
  goToPage
} = usePagedList(listOwnGuestbookMessages, {
  pageSize: 5,
  fallbackError: '留言加载失败，请稍后再试',
  urlState: false
})

const editingId = ref(null)
const editContent = ref('')
const busy = ref(false)
const actionError = ref('')
const notice = ref('')

function clearFeedback() {
  actionError.value = ''
  notice.value = ''
}

function changePage(nextPage) {
  editingId.value = null
  clearFeedback()
  goToPage(nextPage)
}

function startEdit(message) {
  editingId.value = message.id
  editContent.value = message.content
  clearFeedback()
}

async function runAction(request, message, fallback) {
  busy.value = true
  clearFeedback()
  try {
    await request()
    editingId.value = null
    notice.value = message
    await reload({ silent: true })
  } catch (exception) {
    actionError.value = errorMessage(exception, fallback)
  } finally {
    busy.value = false
  }
}

async function saveEdit(message) {
  if (busy.value) return
  const normalized = editContent.value.trim()
  if (!normalized) {
    actionError.value = '留言内容不能为空。'
    return
  }
  await runAction(
    () => updateOwnGuestbookMessage(message.id, normalized),
    '留言已修改，会重新进入待审核。',
    '留言修改失败，请稍后再试'
  )
}

async function removeMessage(message) {
  if (!window.confirm('确定删除这条留言吗？')) return
  await runAction(
    () => deleteOwnGuestbookMessage(message.id),
    '留言已删除。',
    '留言删除失败，请稍后再试'
  )
}
</script>

<style src="./account.css"></style>
<style scoped>
.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: 0;
  overflow: hidden;
  clip-path: inset(50%);
}
.heading-actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 14px;
}
.message-total {
  color: var(--glass-muted);
  font-size: 13px;
}
.messages-empty {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: var(--glass-muted);
  font-size: 14px;
  line-height: 1.8;
}
.messages-empty strong {
  color: #12263f;
  font-size: 16px;
}
.message-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.acct-notice + .message-list,
[role='status']:not(:empty) + .message-list {
  margin-top: 14px;
}
.message-list.is-refreshing {
  opacity: 0.6;
}
.message-skeleton {
  height: 108px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.34);
}
.own-message {
  padding: 16px 18px 12px;
  border: 1px solid rgba(255, 255, 255, 0.7);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.36);
  transition: background 0.3s ease;
}
.own-message:hover,
.own-message.is-editing {
  background: rgba(255, 255, 255, 0.56);
}
.own-message-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.own-message-head time,
.own-reply-head time {
  color: var(--glass-muted);
  font-size: 11px;
}
.status-badge {
  padding: 3px 11px;
  border-radius: 999px;
  font-size: 11px;
}
.status-badge.pending {
  background: #fef3c7;
  color: #854d0e;
}
.status-badge.approved {
  background: #d1fae5;
  color: #065f46;
}
.own-message-content {
  margin: 12px 0 0;
  color: var(--glass-text);
  font-size: 14px;
  line-height: 1.75;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.own-message-reply {
  margin-top: 12px;
  padding: 12px 16px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.6);
}
.own-reply-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: var(--glass-accent);
  font-size: 12px;
  font-weight: 600;
}
.own-reply-head time {
  font-weight: 400;
}
.own-message-reply p {
  margin: 6px 0 0;
  color: var(--glass-text);
  font-size: 13px;
  line-height: 1.7;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.own-message-editor {
  margin-top: 14px;
}
.own-message-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 8px;
}
.messages-pager {
  margin-top: 14px;
  color: var(--glass-text);
}
@media (prefers-reduced-motion: reduce) {
  .own-message {
    transition: none;
  }
}
</style>
