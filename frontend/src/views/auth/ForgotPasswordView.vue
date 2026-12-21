<template>
  <div>
    <h1 class="auth-title">找回暗号</h1>
    <p class="auth-subtitle">用注册邮箱收一个验证码，再换一个新密码。</p>

    <form class="auth-form" novalidate @submit.prevent="submit">
      <div class="auth-field">
        <label for="forgot-email">邮箱</label>
        <input
          id="forgot-email"
          v-model.trim="email"
          class="auth-input"
          type="email"
          autocomplete="email"
          placeholder="you@example.com"
          :disabled="loading"
        />
      </div>

      <div class="auth-field">
        <label for="forgot-code">邮箱验证码</label>
        <div class="auth-code-row">
          <input
            id="forgot-code"
            v-model.trim="code"
            class="auth-input"
            inputmode="numeric"
            maxlength="6"
            autocomplete="one-time-code"
            placeholder="6 位验证码"
            :disabled="loading"
          />
          <button
            type="button"
            class="auth-code-button"
            :disabled="sending || countdown > 0 || loading"
            @click="sendCode"
          >
            {{ codeButtonText }}
          </button>
        </div>
        <p v-if="sent" class="auth-hint">
          如果这个邮箱已经注册，验证码会发送到你的收件箱。
        </p>
      </div>

      <div class="auth-field">
        <label for="forgot-password">新密码</label>
        <input
          id="forgot-password"
          v-model="password"
          class="auth-input"
          type="password"
          maxlength="128"
          autocomplete="new-password"
          placeholder="至少 8 位"
          :disabled="loading"
        />
        <p class="auth-hint">重设后，这个账号其他设备上的登录会失效。</p>
      </div>

      <div class="auth-field">
        <label for="forgot-confirm">再说一遍新密码</label>
        <input
          id="forgot-confirm"
          v-model="confirmPassword"
          class="auth-input"
          type="password"
          maxlength="128"
          autocomplete="new-password"
          placeholder="确认一下，免得手滑"
          :disabled="loading"
        />
      </div>

      <p v-if="displayError" class="auth-error" role="alert">{{ displayError }}</p>

      <button class="auth-submit" type="submit" :disabled="loading">
        {{ loading ? '重设中……' : '重设密码' }}
      </button>
    </form>

    <div class="auth-links">
      <RouterLink class="auth-text-link" :to="{ name: 'login', query: redirectQuery }">
        想起来了？回登录
      </RouterLink>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useEmailCode } from '../../composables/useEmailCode.js'
import { useAuthStore } from '../../stores/auth.js'
import {
  MAX_PASSWORD_LENGTH,
  MIN_PASSWORD_LENGTH,
  isEmailCode,
  isValidEmail
} from '../../utils/validation.js'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const email = ref('')
const code = ref('')
const password = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const formError = ref('')

const {
  sending,
  sent,
  countdown,
  error: codeError,
  send
} = useEmailCode((value) => authStore.sendPasswordResetCode(value))

const redirectQuery = computed(() => {
  const redirect = route.query.redirect
  return typeof redirect === 'string' ? { redirect } : {}
})
const codeButtonText = computed(() => {
  if (sending.value) return '发送中…'
  if (countdown.value > 0) return `${countdown.value}s 后重发`
  return sent.value ? '重新发送' : '获取验证码'
})
const displayError = computed(() => formError.value || codeError.value)

function validateEmail() {
  if (!isValidEmail(email.value)) {
    formError.value = '请输入有效的邮箱地址。'
    return false
  }
  return true
}

async function sendCode() {
  if (sending.value || countdown.value > 0) return
  formError.value = ''
  codeError.value = ''
  if (!validateEmail()) return
  await send(email.value)
}

async function submit() {
  if (loading.value) return
  formError.value = ''
  codeError.value = ''
  if (!validateEmail()) return
  if (!isEmailCode(code.value)) {
    formError.value = '请输入 6 位邮箱验证码。'
    return
  }
  if (password.value.length < MIN_PASSWORD_LENGTH) {
    formError.value = `密码至少需要 ${MIN_PASSWORD_LENGTH} 位。`
    return
  }
  if (password.value.length > MAX_PASSWORD_LENGTH) {
    formError.value = `密码不能超过 ${MAX_PASSWORD_LENGTH} 位。`
    return
  }
  if (password.value !== confirmPassword.value) {
    formError.value = '两次密码不一样，手滑了吧？'
    return
  }

  loading.value = true
  try {
    await authStore.resetPassword({
      email: email.value,
      code: code.value,
      new_password: password.value
    })
    const query = { reset: 'success' }
    if (typeof route.query.redirect === 'string') {
      query.redirect = route.query.redirect
    }
    await router.replace({ name: 'login', query })
  } catch (error) {
    formError.value = error?.message || '密码重设失败，请稍后再试'
  } finally {
    loading.value = false
  }
}
</script>
