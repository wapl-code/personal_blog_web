<template>
  <section v-tilt="5" class="acct-card liquid-glass">
    <div class="acct-heading">
      <div>
        <h2>个人资料</h2>
        <p class="acct-hint">这些信息会用在侧栏和留言板。</p>
      </div>
      <span class="role-tag" :class="{ 'is-admin': isAdmin }">
        {{ isAdmin ? '管理员' : '成员' }}
      </span>
    </div>

    <div class="avatar-editor">
      <div class="avatar-ring" :class="{ 'is-busy': uploading }">
        <InitialAvatar
          class="avatar-preview"
          :name="user?.display_name || user?.email || ''"
          :src="user?.avatar_url || ''"
          :alt="`${user?.display_name || '当前账号'}的头像`"
        />
      </div>
      <div class="avatar-copy">
        <div class="avatar-buttons">
          <button
            type="button"
            class="acct-secondary"
            :disabled="uploading"
            @click="fileInput?.click()"
          >
            {{ uploading ? '处理中……' : user?.avatar_url ? '更换头像' : '上传头像' }}
          </button>
          <button
            v-if="user?.avatar_url"
            type="button"
            class="acct-text-button"
            :disabled="uploading"
            @click="removeAvatar"
          >
            移除头像
          </button>
        </div>
        <input
          ref="fileInput"
          class="hidden-input"
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif"
          aria-label="选择头像图片"
          @change="handleFile"
        />
        <p class="acct-hint">支持 JPG、PNG、WebP、GIF，大小不超过 8 MB。</p>
      </div>
    </div>
    <p v-if="avatarError" class="acct-notice is-error" role="alert">{{ avatarError }}</p>
    <div role="status">
      <p v-if="avatarSuccess" class="acct-notice is-success">{{ avatarSuccess }}</p>
    </div>

    <form class="profile-form" @submit.prevent="saveProfile">
      <label class="acct-label" for="account-display-name">显示名称</label>
      <div class="inline-form">
        <input
          id="account-display-name"
          v-model="displayName"
          class="acct-input"
          type="text"
          maxlength="50"
          autocomplete="nickname"
          aria-describedby="account-display-name-hint"
          :disabled="saving"
        />
        <ActionButton
          type="submit"
          label="保存昵称"
          busy-label="保存中……"
          done-label="已保存"
          :busy="saving"
          :success="profileSuccess"
        />
      </div>
      <p id="account-display-name-hint" class="acct-hint">
        显示在侧栏、留言板等位置，最多 50 个字符。
      </p>
      <p v-if="profileError" class="acct-notice is-error" role="alert">{{ profileError }}</p>
      <div role="status">
        <p v-if="profileSuccess" class="acct-notice is-success">{{ profileSuccess }}</p>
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
import ActionButton from '../community/ActionButton.vue'
import InitialAvatar from '../community/InitialAvatar.vue'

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
    profileSuccess.value = '昵称已保存。'
  } catch (exception) {
    profileError.value = errorMessage(exception, '昵称保存失败，请稍后再试')
  } finally {
    saving.value = false
  }
}
</script>

<style src="./account.css"></style>
<style scoped>
.role-tag {
  flex-shrink: 0;
  padding: 4px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.7);
  color: var(--glass-link);
  font-size: 12px;
}
.role-tag.is-admin {
  background: linear-gradient(120deg, #4338ca, #9333ea);
  color: #fff;
}
.avatar-editor {
  display: flex;
  align-items: center;
  gap: 22px;
}
/* 头像外圈的极光环，上传时转动。 */
.avatar-ring {
  position: relative;
  display: grid;
  width: 108px;
  height: 108px;
  flex: none;
  place-items: center;
}
.avatar-ring::before {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: conic-gradient(#38bdf8, #818cf8, #e879f9, #fbbf24, #38bdf8);
  box-shadow: 0 12px 30px rgba(67, 56, 202, 0.3);
  content: '';
  transition: rotate 1.2s var(--ease-out);
}
.avatar-ring:hover::before {
  rotate: 140deg;
}
.avatar-ring.is-busy::before {
  animation: ring-spin 1s linear infinite;
}
@keyframes ring-spin {
  to {
    rotate: 360deg;
  }
}
.avatar-preview {
  --avatar-size: 98px;
  position: relative;
  border-width: 3px;
  box-shadow: none;
}
.avatar-copy {
  min-width: 0;
}
.avatar-buttons {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.hidden-input {
  display: none;
}
.profile-form {
  margin-top: 24px;
}
.inline-form {
  display: flex;
  align-items: center;
  gap: 10px;
}
.inline-form .acct-input {
  flex: 1;
  min-width: 0;
}
.account-meta {
  display: grid;
  grid-template-columns: 1.5fr 1fr 1fr;
  gap: 12px;
  margin: 22px 0 0;
  padding: 14px 18px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.34);
}
.account-meta dt {
  color: var(--glass-muted);
  font-size: 12px;
}
.account-meta dd {
  margin: 3px 0 0;
  overflow-wrap: anywhere;
  color: #12263f;
  font-size: 13px;
  font-weight: 500;
}
@media (max-width: 700px) {
  .avatar-editor {
    gap: 16px;
  }
  .avatar-ring {
    width: 84px;
    height: 84px;
  }
  .avatar-preview {
    --avatar-size: 76px;
  }
  .inline-form {
    flex-direction: column;
    align-items: stretch;
  }
  .inline-form .acct-input {
    flex: none;
  }
  .account-meta {
    grid-template-columns: 1fr;
  }
}
@media (prefers-reduced-motion: reduce) {
  .avatar-ring::before {
    transition: none;
  }
  .avatar-ring:hover::before {
    rotate: none;
  }
  .avatar-ring.is-busy::before {
    animation-duration: 3s;
  }
}
</style>
