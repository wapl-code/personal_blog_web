<template>
  <section class="card acct-section" aria-labelledby="acct-password-title">
    <header class="acct-head">
      <h2 id="acct-password-title">密码</h2>
      <p>修改后当前设备保持登录，其他设备会退出。</p>
    </header>

    <form class="acct-form" @submit.prevent="savePassword">
      <div class="field">
        <label class="field-label" for="current-password">当前密码</label>
        <input
          id="current-password"
          v-model="currentPassword"
          class="input"
          :type="inputType"
          autocomplete="current-password"
          :aria-invalid="invalidField === 'current'"
          :disabled="saving"
        />
      </div>
      <div class="field">
        <label class="field-label" for="new-password">新密码</label>
        <input
          id="new-password"
          v-model="newPassword"
          class="input"
          :type="inputType"
          autocomplete="new-password"
          minlength="8"
          aria-describedby="new-password-hint"
          :aria-invalid="invalidField === 'new'"
          :disabled="saving"
        />
        <!-- 只提示长度是否达标，不评价密码强弱。 -->
        <p id="new-password-hint" class="field-hint length-hint" :class="{ 'is-enough': longEnough }">
          至少 8 个字符
          <AppIcon v-if="longEnough" name="check" :size="16" />
        </p>
      </div>
      <div class="field">
        <label class="field-label" for="confirm-password">确认新密码</label>
        <input
          id="confirm-password"
          v-model="confirmPassword"
          class="input"
          :type="inputType"
          autocomplete="new-password"
          minlength="8"
          :aria-invalid="invalidField === 'confirm'"
          :disabled="saving"
        />
      </div>
      <div class="acct-actions">
        <ActionButton
          type="submit"
          label="更新密码"
          busy-label="更新中…"
          done-label="已更新"
          :busy="saving"
          :success="success"
        />
        <button
          type="button"
          class="btn btn-ghost"
          :aria-pressed="visible"
          @click="visible = !visible"
        >
          <AppIcon :name="visible ? 'eye-off' : 'eye'" />
          {{ visible ? '隐藏密码' : '显示密码' }}
        </button>
        <p v-if="error" class="acct-message is-error" role="alert">{{ error }}</p>
        <div role="status">
          <p v-if="success" class="acct-message is-success">{{ success }}</p>
        </div>
      </div>
    </form>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { changeAccountPassword } from '../../api/account.js'
import { errorMessage } from '../../api/http.js'
import ActionButton from '../ui/ActionButton.vue'
import AppIcon from '../ui/AppIcon.vue'

const MIN_LENGTH = 8

const currentPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const visible = ref(false)
const saving = ref(false)
const error = ref('')
// 出错的输入框，只用来标红。
const invalidField = ref('')
const success = ref('')
const inputType = computed(() => (visible.value ? 'text' : 'password'))
const longEnough = computed(() => newPassword.value.length >= MIN_LENGTH)

function reject(field, message) {
  invalidField.value = field
  error.value = message
}

async function savePassword() {
  if (saving.value) return
  error.value = ''
  invalidField.value = ''
  success.value = ''
  if (!currentPassword.value) {
    reject('current', '请输入当前密码。')
    return
  }
  if (!longEnough.value) {
    reject('new', '新密码至少需要 8 个字符。')
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    reject('confirm', '两次输入的新密码不一致。')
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
.length-hint {
  display: flex;
  align-items: center;
  gap: var(--sp-1);
}
.length-hint.is-enough {
  color: var(--success);
}
</style>
