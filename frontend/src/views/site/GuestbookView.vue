<template>
  <section ref="scroller" class="guestbook-page">
    <div class="guestbook-inner">
      <header class="guestbook-head">
        <p class="guestbook-kicker">WAPL · GUESTBOOK</p>
        <h1>留言板</h1>
        <p class="guestbook-lead">
          留下想说的话，也可以通过留言和站长交流。
        </p>
      </header>

      <div class="compose-shell" :class="{ 'is-active': composing }">
        <form
          v-tilt="8"
          class="compose-card liquid-glass"
          @submit.prevent="submitMessage"
          @focusin="focused = true"
          @focusout="handleFocusOut"
        >
          <div class="compose-head">
            <InitialAvatar
              class="compose-avatar"
              :name="authorName"
              :src="authStore.user?.avatar_url || ''"
            />
            <div class="compose-title">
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
            rows="2"
            :maxlength="MAX_LENGTH"
            placeholder="想说点什么……"
            aria-label="留言内容"
            aria-describedby="guestbook-visibility"
            :readonly="submitting"
          ></textarea>
          <div class="compose-footer">
            <span
              class="character-count"
              :class="{ 'is-near': content.length > MAX_LENGTH * 0.9 }"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="12" cy="12" r="9" />
                <circle
                  v-if="content.length"
                  class="count-ring"
                  cx="12"
                  cy="12"
                  r="9"
                  pathLength="1"
                  :style="{ strokeDashoffset: 1 - content.length / MAX_LENGTH }"
                />
              </svg>
              {{ content.length }}/{{ MAX_LENGTH }}
            </span>
            <p id="guestbook-visibility" class="compose-visibility">
              审核通过后，所有登录用户都能看到这条留言。
            </p>
            <ActionButton
              type="submit"
              class="compose-submit"
              label="提交留言"
              busy-label="提交中……"
              done-label="已提交"
              :busy="submitting"
              :success="success"
            >
              <template #icon>
                <svg viewBox="0 0 24 24">
                  <path d="M20.5 3.5L10 14M20.5 3.5l-6.5 17-4-6.5-6.5-4z" />
                </svg>
              </template>
            </ActionButton>
          </div>
          <p v-if="formError" class="compose-notice compose-notice-error" role="alert">
            {{ formError }}
          </p>
          <p class="compose-notice compose-notice-success" role="status">{{ success }}</p>
        </form>
      </div>

      <LoadError
        v-if="error"
        :message="error"
        :busy="loading"
        @retry="reload()"
      />
      <div v-else-if="loading && !loaded" class="message-list">
        <p class="guestbook-loading" role="status">正在翻看留言……</p>
        <div
          v-for="n in 4"
          :key="n"
          class="message-card message-skeleton shimmer"
          aria-hidden="true"
        ></div>
      </div>
      <div
        v-else-if="loaded && !messages.length"
        v-tilt="12"
        class="guestbook-empty liquid-glass"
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

      <div
        v-else-if="messages.length"
        class="message-list"
        :class="{ 'is-refreshing': loading }"
        :aria-busy="loading"
      >
        <article
          v-for="(message, order) in messages"
          :key="message.id"
          v-reveal="order"
          v-tilt="12"
          class="message-card liquid-glass"
          :class="{
            'is-pending': message.status === 'pending',
            'is-owner': message.author_is_admin
          }"
        >
          <header class="message-head">
            <InitialAvatar
              class="message-avatar"
              :name="message.author_name"
              :src="message.author_avatar_url || ''"
            />
            <div class="message-byline">
              <div class="message-author">
                <strong>{{ message.author_name }}</strong>
                <span v-if="message.author_is_admin" class="message-owner">
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path
                      d="M12 2.5l2.7 6.3 6.8.6-5.2 4.5 1.6 6.7L12 17l-5.9 3.6 1.6-6.7L2.5 9.4l6.8-.6z"
                    />
                  </svg>
                  站长
                </span>
              </div>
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
              <img
                v-if="siteStore.settings.avatar_url"
                class="reply-avatar"
                :src="mediaUrl(siteStore.settings.avatar_url, 160)"
                alt=""
                loading="lazy"
                decoding="async"
              />
              <span>站长回复</span>
              <time v-if="message.replied_at" :datetime="message.replied_at">
                {{ formatDateTime(message.replied_at) }}
              </time>
            </div>
            <p>{{ message.admin_reply }}</p>
          </div>
        </article>
      </div>

      <ListPager
        :page="page"
        :total-pages="totalPages"
        label="留言分页"
        @change="goToPage"
      />
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import {
  createGuestbookMessage,
  listGuestbookMessages
} from '../../api/guestbook.js'
import { errorMessage } from '../../api/http.js'
import ActionButton from '../../components/community/ActionButton.vue'
import InitialAvatar from '../../components/community/InitialAvatar.vue'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import { usePagedList } from '../../composables/usePagedList.js'
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { useAuthStore } from '../../stores/auth.js'
import { useSiteStore } from '../../stores/site.js'
import { formatDateTime } from '../../utils/date.js'
import { mediaUrl } from '../../utils/media.js'

const MAX_LENGTH = 2000

const authStore = useAuthStore()
const siteStore = useSiteStore()
const isAdmin = computed(() => authStore.isAdmin)
const authorName = computed(() => authStore.user?.display_name || '')

const scroller = ref(null)
const {
  items: messages,
  page,
  totalPages,
  loading,
  loaded,
  error,
  reload,
  goToPage
} = usePagedList(listGuestbookMessages, {
  fallbackError: '留言加载失败，请稍后再试'
})
const { restore } = useScrollMemory(scroller)

watch(loading, (value) => {
  if (!value && !error.value) restore()
})

// 未提交的文字留在当前标签页里：登录过期跳走再回来，或者误刷新，都不会丢。
const draftKey = `wapl:guestbook-draft:${authStore.user?.id ?? 'unknown'}`

function readDraft() {
  try {
    return window.sessionStorage.getItem(draftKey) || ''
  } catch {
    return ''
  }
}

function writeDraft(value) {
  try {
    if (value) window.sessionStorage.setItem(draftKey, value)
    else window.sessionStorage.removeItem(draftKey)
  } catch {
    // 存储不可用时只是没有草稿，不影响提交。
  }
}

const content = ref(readDraft())
const submitting = ref(false)
const formError = ref('')
const success = ref('')

watch(content, writeDraft, { flush: 'sync' })

// 正在写或已有内容时输入框保持展开，避免点按钮时页面跳动。
const focused = ref(false)
const composing = computed(() => focused.value || Boolean(content.value))

function handleFocusOut(event) {
  if (!event.currentTarget.contains(event.relatedTarget)) focused.value = false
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
  } catch (exception) {
    // 被限流时服务器会在文案里给出等待时间。
    formError.value = errorMessage(exception, '留言提交失败，请稍后再试')
    return
  } finally {
    submitting.value = false
  }
  if (page.value === 1) reload({ silent: true })
  else goToPage(1)
}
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
/* 写留言时，卡片背后亮起一圈极光。 */
.compose-shell {
  position: relative;
}
.compose-shell::before {
  position: absolute;
  inset: -10px;
  border-radius: 34px;
  background: linear-gradient(110deg, #38bdf8, #818cf8 38%, #e879f9 68%, #fbbf24);
  content: '';
  filter: blur(22px);
  opacity: 0;
  scale: 0.96;
  transition:
    opacity 0.6s ease,
    scale 0.6s var(--ease-out);
}
.compose-shell.is-active::before {
  opacity: 0.62;
  scale: 1;
}
.compose-card {
  padding: 22px 24px;
  border-radius: 26px;
  color: var(--glass-text);
}
/* 打字时卡片不跟着鼠标倾斜。 */
.is-active .compose-card.liquid-glass {
  transform: none;
}
.compose-head {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 14px;
}
.compose-title {
  flex: 1;
  min-width: 0;
}
.compose-head h2 {
  margin: 0;
  font-size: 20px;
  line-height: 1.3;
}
.compose-author {
  margin: 2px 0 0;
  overflow: hidden;
  color: var(--glass-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.compose-admin-link {
  flex-shrink: 0;
  color: var(--glass-link);
  font-size: 12px;
  text-decoration: none;
}
.compose-admin-link:hover {
  text-decoration: underline;
}
.compose-card textarea {
  display: block;
  width: 100%;
  min-height: 72px;
  box-sizing: border-box;
  padding: 14px 16px;
  border: 1px solid rgba(255, 255, 255, 0.8);
  border-radius: 16px;
  outline: none;
  background: rgba(255, 255, 255, 0.56);
  color: #12263f;
  font: inherit;
  font-size: 14px;
  line-height: 1.7;
  resize: vertical;
  transition:
    min-height 0.45s var(--ease-out),
    background 0.3s ease,
    border-color 0.3s ease,
    box-shadow 0.3s ease;
}
.is-active .compose-card textarea {
  min-height: 140px;
}
.compose-card textarea:focus {
  border-color: #60a5fa;
  background: rgba(255, 255, 255, 0.82);
  box-shadow:
    0 0 0 4px rgba(96, 165, 250, 0.24),
    0 10px 30px rgba(67, 56, 202, 0.14);
}
.compose-card textarea::placeholder {
  color: #43546a;
}
.compose-card textarea:read-only {
  opacity: 0.7;
}
.compose-footer {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 14px;
}
.character-count {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  flex: none;
  color: var(--glass-muted);
  font-family: var(--font-mono);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.character-count svg {
  width: 22px;
  height: 22px;
  fill: none;
  rotate: -90deg;
  stroke: rgba(18, 38, 63, 0.18);
  stroke-width: 3;
}
.character-count .count-ring {
  stroke: #4f46e5;
  stroke-dasharray: 1;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.25s ease;
}
.character-count.is-near {
  color: #9a3412;
}
.character-count.is-near .count-ring {
  stroke: #ea580c;
}
.compose-submit:hover :deep(.action-icon svg) {
  transform: translate(3px, -3px) rotate(6deg);
}
.compose-admin-link:focus-visible,
.guestbook-empty-link:focus-visible {
  outline: 2px solid #1d4ed8;
  outline-offset: 2px;
}
.compose-visibility {
  flex: 1;
  min-width: 0;
  margin: 0;
  color: var(--glass-muted);
  font-size: 12px;
  line-height: 1.6;
}
.compose-notice {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
}
.compose-notice:not(:empty) {
  margin-top: 10px;
}
.compose-notice-error {
  color: #991b1b;
}
.compose-notice-success {
  color: #14532d;
  font-weight: 500;
}
.guestbook-loading {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: 0;
  overflow: hidden;
  clip-path: inset(50%);
}
.guestbook-empty {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 24px 26px;
  border-radius: 20px;
  color: var(--glass-text);
  font-size: 14px;
  line-height: 1.7;
}
.guestbook-empty strong {
  color: #12263f;
  font-size: 20px;
}
.guestbook-empty-link {
  align-self: flex-start;
  margin-top: 8px;
  color: var(--glass-link, #1d4ed8);
  font-size: 13px;
  text-decoration: none;
}
.guestbook-empty-link:hover {
  text-decoration: underline;
}
.message-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
.message-list.is-refreshing .message-card {
  opacity: 0.6;
}
.message-card {
  display: flex;
  flex-direction: column;
  padding: 20px 22px;
  border-radius: 24px;
  color: var(--glass-text);
}
.message-card.is-pending {
  --liquid-border: rgba(250, 204, 21, 0.7);
}
.message-card.is-owner {
  --liquid-border: rgba(196, 181, 253, 0.9);
}
.message-skeleton {
  height: 150px;
  box-sizing: border-box;
  border: 1px solid rgba(255, 255, 255, 0.22);
  background: rgba(255, 255, 255, 0.16);
}
.message-head {
  display: flex;
  align-items: center;
  gap: 12px;
}
.message-avatar {
  transition: scale 0.4s var(--ease-spring);
}
.message-card:hover .message-avatar {
  scale: 1.08;
}
.message-byline {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.message-author {
  display: flex;
  align-items: center;
  gap: 8px;
}
.message-owner {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
  padding: 2px 9px 2px 7px;
  border-radius: 999px;
  background: linear-gradient(120deg, #4338ca, #9333ea);
  box-shadow: 0 4px 12px rgba(109, 40, 217, 0.34);
  color: #fff;
  font-size: 11px;
  line-height: 1.6;
}
.message-owner svg {
  width: 11px;
  height: 11px;
  fill: #fde68a;
}
.message-byline strong {
  min-width: 0;
  overflow-wrap: anywhere;
  color: #12263f;
  font-size: 15px;
}
.message-byline time {
  color: var(--glass-muted);
  font-size: 11px;
}
.message-pending {
  flex-shrink: 0;
  padding: 3px 10px;
  border-radius: 999px;
  background: #fef3c7;
  color: #854d0e;
  font-size: 11px;
}
.message-content {
  margin: 14px 0 0;
  color: var(--glass-text);
  font-size: 15px;
  line-height: 1.75;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.message-content:not(:last-child) {
  margin-bottom: 18px;
}
/* 站长回复：带小尖角的气泡，贴在卡片底部。 */
.message-reply {
  position: relative;
  margin-top: auto;
  padding: 12px 16px 14px;
  border-radius: 18px;
  background: linear-gradient(120deg, rgba(255, 255, 255, 0.72), rgba(238, 236, 255, 0.6));
  box-shadow: 0 8px 22px rgba(18, 38, 63, 0.1);
}
.message-reply::before {
  position: absolute;
  top: -8px;
  left: 20px;
  width: 18px;
  height: 8px;
  background: rgba(255, 255, 255, 0.72);
  clip-path: polygon(0 100%, 30% 0, 100% 100%);
  content: '';
}
.message-reply-head {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--glass-accent);
  font-size: 12px;
  font-weight: 600;
}
.reply-avatar {
  width: 24px;
  height: 24px;
  flex: none;
  border-radius: 50%;
  object-fit: cover;
}
.message-reply-head time {
  margin-left: auto;
  color: var(--glass-muted);
  font-size: 11px;
  font-weight: 400;
}
.message-reply p {
  margin: 8px 0 0;
  color: var(--glass-text);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
@media (max-width: 1100px) {
  .message-list {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 900px) {
  .guestbook-page {
    padding: 20px;
  }
  .compose-card,
  .message-card {
    padding: 18px;
  }
  /* 小于 16px 时 iOS 会在聚焦输入框后放大整个页面。 */
  .compose-card textarea {
    font-size: 16px;
  }
  .compose-admin-link,
  .guestbook-empty-link {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
  }
  .compose-admin-link {
    margin: -10px 0;
  }
}
@media (max-width: 700px) {
  .compose-footer {
    flex-wrap: wrap;
    justify-content: space-between;
  }
  .compose-visibility {
    order: -1;
    flex: 1 0 100%;
  }
}
@media (prefers-reduced-motion: reduce) {
  .compose-shell::before,
  .compose-card textarea,
  .count-ring,
  .message-avatar {
    transition: none;
  }
  .message-card:hover .message-avatar {
    scale: 1;
  }
  .compose-submit:hover :deep(.action-icon svg) {
    transform: none;
  }
}
</style>
