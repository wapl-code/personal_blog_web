<template>
  <section class="card acct-section" aria-labelledby="acct-messages-title" :aria-busy="loading">
    <header class="acct-head">
      <h2 id="acct-messages-title">我的留言</h2>
      <p v-if="loaded && total">共 {{ total }} 条，包含待审核的。</p>
      <RouterLink to="/guestbook" class="text-link guestbook-link">
        去留言板
        <AppIcon name="arrow-right" :size="16" />
      </RouterLink>
    </header>

    <div class="messages">
      <p v-if="actionError" class="acct-message is-error" role="alert">{{ actionError }}</p>
      <div role="status">
        <p v-if="notice" class="acct-message is-success">{{ notice }}</p>
      </div>

      <LoadError v-if="error" :message="error" :busy="loading" @retry="reload()" />
      <div v-else-if="loading && !loaded" role="status">
        <span class="visually-hidden">正在加载你的留言…</span>
        <span v-for="n in 2" :key="n" class="own-message">
          <span class="skeleton line is-meta"></span>
          <span class="skeleton line"></span>
          <span class="skeleton line is-short"></span>
        </span>
      </div>
      <p v-else-if="loaded && !messages.length" class="messages-empty">
        还没有留言。写下第一条后，可以在这里查看和修改。
      </p>

      <div v-else :class="{ 'is-refreshing': loading }">
        <article v-for="message in messages" :key="message.id" class="own-message">
          <header class="own-message-head">
            <span
              class="badge"
              :class="message.status === 'pending' ? 'is-accent' : 'is-success'"
            >
              {{ message.status === 'pending' ? '待审核' : '已通过' }}
            </span>
            <time :datetime="message.created_at">{{ formatDateTime(message.created_at) }}</time>
          </header>

          <p v-if="editingId !== message.id" class="own-message-content">{{ message.content }}</p>

          <div v-if="message.admin_reply" class="own-message-reply">
            <div class="own-message-head">
              <span>站长回复</span>
              <time v-if="message.replied_at" :datetime="message.replied_at">
                {{ formatDateTime(message.replied_at) }}
              </time>
            </div>
            <p class="own-message-content">{{ message.admin_reply }}</p>
          </div>

          <div v-if="editingId === message.id" class="field own-message-editor">
            <textarea
              v-model="editContent"
              class="input"
              rows="3"
              maxlength="2000"
              aria-label="修改留言内容"
              :disabled="busy"
            ></textarea>
            <p class="field-hint">修改后会重新进入待审核状态，已有站长回复会被清除。</p>
            <div class="acct-actions">
              <ActionButton
                label="保存修改"
                busy-label="保存中…"
                done-label="已保存"
                :busy="busy"
                @click="saveEdit(message)"
              />
              <button
                type="button"
                class="btn btn-ghost"
                :disabled="busy"
                @click="editingId = null"
              >
                取消
              </button>
            </div>
          </div>

          <div v-else class="own-message-actions">
            <button
              type="button"
              class="btn btn-ghost btn-sm"
              :disabled="busy"
              @click="startEdit(message)"
            >
              编辑
            </button>
            <button
              type="button"
              class="btn btn-ghost btn-sm"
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
        :page="page"
        :total-pages="totalPages"
        :disabled="loading"
        label="我的留言分页"
        @change="changePage"
      />
    </div>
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
import ActionButton from '../ui/ActionButton.vue'
import AppIcon from '../ui/AppIcon.vue'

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
.guestbook-link {
  margin-top: var(--sp-3);
}
.messages {
  min-width: 0;
}
.messages > .acct-message,
.messages > [role='status'] > .acct-message {
  margin-bottom: var(--sp-4);
}
.messages-empty {
  color: var(--text-2);
}
.is-refreshing {
  opacity: 0.6;
}
.own-message {
  display: block;
  padding: var(--sp-5) 0 var(--sp-4);
  border-top: 1px solid var(--line);
}
.own-message:first-of-type {
  padding-top: 0;
  border-top: none;
}
.own-message-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-1) var(--sp-3);
  color: var(--text-2);
  font-size: var(--fs-xs);
}
.own-message-head time {
  color: var(--text-3);
}
.own-message-content {
  margin-top: var(--sp-2);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.own-message-reply {
  margin-top: var(--sp-4);
  padding-left: var(--sp-4);
  border-left: 2px solid var(--line-strong);
}
.own-message-reply .own-message-content {
  margin-top: var(--sp-1);
  color: var(--text-2);
}
.own-message-editor {
  margin-top: var(--sp-4);
}
/* 文字与上面的正文左对齐。 */
.own-message-actions {
  display: flex;
  margin: var(--sp-2) 0 0 calc(-1 * var(--sp-3));
}
.messages-pager {
  margin-top: var(--sp-4);
}
.line {
  height: 14px;
  margin-top: var(--sp-3);
}
.line.is-meta {
  width: 120px;
  margin-top: 0;
}
.line.is-short {
  width: 60%;
}
@media (max-width: 900px) {
  .guestbook-link {
    min-height: 44px;
    margin-top: 0;
  }
}
</style>
