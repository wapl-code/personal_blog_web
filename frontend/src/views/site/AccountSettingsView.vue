<template>
  <section class="settings-page">
    <div class="settings-inner">
      <header class="settings-head">
        <p class="settings-kicker">WAPL · ACCOUNT</p>
        <h1>设置</h1>
        <p class="settings-lead">管理你的头像、昵称、密码和留言。</p>
      </header>

      <div class="settings-grid">
        <section class="settings-card profile-card">
          <div class="card-heading">
            <div>
              <h2>个人资料</h2>
              <p class="card-hint">这些信息会用在侧栏和留言板。</p>
            </div>
            <span class="role-tag">{{ isAdmin ? '管理员' : '成员' }}</span>
          </div>

          <div class="avatar-editor">
            <img
              v-if="user?.avatar_url"
              class="avatar-preview"
              :src="user.avatar_url"
              :alt="user.display_name"
            />
            <span v-else class="avatar-preview avatar-fallback" aria-hidden="true">
              {{ initial }}
            </span>
            <div class="avatar-copy">
              <div class="avatar-buttons">
                <button
                  type="button"
                  class="secondary-button"
                  :disabled="uploadingAvatar"
                  @click="chooseAvatar"
                >
                  {{
                    uploadingAvatar
                      ? '上传中……'
                      : user?.avatar_url
                        ? '更换头像'
                        : '上传头像'
                  }}
                </button>
                <button
                  v-if="user?.avatar_url"
                  type="button"
                  class="text-button"
                  :disabled="uploadingAvatar"
                  @click="removeAvatar"
                >
                  移除头像
                </button>
              </div>
              <input
                ref="avatarInput"
                class="hidden-input"
                type="file"
                accept="image/jpeg,image/png,image/webp,image/gif"
                @change="handleAvatarFile"
              />
              <p class="card-hint">
                支持 JPG、PNG、WebP、GIF，大小不超过 8 MB。
              </p>
              <p v-if="avatarError" class="notice error" role="alert">
                {{ avatarError }}
              </p>
              <p v-else-if="avatarSuccess" class="notice success">
                {{ avatarSuccess }}
              </p>
            </div>
          </div>

          <form class="profile-form" @submit.prevent="saveProfile">
            <label for="account-display-name">显示名称</label>
            <div class="inline-form">
              <input
                id="account-display-name"
                v-model="displayName"
                type="text"
                maxlength="50"
                :disabled="savingProfile"
              />
              <button
                type="submit"
                class="primary-button"
                :disabled="savingProfile"
              >
                {{ savingProfile ? '保存中……' : '保存昵称' }}
              </button>
            </div>
            <p class="card-hint">
              显示在侧栏、留言板等位置，最多 50 个字符。
            </p>
            <p v-if="profileError" class="notice error" role="alert">
              {{ profileError }}
            </p>
            <p v-else-if="profileSuccess" class="notice success">
              {{ profileSuccess }}
            </p>
          </form>

          <dl class="account-meta">
            <div>
              <dt>邮箱</dt>
              <dd>{{ user?.email }}</dd>
            </div>
            <div>
              <dt>角色</dt>
              <dd>{{ isAdmin ? '管理员' : '成员' }}</dd>
            </div>
            <div v-if="joinedAt">
              <dt>加入时间</dt>
              <dd>{{ joinedAt }}</dd>
            </div>
          </dl>
        </section>

        <section class="settings-card password-card">
          <div class="card-heading">
            <div>
              <h2>修改密码</h2>
              <p class="card-hint">
                修改后当前设备保持登录，其他设备会退出。
              </p>
            </div>
          </div>

          <form class="password-form" @submit.prevent="savePassword">
            <div class="field">
              <label for="current-password">当前密码</label>
              <input
                id="current-password"
                v-model="currentPassword"
                type="password"
                autocomplete="current-password"
                :disabled="savingPassword"
              />
            </div>
            <div class="field">
              <label for="new-password">新密码</label>
              <input
                id="new-password"
                v-model="newPassword"
                type="password"
                autocomplete="new-password"
                minlength="8"
                :disabled="savingPassword"
              />
            </div>
            <div class="field">
              <label for="confirm-password">确认新密码</label>
              <input
                id="confirm-password"
                v-model="confirmPassword"
                type="password"
                autocomplete="new-password"
                minlength="8"
                :disabled="savingPassword"
              />
            </div>
            <p class="card-hint">至少 8 个字符。</p>
            <p v-if="passwordError" class="notice error" role="alert">
              {{ passwordError }}
            </p>
            <p v-else-if="passwordSuccess" class="notice success">
              {{ passwordSuccess }}
            </p>
            <div class="password-actions">
              <button
                type="submit"
                class="primary-button"
                :disabled="savingPassword"
              >
                {{ savingPassword ? '更新中……' : '更新密码' }}
              </button>
            </div>
          </form>
        </section>
      </div>

      <section class="settings-card messages-card">
        <div class="card-heading">
          <div>
            <h2>我的留言</h2>
            <p class="card-hint">待审核和已通过的留言都在这里。</p>
          </div>
          <div class="message-head-actions">
            <span class="section-count">{{ messagesTotal }} 条</span>
            <RouterLink to="/guestbook" class="card-link">
              去留言板
            </RouterLink>
          </div>
        </div>

        <p v-if="messagesError" class="notice error" role="alert">
          {{ messagesError }}
        </p>
        <p v-else-if="messageError" class="notice error" role="alert">
          {{ messageError }}
        </p>
        <p v-else-if="messageNotice" class="notice success">
          {{ messageNotice }}
        </p>

        <p v-if="messagesLoading" class="messages-state">
          正在加载你的留言……
        </p>
        <div v-else-if="!messages.length" class="messages-state messages-empty">
          <strong>还没有留言</strong>
          <span>在留言板留下第一条留言后，可以在这里查看和修改。</span>
        </div>

        <div v-else class="own-message-list">
          <article
            v-for="message in messages"
            :key="message.id"
            class="own-message"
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
                rows="3"
                maxlength="2000"
                :disabled="savingMessage"
              ></textarea>
              <p class="card-hint">
                修改后会重新进入待审核状态，已有站长回复会被清除。
              </p>
              <div class="own-editor-actions">
                <button
                  type="button"
                  class="secondary-button"
                  :disabled="savingMessage"
                  @click="cancelEdit"
                >
                  取消
                </button>
                <button
                  type="button"
                  class="primary-button"
                  :disabled="savingMessage"
                  @click="saveEdit(message)"
                >
                  {{ savingMessage ? '保存中……' : '保存修改' }}
                </button>
              </div>
            </div>

            <div v-else class="own-message-actions">
              <button
                type="button"
                class="text-button"
                @click="startEdit(message)"
              >
                编辑
              </button>
              <button
                type="button"
                class="text-button danger"
                @click="removeMessage(message)"
              >
                删除
              </button>
            </div>
          </article>
        </div>

        <nav
          v-if="!messagesLoading && messagesTotalPages > 1"
          class="settings-pager"
          aria-label="我的留言分页"
        >
          <button
            type="button"
            :disabled="messagesPage <= 1"
            @click="goToMessagePage(messagesPage - 1)"
          >
            上一页
          </button>
          <span>第 {{ messagesPage }} / {{ messagesTotalPages }} 页</span>
          <button
            type="button"
            :disabled="messagesPage >= messagesTotalPages"
            @click="goToMessagePage(messagesPage + 1)"
          >
            下一页
          </button>
        </nav>
      </section>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import {
  changeAccountPassword,
  deleteOwnGuestbookMessage,
  listOwnGuestbookMessages,
  removeAccountAvatar,
  updateAccountProfile,
  updateOwnGuestbookMessage,
  uploadAccountAvatar
} from '../../api/account.js'
import { useAuthStore } from '../../stores/auth.js'
import { formatDate, formatDateTime } from '../../utils/date.js'

const authStore = useAuthStore()
const messagesPageSize = 5
const maxAvatarBytes = 8 * 1024 * 1024
const allowedAvatarTypes = new Set([
  'image/jpeg',
  'image/png',
  'image/webp',
  'image/gif'
])

const user = computed(() => authStore.user)
const isAdmin = computed(() => authStore.isAdmin)
const initial = computed(() => {
  const name = user.value?.display_name || user.value?.email || '?'
  return String(name).trim().slice(0, 1).toUpperCase() || '?'
})
const joinedAt = computed(() =>
  user.value?.created_at ? formatDate(user.value.created_at) : ''
)

const displayName = ref(authStore.user?.display_name || '')
const avatarInput = ref(null)
const uploadingAvatar = ref(false)
const avatarError = ref('')
const avatarSuccess = ref('')
const savingProfile = ref(false)
const profileError = ref('')
const profileSuccess = ref('')
const currentPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const savingPassword = ref(false)
const passwordError = ref('')
const passwordSuccess = ref('')

const messages = ref([])
const messagesTotal = ref(0)
const messagesPage = ref(1)
const messagesLoading = ref(true)
const messagesError = ref('')
const messageError = ref('')
const messageNotice = ref('')
const editingId = ref(null)
const editContent = ref('')
const savingMessage = ref(false)

const messagesTotalPages = computed(() =>
  Math.max(1, Math.ceil(messagesTotal.value / messagesPageSize))
)

watch(
  () => authStore.user?.display_name,
  (name) => {
    if (typeof name === 'string') displayName.value = name
  }
)

function chooseAvatar() {
  avatarInput.value?.click()
}

async function handleAvatarFile(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  avatarError.value = ''
  avatarSuccess.value = ''
  if (!allowedAvatarTypes.has(file.type)) {
    avatarError.value = '只支持 JPG、PNG、WebP、GIF 图片。'
    return
  }
  if (file.size > maxAvatarBytes) {
    avatarError.value = '头像不能超过 8 MB。'
    return
  }
  uploadingAvatar.value = true
  try {
    const updated = await uploadAccountAvatar(file)
    authStore.setUser(updated)
    avatarSuccess.value = '头像已更新。'
  } catch (exception) {
    if (exception?.status !== 401) {
      avatarError.value = exception?.message || '头像上传失败，请稍后再试'
    }
  } finally {
    uploadingAvatar.value = false
  }
}

async function removeAvatar() {
  if (!window.confirm('确定移除当前头像吗？')) return
  uploadingAvatar.value = true
  avatarError.value = ''
  avatarSuccess.value = ''
  try {
    const updated = await removeAccountAvatar()
    authStore.setUser(updated)
    avatarSuccess.value = '头像已移除。'
  } catch (exception) {
    if (exception?.status !== 401) {
      avatarError.value = exception?.message || '头像移除失败，请稍后再试'
    }
  } finally {
    uploadingAvatar.value = false
  }
}

async function saveProfile() {
  if (savingProfile.value) return
  profileError.value = ''
  profileSuccess.value = ''
  const normalized = displayName.value.trim()
  if (!normalized) {
    profileError.value = '显示名称不能为空。'
    return
  }
  savingProfile.value = true
  try {
    const updated = await updateAccountProfile(normalized)
    authStore.setUser(updated)
    displayName.value = updated.display_name
    profileSuccess.value = '昵称已保存。'
  } catch (exception) {
    if (exception?.status !== 401) {
      profileError.value = exception?.message || '昵称保存失败，请稍后再试'
    }
  } finally {
    savingProfile.value = false
  }
}

async function savePassword() {
  if (savingPassword.value) return
  passwordError.value = ''
  passwordSuccess.value = ''
  if (!currentPassword.value) {
    passwordError.value = '请输入当前密码。'
    return
  }
  if (newPassword.value.length < 8) {
    passwordError.value = '新密码至少需要 8 个字符。'
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    passwordError.value = '两次输入的新密码不一致。'
    return
  }
  savingPassword.value = true
  try {
    await changeAccountPassword({
      current_password: currentPassword.value,
      new_password: newPassword.value
    })
    currentPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
    passwordSuccess.value = '密码已更新，其他设备已退出登录。'
  } catch (exception) {
    if (exception?.status !== 401) {
      passwordError.value = exception?.message || '密码修改失败，请稍后再试'
    }
  } finally {
    savingPassword.value = false
  }
}

async function loadMessages() {
  messagesLoading.value = true
  messagesError.value = ''
  try {
    const data = await listOwnGuestbookMessages({
      page: messagesPage.value,
      page_size: messagesPageSize
    })
    messages.value = data.items
    messagesTotal.value = data.total
  } catch (exception) {
    if (exception?.status !== 401) {
      messagesError.value = exception?.message || '留言加载失败，请稍后再试'
    }
  } finally {
    messagesLoading.value = false
  }
}

async function refreshMessages() {
  await loadMessages()
  if (messagesPage.value > messagesTotalPages.value) {
    messagesPage.value = messagesTotalPages.value
    await loadMessages()
  }
}

function goToMessagePage(nextPage) {
  if (nextPage < 1 || nextPage > messagesTotalPages.value) return
  messagesPage.value = nextPage
  editingId.value = null
  messageError.value = ''
  messageNotice.value = ''
  loadMessages()
}

function startEdit(message) {
  editingId.value = message.id
  editContent.value = message.content
  messageError.value = ''
  messageNotice.value = ''
}

function cancelEdit() {
  editingId.value = null
  editContent.value = ''
  messageError.value = ''
}

async function saveEdit(message) {
  if (savingMessage.value) return
  const normalized = editContent.value.trim()
  if (!normalized) {
    messageError.value = '留言内容不能为空。'
    return
  }
  savingMessage.value = true
  messageError.value = ''
  messageNotice.value = ''
  try {
    await updateOwnGuestbookMessage(message.id, normalized)
    editingId.value = null
    editContent.value = ''
    messageNotice.value = '留言已修改，会重新进入待审核。'
    await refreshMessages()
  } catch (exception) {
    if (exception?.status !== 401) {
      messageError.value = exception?.message || '留言修改失败，请稍后再试'
    }
  } finally {
    savingMessage.value = false
  }
}

async function removeMessage(message) {
  if (!window.confirm('确定删除这条留言吗？')) return
  savingMessage.value = true
  messageError.value = ''
  messageNotice.value = ''
  try {
    await deleteOwnGuestbookMessage(message.id)
    if (editingId.value === message.id) editingId.value = null
    messageNotice.value = '留言已删除。'
    await refreshMessages()
  } catch (exception) {
    if (exception?.status !== 401) {
      messageError.value = exception?.message || '留言删除失败，请稍后再试'
    }
  } finally {
    savingMessage.value = false
  }
}

onMounted(loadMessages)
</script>

<style scoped>
.settings-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.settings-inner {
  display: flex;
  flex-direction: column;
  gap: 20px;
  width: 100%;
  max-width: 1080px;
  margin: 0 auto;
}
.settings-head {
  color: #fff;
}
.settings-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.68);
  font-size: 11px;
  letter-spacing: 3px;
}
.settings-head h1 {
  margin: 0 0 10px;
  font-size: 34px;
}
.settings-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.82);
  font-size: 14px;
  line-height: 1.7;
}
.settings-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.12fr) minmax(0, 0.88fr);
  gap: 20px;
  align-items: start;
}
.settings-card {
  padding: 24px;
  border: 1px solid rgba(255, 255, 255, 0.65);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.58);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
  box-shadow: 0 16px 40px rgba(18, 38, 63, 0.13);
  color: #22344c;
}
.card-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}
.card-heading h2 {
  margin: 0;
  font-size: 20px;
}
.card-hint {
  margin: 6px 0 0;
  color: #6c84a0;
  font-size: 12px;
  line-height: 1.65;
}
.role-tag {
  flex-shrink: 0;
  padding: 3px 10px;
  border-radius: 999px;
  background: rgba(37, 99, 235, 0.1);
  color: #2563eb;
  font-size: 11px;
}
.avatar-editor {
  display: flex;
  align-items: center;
  gap: 18px;
  padding-bottom: 18px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.55);
}
.avatar-preview {
  width: 96px;
  height: 96px;
  flex: none;
  border: 3px solid rgba(255, 255, 255, 0.82);
  border-radius: 50%;
  object-fit: cover;
  box-shadow: 0 10px 26px rgba(18, 38, 63, 0.18);
}
.avatar-fallback {
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, rgba(191, 219, 254, 0.9), rgba(251, 207, 232, 0.9));
  color: #4f46e5;
  font-size: 34px;
  font-weight: 600;
}
.avatar-copy {
  min-width: 0;
}
.avatar-buttons {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.hidden-input {
  display: none;
}
.profile-form {
  margin-top: 18px;
}
.profile-form > label,
.field label {
  display: block;
  margin-bottom: 7px;
  color: #53677e;
  font-size: 12px;
  letter-spacing: 1px;
}
.inline-form {
  display: flex;
  gap: 8px;
}
.inline-form input,
.field input,
.own-message-editor textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 10px 12px;
  border: 1px solid rgba(255, 255, 255, 0.78);
  border-radius: 10px;
  outline: none;
  background: rgba(255, 255, 255, 0.55);
  color: #172b46;
  font: inherit;
  font-size: 14px;
}
.inline-form input {
  flex: 1;
  min-width: 0;
}
.inline-form input:focus,
.field input:focus,
.own-message-editor textarea:focus {
  border-color: #7db7ff;
  box-shadow: 0 0 0 3px rgba(125, 183, 255, 0.18);
}
.inline-form input:disabled,
.field input:disabled,
.own-message-editor textarea:disabled {
  opacity: 0.7;
}
.account-meta {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin: 20px 0 0;
  padding-top: 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.55);
}
.account-meta dt {
  color: #6c84a0;
  font-size: 11px;
}
.account-meta dd {
  margin: 4px 0 0;
  overflow-wrap: anywhere;
  color: #22344c;
  font-size: 12px;
}
.password-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.field {
  display: flex;
  flex-direction: column;
}
.password-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 4px;
}
.primary-button,
.secondary-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  border-radius: 10px;
  font: inherit;
  font-size: 13px;
  cursor: pointer;
  text-decoration: none;
}
.primary-button {
  padding: 10px 18px;
  border: none;
  background: #2563eb;
  color: #fff;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22);
}
.primary-button:hover:not(:disabled) {
  background: #1d4ed8;
}
.secondary-button {
  padding: 8px 14px;
  border: 1px solid rgba(255, 255, 255, 0.75);
  background: rgba(255, 255, 255, 0.55);
  color: #1e3450;
}
.secondary-button:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.85);
}
.primary-button:disabled,
.secondary-button:disabled {
  opacity: 0.55;
  cursor: wait;
}
.text-button {
  padding: 4px 6px;
  border: none;
  background: transparent;
  color: #2563eb;
  font: inherit;
  font-size: 12px;
  cursor: pointer;
}
.text-button:hover:not(:disabled) {
  text-decoration: underline;
}
.text-button.danger {
  color: #b91c1c;
}
.text-button:disabled {
  opacity: 0.5;
  cursor: wait;
}
.notice {
  margin: 8px 0 0;
  font-size: 12px;
  line-height: 1.6;
}
.notice.error {
  color: #b91c1c;
}
.notice.success {
  color: #15803d;
}
.message-head-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}
.section-count {
  color: #6c84a0;
  font-size: 12px;
}
.card-link {
  color: #2563eb;
  font-size: 12px;
  text-decoration: none;
}
.card-link:hover {
  text-decoration: underline;
}
.messages-state {
  margin: 0;
  padding: 16px 0 4px;
  color: #53677e;
  font-size: 14px;
  line-height: 1.8;
}
.messages-empty {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.messages-empty strong {
  color: #22344c;
  font-size: 16px;
}
.own-message-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 14px;
}
.own-message {
  padding: 14px 16px;
  border: 1px solid rgba(255, 255, 255, 0.75);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.36);
}
.own-message-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.own-message-head time {
  color: #6c84a0;
  font-size: 11px;
}
.status-badge {
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11px;
}
.status-badge.pending {
  background: rgba(250, 204, 21, 0.18);
  color: #a16207;
}
.status-badge.approved {
  background: rgba(34, 197, 94, 0.14);
  color: #15803d;
}
.own-message-content {
  margin: 10px 0 0;
  color: #22344c;
  font-size: 14px;
  line-height: 1.75;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.own-message-reply {
  margin-top: 12px;
  padding: 10px 12px;
  border-left: 3px solid #7db7ff;
  border-radius: 0 10px 10px 0;
  background: rgba(255, 255, 255, 0.5);
}
.own-reply-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: #2563eb;
  font-size: 11px;
  font-weight: 600;
}
.own-reply-head time {
  color: #6c84a0;
  font-weight: 400;
}
.own-message-reply p {
  margin: 6px 0 0;
  color: #35506e;
  font-size: 13px;
  line-height: 1.7;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.own-message-editor {
  margin-top: 12px;
}
.own-message-editor textarea {
  resize: vertical;
  line-height: 1.7;
}
.own-editor-actions,
.own-message-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 10px;
}
.own-message-actions {
  margin-top: 6px;
}
.settings-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  margin-top: 16px;
  color: #53677e;
  font-size: 12px;
}
.settings-pager button {
  padding: 7px 12px;
  border: 1px solid rgba(255, 255, 255, 0.75);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.5);
  color: #1e3450;
  font: inherit;
  cursor: pointer;
}
.settings-pager button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
@media (max-width: 900px) {
  .settings-page {
    padding: 20px;
  }
  .settings-grid {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 700px) {
  .settings-card {
    padding: 18px;
  }
  .avatar-editor {
    align-items: flex-start;
    flex-wrap: wrap;
  }
  .inline-form {
    flex-direction: column;
  }
  .account-meta {
    grid-template-columns: 1fr;
  }
  .card-heading {
    flex-wrap: wrap;
  }
}
</style>
