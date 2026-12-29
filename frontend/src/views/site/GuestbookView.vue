<template>
  <section ref="scroller" class="page">
    <div class="page-inner guestbook">
      <PageHeader title="留言板" lead="留下想说的话，也可以在这里和站长交流。">
        <RouterLink to="/settings#messages" class="btn btn-secondary">我的留言</RouterLink>
        <RouterLink v-if="isAdmin" to="/admin/guestbook" class="btn btn-secondary">
          审核留言
        </RouterLink>
      </PageHeader>

      <form v-tilt="0" class="card entry compose" @submit.prevent="submitMessage">
        <InitialAvatar :name="authorName" :src="authStore.user?.avatar_url || ''" />
        <label class="entry-head" for="guestbook-content">
          <strong>{{ authorName || '当前账号' }}</strong>
          <span class="visually-hidden">，写留言</span>
        </label>
        <div class="entry-body">
          <textarea
            id="guestbook-content"
            v-model="content"
            class="input"
            rows="3"
            :maxlength="MAX_LENGTH"
            placeholder="想说点什么……"
            aria-describedby="guestbook-visibility"
            :readonly="submitting"
          ></textarea>
          <p v-if="formError" class="field-error compose-notice" role="alert">{{ formError }}</p>
          <p class="compose-notice compose-success" role="status">{{ success }}</p>
          <div class="compose-foot">
            <p id="guestbook-visibility" class="field-hint">审核通过后，所有登录用户都能看到。</p>
            <span
              class="compose-count"
              :class="{ 'is-near': content.length > MAX_LENGTH * 0.9 }"
            >
              {{ content.length }} / {{ MAX_LENGTH }}
            </span>
            <ActionButton
              type="submit"
              class="compose-submit"
              label="提交留言"
              busy-label="提交中……"
              done-label="已提交"
              :busy="submitting"
              :success="success"
            />
          </div>
        </div>
      </form>

      <LoadError
        v-if="error"
        :message="error"
        :busy="loading"
        @retry="reload()"
      />
      <div v-else-if="loading && !loaded" class="card messages">
        <p class="visually-hidden" role="status">正在翻看留言……</p>
        <div v-for="n in 4" :key="n" class="entry" aria-hidden="true">
          <i class="skeleton entry-avatar-skeleton"></i>
          <div class="entry-head">
            <i class="skeleton" style="width: 120px; height: 15px"></i>
          </div>
          <div class="entry-body">
            <i class="skeleton" :style="{ width: n % 2 ? '78%' : '52%', height: '15px' }"></i>
          </div>
        </div>
      </div>
      <EmptyState
        v-else-if="loaded && !messages.length"
        title="还没有留言"
        text="写下第一条，和这里打个招呼吧。"
      />

      <div
        v-else-if="messages.length"
        v-tilt="0"
        class="card messages"
        :class="{ 'is-refreshing': loading }"
        :aria-busy="loading"
      >
        <article
          v-for="(message, order) in messages"
          :key="message.id"
          v-reveal="order"
          class="entry"
        >
          <InitialAvatar :name="message.author_name" :src="message.author_avatar_url || ''" />
          <header class="entry-head">
            <strong>{{ message.author_name }}</strong>
            <span v-if="message.author_is_admin" class="tag">站长</span>
            <time class="meta" :datetime="message.created_at">
              {{ formatDateTime(message.created_at) }}
            </time>
          </header>
          <div class="entry-body">
            <p class="entry-text">{{ message.content }}</p>
            <!-- 列表里的待审核留言只会是自己写的。 -->
            <p v-if="message.status === 'pending'" class="entry-pending">
              <span class="badge is-accent">待审核</span>
              <span>现在只有你能看到</span>
              <RouterLink to="/settings#messages" class="text-link">修改或删除</RouterLink>
            </p>

            <div v-if="message.admin_reply" class="reply">
              <div class="reply-head">
                <InitialAvatar
                  v-if="siteStore.settings.avatar_url"
                  class="reply-avatar"
                  name="站长"
                  :src="mediaUrl(siteStore.settings.avatar_url, 160)"
                />
                <strong>站长回复</strong>
                <time v-if="message.replied_at" class="meta" :datetime="message.replied_at">
                  {{ formatDateTime(message.replied_at) }}
                </time>
              </div>
              <p class="entry-text">{{ message.admin_reply }}</p>
            </div>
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
import ActionButton from '../../components/ui/ActionButton.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import InitialAvatar from '../../components/ui/InitialAvatar.vue'
import PageHeader from '../../components/ui/PageHeader.vue'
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
/* 写留言和每条留言共用一种版式：左侧头像，右侧名字和内容。 */
.entry {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr);
  gap: 0 var(--sp-4);
  padding: var(--sp-5) 0;
  border-top: 1px solid var(--line);
}
.entry-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0 var(--sp-2);
  min-width: 0;
  min-height: 40px;
}
.entry-head strong {
  min-width: 0;
  line-height: var(--lh-ui);
  overflow-wrap: anywhere;
}
.entry-head .meta {
  margin-left: auto;
}
.entry-body {
  grid-column: 2;
  min-width: 0;
}
.entry-text {
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.entry-avatar-skeleton {
  width: 40px;
  height: 40px;
  border-radius: var(--r-full);
}
.entry-pending {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0 var(--sp-3);
  margin-top: var(--sp-2);
  color: var(--text-3);
  font-size: var(--fs-sm);
}
.entry-pending .text-link {
  font-size: inherit;
  text-decoration: underline;
  text-decoration-color: var(--line-strong);
  text-underline-offset: 4px;
}

.guestbook {
  max-width: 820px;
}
.compose {
  margin-bottom: 20px;
  padding: var(--sp-5);
  border: 1px solid var(--line);
}
.compose .input {
  display: block;
}
.compose-foot {
  display: flex;
  align-items: center;
  gap: var(--sp-3) var(--sp-4);
  margin-top: var(--sp-3);
}
.compose-foot .field-hint {
  flex: 1;
  min-width: 0;
}
.compose-count {
  flex: none;
  color: var(--text-3);
  font-size: var(--fs-sm);
  font-variant-numeric: tabular-nums;
}
.compose-count.is-near {
  color: var(--accent);
}
.compose-notice:not(:empty) {
  margin-top: var(--sp-2);
}
.compose-success {
  color: var(--success);
  font-size: var(--fs-sm);
}

.messages {
  padding: 0 var(--sp-5);
}
.messages > :nth-child(1 of .entry) {
  border-top: none;
}
.messages {
  transition: opacity var(--dur-2) ease;
}
.messages.is-refreshing {
  opacity: 0.55;
}
.reply {
  margin-top: var(--sp-4);
  padding-left: var(--sp-4);
  border-left: 2px solid var(--line-strong);
  color: var(--text-2);
}
.reply-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0 var(--sp-2);
  margin-bottom: var(--sp-1);
  font-size: var(--fs-sm);
}
.reply-head strong {
  color: var(--text-1);
}
.reply-head .meta {
  margin-left: auto;
}
.reply-avatar {
  --avatar-size: 24px;
}
@media (max-width: 900px) {
  .entry-pending .text-link {
    min-height: 44px;
  }
}
@media (max-width: 600px) {
  .entry {
    gap: var(--sp-2) var(--sp-3);
    padding: var(--sp-4) 0;
  }
  .entry-body {
    grid-column: 1 / -1;
  }
  .compose {
    padding: var(--sp-4);
  }
  .messages {
    padding: 0 var(--sp-4);
  }
  .compose-foot {
    flex-wrap: wrap;
    justify-content: space-between;
  }
  .compose-foot .field-hint {
    flex: 1 0 100%;
  }
}
@media (prefers-reduced-motion: reduce) {
  .messages {
    transition: none;
  }
}
</style>
