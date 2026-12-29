<template>
  <div>
    <h1 class="auth-title">进入 {{ siteStore.siteTitle }}</h1>
    <p v-if="siteStore.publicInfo.login_intro" class="auth-intro">
      {{ siteStore.publicInfo.login_intro }}
    </p>
    <p v-else class="auth-subtitle">{{ subtitle }}</p>

    <div class="auth-tabs" role="group" aria-label="登录方式">
      <button
        type="button"
        class="auth-tab"
        :class="{ active: mode === 'code' }"
        :aria-pressed="mode === 'code'"
        @click="changeMode('code')"
      >
        验证码登录
      </button>
      <button
        type="button"
        class="auth-tab"
        :class="{ active: mode === 'password' }"
        :aria-pressed="mode === 'password'"
        @click="changeMode('password')"
      >
        密码登录
      </button>
    </div>

    <p v-if="resetSuccess" class="auth-notice auth-notice-success" role="status">
      密码已重设，请使用新密码或验证码登录。
    </p>
    <p v-else-if="hint" class="auth-notice auth-notice-info" role="status">
      {{ hint }}
    </p>

    <form class="auth-form" novalidate @submit.prevent="submit">
      <div class="auth-field">
        <label for="login-email">邮箱</label>
        <input
          id="login-email"
          v-model.trim="email"
          class="auth-input"
          type="email"
          autocomplete="email"
          placeholder="you@example.com"
          :disabled="loading"
        />
      </div>

      <div v-if="mode === 'code'" class="auth-field">
        <label for="login-code">邮箱验证码</label>
        <div class="auth-code-row">
          <input
            id="login-code"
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

      <div v-else class="auth-field">
        <label for="login-password">密码</label>
        <input
          id="login-password"
          v-model="password"
          class="auth-input"
          type="password"
          autocomplete="current-password"
          placeholder="你的密码"
          :disabled="loading"
        />
      </div>

      <p v-if="displayError" class="auth-error" role="alert">{{ displayError }}</p>

      <button class="auth-submit" type="submit" :disabled="loading">
        {{ loading ? '开门中……' : '翻开日志' }}
      </button>
    </form>

    <RouterLink
      v-if="siteStore.publicInfo.registration_enabled"
      class="auth-secondary"
      :to="{ name: 'register', query: redirectQuery }"
    >
      第一次来？用邮箱注册
    </RouterLink>
    <p v-else class="auth-closed">目前不开放注册，已有账号可以直接登录。</p>

    <div class="auth-links">
      <RouterLink v-if="siteStore.canRead('any')" class="auth-text-link" to="/">
        先随便看看
      </RouterLink>
      <RouterLink
        class="auth-text-link"
        :to="{ name: 'forgot-password', query: redirectQuery }"
      >
        忘记密码？
      </RouterLink>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useEmailCode } from '../../composables/useEmailCode.js'
import { useAuthStore } from '../../stores/auth.js'
import { useSiteStore } from '../../stores/site.js'
import { safeRedirect } from '../../utils/redirect.js'
import { isEmailCode, isValidEmail } from '../../utils/validation.js'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const siteStore = useSiteStore()

const mode = ref('code')
const email = ref('')
const code = ref('')
const password = ref('')
const loading = ref(false)
const formError = ref('')

const {
  sending,
  sent,
  countdown,
  error: codeError,
  buttonText: codeButtonText,
  send
} = useEmailCode((value) => authStore.sendLoginCode(value), { email })

const resetSuccess = computed(() => route.query.reset === 'success')
const redirectQuery = computed(() => {
  const redirect = route.query.redirect
  return typeof redirect === 'string' ? { redirect } : {}
})
const subtitle = computed(() => {
  const name = siteStore.publicInfo.display_name
  return name ? `${name} 的文章、项目和日常，都写在这里。` : '在星空下翻开这本日志。'
})
// 只说明需要登录，不透露目标内容是否存在。
const hint = computed(() => {
  if (authStore.expired) return '登录已过期，请重新登录。'
  if (!/^\/(posts|projects)\/[^/]/.test(safeRedirect(route.query.redirect) || '')) {
    return ''
  }
  return siteStore.publicInfo.registration_enabled
    ? '这篇内容需要登录后查看，注册只需要一个邮箱。'
    : '这篇内容需要登录后查看。'
})
const displayError = computed(() => formError.value || codeError.value)

function changeMode(nextMode) {
  if (nextMode === mode.value || loading.value) return
  mode.value = nextMode
  formError.value = ''
  codeError.value = ''
  code.value = ''
  password.value = ''
}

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

  let action
  if (mode.value === 'code') {
    if (!isEmailCode(code.value)) {
      formError.value = '请输入 6 位邮箱验证码。'
      return
    }
    action = () => authStore.loginWithCode(email.value, code.value)
  } else {
    if (!password.value) {
      formError.value = '请输入密码。'
      return
    }
    action = () => authStore.loginWithPassword(email.value, password.value)
  }

  loading.value = true
  try {
    await action()
    await router.replace(safeRedirect(route.query.redirect) || '/')
  } catch (error) {
    formError.value = error?.message || '登录失败，请稍后再试'
  } finally {
    loading.value = false
  }
}
</script>
