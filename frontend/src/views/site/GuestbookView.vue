<template>
  <section class="guestbook-page">
    <div class="guestbook-inner">
      <header class="guestbook-head">
        <p class="guestbook-kicker">WAPL · GUESTBOOK</p>
        <h1>留言板</h1>
        <p class="guestbook-lead">
          留下想说的话，审核后会出现在这里。也可以通过留言和站长交流。
        </p>
      </header>

      <form
        v-tilt="14"
        class="compose-card liquid-glass"
        @submit.prevent="submitMessage"
      >
        <div class="compose-head">
          <div>
            <h2>写留言</h2>
            <p class="compose-author">
              {{ authorName || '当前账号' }}
            </p>
          </div>
          <RouterLink
            v-if="isAdmin"
            to="/admin/guestbook"
            class="compose-admin-link"
          >
            去后台审核留言
          </RouterLink>
        </div>
        <textarea
          v-model="content"
          rows="4"
          maxlength="2000"
          placeholder="想说点什么……"
          :disabled="submitting"
        ></textarea>
        <div class="compose-footer">
          <span class="character-count">{{ content.length }}/2000</span>
          <button
            type="submit"
            class="compose-submit"
            :disabled="submitting"
          >
            {{ submitting ? '提交中……' : '提交留言' }}
          </button>
        </div>
        <p v-if="formError" class="compose-notice compose-notice-error" role="alert">
          {{ formError }}
        </p>
        <p v-else-if="success" class="compose-notice compose-notice-success">
          {{ success }}
        </p>
      </form>

      <p
        v-if="error"
        v-tilt="12"
        class="guestbook-state guestbook-state-error liquid-glass liquid-glass-error"
        role="alert"
      >
        {{ error }}
        <button type="button" class="guestbook-retry" @click="loadMessages">
          重新加载
        </button>
      </p>
      <p v-else-if="loading" v-tilt="12" class="guestbook-state liquid-glass">
        正在翻看留言……
      </p>
      <div
        v-else-if="!messages.length"
        v-tilt="12"
        class="guestbook-state guestbook-empty liquid-glass"
      >
        <strong>还没有留言</strong>
        <span>写下第一条留言，和这里打个招呼吧。</span>
        <RouterLink
          v-if="isAdmin"
          to="/admin/guestbook"
          class="guestbook-empty-link"
        >
          去后台审核留言
        </RouterLink>
      </div>

      <div v-else class="message-list">
        <article
          v-for="message in messages"
          :key="message.id"
          v-tilt="14"
          class="message-card liquid-glass"
          :class="{ 'is-pending': message.status === 'pending' }"
        >
          <header class="message-head">
            <img
              v-if="message.author_avatar_url"
              class="message-avatar-image"
              :src="message.author_avatar_url"
              alt=""
              loading="lazy"
            />
            <span v-else class="message-avatar" aria-hidden="true">
              {{ initialOf(message.author_name) }}
            </span>
            <div class="message-byline">
              <strong>{{ message.author_name }}</strong>
              <time :datetime="message.created_at">
                {{ formatDateTime(message.created_at) }}
              </time>
            </div>
            <span
              v-if="message.status === 'pending'"
              class="message-pending"
            >
              待审核
            </span>
          </header>

          <p class="message-content">{{ message.content }}</p>

          <div v-if="message.admin_reply" class="message-reply">
            <div class="message-reply-head">
              <span>站长回复</span>
              <time v-if="message.replied_at" :datetime="message.replied_at">
                {{ formatDateTime(message.replied_at) }}
              </time>
            </div>
            <p>{{ message.admin_reply }}</p>
          </div>
        </article>
      </div>

      <nav
        v-if="!loading && !error && totalPages > 1"
        class="guestbook-pager"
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
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  createGuestbookMessage,
  listGuestbookMessages
} from '../../api/guestbook.js'
import { useAuthStore } from '../../stores/auth.js'
import { formatDateTime } from '../../utils/date.js'

const authStore = useAuthStore()
const pageSize = 10

const messages = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(true)
const error = ref('')
const content = ref('')
const submitting = ref(false)
const formError = ref('')
const success = ref('')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
const isAdmin = computed(() => authStore.isAdmin)
const authorName = computed(() => authStore.user?.display_name || '')

function initialOf(name) {
  return String(name || '?').trim().slice(0, 1).toUpperCase() || '?'
}

async function loadMessages() {
  loading.value = true
  error.value = ''
  try {
    const data = await listGuestbookMessages({
      page: page.value,
      page_size: pageSize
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

async function submitMessage() {
  if (submitting.value) return
  formError.value = ''
  success.value = ''
  const normalized = content.value.trim()
  if (!normalized) {
    formError.value = '请输入留言内容。'
    return
  }
  submitting.value = true
  try {
    await createGuestbookMessage(normalized)
    content.value = ''
    success.value = '留言已提交，等待管理员审核。'
    page.value = 1
    await loadMessages()
  } catch (exception) {
    if (exception?.status !== 401) {
      formError.value = exception?.message || '留言提交失败，请稍后再试'
    }
  } finally {
    submitting.value = false
  }
}

function goToPage(nextPage) {
  if (nextPage < 1 || nextPage > totalPages.value || loading.value) return
  page.value = nextPage
  loadMessages()
}

onMounted(loadMessages)
</script>

<style scoped>
.guestbook-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.guestbook-inner {
  display: flex;
  flex-direction: column;
  gap: 20px;
  width: 100%;
  max-width: 960px;
  margin: 0 auto;
}
.guestbook-head {
  color: #fff;
}
.guestbook-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.68);
  font-size: 11px;
  letter-spacing: 3px;
}
.guestbook-head h1 {
  margin: 0 0 10px;
  font-size: 34px;
}
.guestbook-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.82);
  font-size: 14px;
  line-height: 1.7;
}
.compose-card {
  padding: 22px 24px;
  border-radius: 24px;
  color: #22344c;
}
.compose-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 12px;
}
.compose-head h2 {
  margin: 0;
  font-size: 20px;
}
.compose-author {
  margin: 4px 0 0;
  color: #456180;
  font-size: 12px;
}
.compose-admin-link {
  flex-shrink: 0;
  color: #2563eb;
  font-size: 12px;
  text-decoration: none;
}
.compose-admin-link:hover {
  text-decoration: underline;
}
.compose-card textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 12px 14px;
  border: 1px solid rgba(255, 255, 255, 0.75);
  border-radius: 14px;
  outline: none;
  background: rgba(255, 255, 255, 0.55);
  color: #1e3450;
  font: inherit;
  font-size: 14px;
  line-height: 1.7;
  resize: vertical;
}
.compose-card textarea:focus {
  border-color: #7db7ff;
  box-shadow: 0 0 0 3px rgba(125, 183, 255, 0.18);
}
.compose-card textarea:disabled {
  opacity: 0.7;
}
.compose-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 10px;
}
.character-count {
  color: #456180;
  font-size: 12px;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}
.compose-submit {
  padding: 9px 18px;
  border: none;
  border-radius: 10px;
  background: #2563eb;
  color: #fff;
  font: inherit;
  font-size: 13px;
  cursor: pointer;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22);
}
.compose-submit:hover:not(:disabled) {
  background: #1d4ed8;
}
.compose-submit:disabled {
  opacity: 0.55;
  cursor: wait;
}
.compose-notice {
  margin: 10px 0 0;
  font-size: 13px;
  line-height: 1.6;
}
.compose-notice-error {
  color: #b91c1c;
}
.compose-notice-success {
  color: #15803d;
}
.guestbook-state {
  margin: 0;
  padding: 24px 26px;
  border-radius: 20px;
  color: #22344c;
  font-size: 14px;
  line-height: 1.7;
}
.guestbook-state-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  color: #991b1b;
}
.guestbook-retry {
  flex-shrink: 0;
  padding: 7px 12px;
  border: 1px solid rgba(153, 27, 27, 0.25);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.45);
  color: inherit;
  cursor: pointer;
}
.guestbook-empty {
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.guestbook-empty strong {
  color: #12263f;
  font-size: 20px;
}
.guestbook-empty-link {
  align-self: flex-start;
  margin-top: 8px;
  color: #2563eb;
  font-size: 13px;
  text-decoration: none;
}
.guestbook-empty-link:hover {
  text-decoration: underline;
}
.message-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.message-card {
  padding: 20px 24px;
  border-radius: 22px;
  color: #22344c;
}
.message-card.is-pending {
  --liquid-border: rgba(250, 204, 21, 0.55);
}
.message-head {
  display: flex;
  align-items: center;
  gap: 12px;
}
.message-avatar {
  display: grid;
  width: 38px;
  height: 38px;
  flex: none;
  place-items: center;
  border-radius: 50%;
  background: rgba(37, 99, 235, 0.1);
  color: #2563eb;
  font-size: 15px;
  font-weight: 600;
}
.message-avatar-image {
  width: 38px;
  height: 38px;
  flex: none;
  border: 1px solid rgba(255, 255, 255, 0.7);
  border-radius: 50%;
  object-fit: cover;
}
.message-byline {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.message-byline strong {
  color: #172b46;
  font-size: 14px;
}
.message-byline time {
  color: #456180;
  font-size: 11px;
}
.message-pending {
  flex-shrink: 0;
  padding: 3px 9px;
  border-radius: 999px;
  background: rgba(250, 204, 21, 0.18);
  color: #a16207;
  font-size: 11px;
}
.message-content {
  margin: 14px 0 0;
  color: var(--text-body);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.message-reply {
  margin-top: 16px;
  padding: 12px 14px;
  border-left: 3px solid #7db7ff;
  border-radius: 0 12px 12px 0;
  background: rgba(255, 255, 255, 0.48);
}
.message-reply-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: #2563eb;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 1px;
}
.message-reply-head time {
  color: #456180;
  font-weight: 400;
  letter-spacing: 0;
}
.message-reply p {
  margin: 7px 0 0;
  color: var(--text-body);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.guestbook-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  padding: 4px 0 12px;
  color: rgba(255, 255, 255, 0.85);
  font-size: 13px;
}
.guestbook-pager button {
  padding: 8px 14px;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.18);
  color: #fff;
  font: inherit;
  cursor: pointer;
}
.guestbook-pager button:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.3);
}
.guestbook-pager button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
@media (max-width: 900px) {
  .guestbook-page {
    padding: 20px;
  }
  .compose-card,
  .message-card {
    padding: 18px;
  }
}
</style>
