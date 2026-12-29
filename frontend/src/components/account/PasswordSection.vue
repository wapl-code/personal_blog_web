<template>
  <section v-tilt="5" class="acct-card liquid-glass password-card">
    <div class="acct-heading">
      <div>
        <h2>修改密码</h2>
        <p class="acct-hint">修改后当前设备保持登录，其他设备会退出。</p>
      </div>
      <button
        type="button"
        class="acct-text-button"
        :aria-pressed="visible"
        @click="visible = !visible"
      >
        {{ visible ? '隐藏密码' : '显示密码' }}
      </button>
    </div>

    <form class="password-form" @submit.prevent="savePassword">
      <div>
        <label class="acct-label" for="current-password">当前密码</label>
        <input
          id="current-password"
          v-model="currentPassword"
          class="acct-input"
          :type="inputType"
          autocomplete="current-password"
          :disabled="saving"
        />
      </div>
      <div>
        <label class="acct-label" for="new-password">新密码</label>
        <input
          id="new-password"
          v-model="newPassword"
          class="acct-input"
          :type="inputType"
          autocomplete="new-password"
          minlength="8"
          aria-describedby="new-password-hint"
          :disabled="saving"
        />
        <!-- 只提示长度是否达标，不评价密码强弱。 -->
        <div class="length-bar" aria-hidden="true">
          <span
            :class="{ 'is-enough': newPassword.length >= MIN_LENGTH }"
            :style="{ transform: `scaleX(${Math.min(newPassword.length / MIN_LENGTH, 1)})` }"
          ></span>
        </div>
        <p id="new-password-hint" class="acct-hint">至少 8 个字符。</p>
      </div>
      <div>
        <label class="acct-label" for="confirm-password">确认新密码</label>
        <input
          id="confirm-password"
          v-model="confirmPassword"
          class="acct-input"
          :type="inputType"
          autocomplete="new-password"
          minlength="8"
          :disabled="saving"
        />
      </div>
      <div class="password-actions">
        <ActionButton
          type="submit"
          label="更新密码"
          busy-label="更新中……"
          done-label="已更新"
          :busy="saving"
          :success="success"
        />
      </div>
    </form>
    <p v-if="error" class="acct-notice is-error" role="alert">{{ error }}</p>
    <div role="status">
      <p v-if="success" class="acct-notice is-success">{{ success }}</p>
    </div>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { changeAccountPassword } from '../../api/account.js'
import { errorMessage } from '../../api/http.js'
import ActionButton from '../community/ActionButton.vue'

const MIN_LENGTH = 8

const currentPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const visible = ref(false)
const saving = ref(false)
const error = ref('')
const success = ref('')
const inputType = computed(() => (visible.value ? 'text' : 'password'))

async function savePassword() {
  if (saving.value) return
  error.value = ''
  success.value = ''
  if (!currentPassword.value) {
    error.value = '请输入当前密码。'
    return
  }
  if (newPassword.value.length < MIN_LENGTH) {
    error.value = '新密码至少需要 8 个字符。'
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    error.value = '两次输入的新密码不一致。'
    return
  }
  saving.value = true
  try {
    await changeAccountPassword({
      current_password: currentPassword.value,
      new_password: newPassword.value
    })
    currentPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
    visible.value = false
    success.value = '密码已更新，其他设备已退出登录。'
  } catch (exception) {
    error.value = errorMessage(exception, '密码修改失败，请稍后再试')
  } finally {
    saving.value = false
  }
}
</script>

<style src="./account.css"></style>
<style scoped>
.password-form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.length-bar {
  height: 4px;
  margin: 8px 4px 0;
  overflow: hidden;
  border-radius: 4px;
  background: rgba(18, 38, 63, 0.14);
}
.length-bar span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: #d97706;
  transform-origin: left;
  transition:
    transform 0.35s var(--ease-out),
    background 0.35s ease;
}
.length-bar span.is-enough {
  background: #059669;
}
.password-actions {
  display: flex;
  justify-content: flex-end;
}
@media (max-width: 700px) {
  .password-actions :deep(.action-button) {
    width: 100%;
  }
}
@media (prefers-reduced-motion: reduce) {
  .length-bar span {
    transition: none;
  }
}
</style>
