<template>
  <section class="card acct-section" aria-labelledby="acct-profile-title">
    <header class="acct-head">
      <h2 id="acct-profile-title">资料</h2>
      <p>显示在侧栏和留言板。</p>
    </header>

    <div class="acct-form">
      <div class="avatar-row">
        <InitialAvatar
          class="avatar-preview"
          :class="{ 'is-busy': uploading }"
          :name="user?.display_name || user?.email || ''"
          :src="user?.avatar_url || ''"
          :alt="`${user?.display_name || '当前账号'}的头像`"
        />
        <div class="avatar-side">
          <div class="acct-actions">
            <button
              type="button"
              class="btn btn-secondary"
              :disabled="uploading"
              @click="fileInput?.click()"
            >
              {{ uploading ? '处理中…' : user?.avatar_url ? '更换头像' : '上传头像' }}
            </button>
            <button
              v-if="user?.avatar_url"
              type="button"
              class="btn btn-ghost"
              :disabled="uploading"
              @click="removeAvatar"
            >
              移除
            </button>
          </div>
          <p class="field-hint">JPG、PNG、WebP 或 GIF，不超过 8 MB。</p>
          <p v-if="avatarError" class="acct-message is-error" role="alert">{{ avatarError }}</p>
          <div role="status">
            <p v-if="avatarSuccess" class="acct-message is-success">{{ avatarSuccess }}</p>
          </div>
        </div>
        <input
          ref="fileInput"
          class="hidden-input"
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif"
          aria-label="选择头像图片"
          @change="handleFile"
        />
      </div>

      <form class="acct-form" @submit.prevent="saveProfile">
        <div class="field">
          <label class="field-label" for="account-display-name">显示名称</label>
          <input
            id="account-display-name"
            v-model="displayName"
            class="input"
            type="text"
            maxlength="50"
            autocomplete="nickname"
            aria-describedby="account-display-name-hint"
            :aria-invalid="Boolean(profileError)"
            :disabled="saving"
          />
          <p id="account-display-name-hint" class="field-hint">最多 50 个字符。</p>
        </div>
        <div class="acct-actions">
          <ActionButton
            type="submit"
            label="保存名称"
            busy-label="保存中…"
            done-label="已保存"
            :busy="saving"
            :success="profileSuccess"
          />
          <p v-if="profileError" class="acct-message is-error" role="alert">{{ profileError }}</p>
          <div role="status">
            <p v-if="profileSuccess" class="acct-message is-success">{{ profileSuccess }}</p>
          </div>
        </div>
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
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import {
  removeAccountAvatar,
  updateAccountProfile,
  uploadAccountAvatar
} from '../../api/account.js'
import { errorMessage } from '../../api/http.js'
import { useAuthStore } from '../../stores/auth.js'
import { formatDate } from '../../utils/date.js'
import ActionButton from '../ui/ActionButton.vue'
import InitialAvatar from '../ui/InitialAvatar.vue'

const MAX_AVATAR_BYTES = 8 * 1024 * 1024
const AVATAR_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp', 'image/gif'])

const authStore = useAuthStore()
const user = computed(() => authStore.user)
const isAdmin = computed(() => authStore.isAdmin)
const joinedAt = computed(() => formatDate(user.value?.created_at))

const fileInput = ref(null)
const uploading = ref(false)
const avatarError = ref('')
const avatarSuccess = ref('')
const displayName = ref(authStore.user?.display_name || '')
const saving = ref(false)
const profileError = ref('')
const profileSuccess = ref('')

watch(
  () => authStore.user?.display_name,
  (name) => {
    if (typeof name === 'string') displayName.value = name
  }
)

async function changeAvatar(request, message, fallback) {
  uploading.value = true
  avatarError.value = ''
  avatarSuccess.value = ''
  try {
    authStore.setUser(await request())
    avatarSuccess.value = message
  } catch (exception) {
    avatarError.value = errorMessage(exception, fallback)
  } finally {
    uploading.value = false
  }
}

async function handleFile(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  avatarSuccess.value = ''
  if (!AVATAR_TYPES.has(file.type)) {
    avatarError.value = '只支持 JPG、PNG、WebP、GIF 图片。'
    return
  }
  if (file.size > MAX_AVATAR_BYTES) {
    avatarError.value = '头像不能超过 8 MB。'
    return
  }
  await changeAvatar(
    () => uploadAccountAvatar(file),
    '头像已更新。',
    '头像上传失败，请稍后再试'
  )
}

async function removeAvatar() {
  if (!window.confirm('确定移除当前头像吗？')) return
  await changeAvatar(removeAccountAvatar, '头像已移除。', '头像移除失败，请稍后再试')
}

async function saveProfile() {
  if (saving.value) return
  profileError.value = ''
  profileSuccess.value = ''
  const normalized = displayName.value.trim()
  if (!normalized) {
    profileError.value = '显示名称不能为空。'
    return
  }
  saving.value = true
  try {
    const updated = await updateAccountProfile(normalized)
    authStore.setUser(updated)
    displayName.value = updated.display_name
    profileSuccess.value = '名称已保存。'
  } catch (exception) {
    profileError.value = errorMessage(exception, '名称保存失败，请稍后再试')
  } finally {
    saving.value = false
  }
}
</script>

<style src="./account.css"></style>
<style scoped>
.avatar-row {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-5);
}
.avatar-preview {
  --avatar-size: 80px;
  transition: opacity var(--dur-1) ease;
}
.avatar-preview.is-busy {
  opacity: 0.5;
}
.avatar-side {
  display: grid;
  gap: var(--sp-2);
  min-width: 0;
}
.hidden-input {
  display: none;
}
.account-meta {
  margin: 0;
}
.account-meta > div {
  display: flex;
  gap: var(--sp-4);
  padding: var(--sp-3) 0;
  border-top: 1px solid var(--line);
  font-size: var(--fs-sm);
}
.account-meta > div:last-child {
  padding-bottom: 0;
}
.account-meta dt {
  flex: none;
  width: 72px;
  color: var(--text-3);
}
.account-meta dd {
  min-width: 0;
  margin: 0;
  color: var(--text-2);
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}
@media (max-width: 700px) {
  .avatar-row {
    gap: var(--sp-4);
  }
}
@media (prefers-reduced-motion: reduce) {
  .avatar-preview {
    transition: none;
  }
}
</style>
