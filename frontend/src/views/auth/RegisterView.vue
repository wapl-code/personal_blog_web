<template>
  <div v-if="closed">
    <h1 class="auth-title">暂时不开放注册</h1>
    <p class="auth-lead">站长目前关闭了新账号注册，已有账号仍可以正常登录。</p>
    <RouterLink class="btn btn-primary auth-back" :to="{ name: 'login', query: redirectQuery }">
      去登录
    </RouterLink>
    <div v-if="siteStore.canRead('any')" class="auth-links">
      <RouterLink class="text-link" to="/">先随便看看</RouterLink>
    </div>
  </div>
  <div v-else>
    <h1 class="auth-title">登记一个小站账号</h1>
    <p class="auth-lead">登记后就能看到全部文章、照片和音乐，只需要一个邮箱。</p>

    <form class="auth-form" novalidate @submit.prevent="submit">
      <div class="field">
        <label class="field-label" for="register-email">邮箱</label>
        <input
          id="register-email"
          v-model.trim="email"
          class="input"
          type="email"
          autocomplete="email"
          placeholder="you@example.com"
          :disabled="loading"
        />
      </div>

      <div class="field">
        <label class="field-label" for="register-code">邮箱验证码</label>
        <div class="auth-code-row">
          <input
            id="register-code"
            v-model.trim="code"
            class="input"
            inputmode="numeric"
            maxlength="6"
            autocomplete="one-time-code"
            placeholder="6 位验证码"
            :disabled="loading"
          />
          <button
            type="button"
            class="btn btn-secondary"
            :disabled="sending || countdown > 0 || loading"
            @click="sendCode"
          >
            {{ codeButtonText }}
          </button>
        </div>
        <p v-if="sent" class="field-hint">验证码已发送。没收到的话，看看垃圾邮件箱。</p>
      </div>

      <div class="field">
        <label class="field-label" for="register-name">昵称（可选）</label>
        <input
          id="register-name"
          v-model.trim="displayName"
          class="input"
          maxlength="50"
          autocomplete="nickname"
          placeholder="不填就用邮箱前缀"
          :disabled="loading"
        />
      </div>

      <div class="field">
        <label class="field-label" for="register-password">密码</label>
        <input
          id="register-password"
          v-model="password"
          class="input"
          type="password"
          maxlength="128"
          autocomplete="new-password"
          placeholder="至少 8 位"
          :disabled="loading"
        />
        <p class="field-hint">密码至少 8 位，建议使用一句只有你记得的暗号。</p>
      </div>

      <div class="field">
        <label class="field-label" for="register-confirm">再说一遍密码</label>
        <input
          id="register-confirm"
          v-model="confirmPassword"
          class="input"
          type="password"
          maxlength="128"
          autocomplete="new-password"
          placeholder="确认一下，免得手滑"
          :disabled="loading"
        />
      </div>

      <p v-if="displayError" class="notice is-error" role="alert">{{ displayError }}</p>

      <button class="btn btn-primary auth-submit" type="submit" :disabled="loading">
        {{ loading ? '登记中……' : '留下名字，翻开日志' }}
      </button>
    </form>

    <div class="auth-links">
      <RouterLink class="text-link" :to="{ name: 'login', query: redirectQuery }">
        已经登记过了？回登录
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
import {
  MAX_PASSWORD_LENGTH,
  MIN_PASSWORD_LENGTH,
  isEmailCode,
  isValidEmail
} from '../../utils/validation.js'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const siteStore = useSiteStore()

const email = ref('')
const code = ref('')
const displayName = ref('')
const password = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const formError = ref('')
const closedByServer = ref(false)
const closed = computed(
  () => closedByServer.value || !siteStore.publicInfo.registration_enabled
)

// 页面打开后注册才被关闭时，以服务器的答复为准。
function checkClosed(error) {
  if (error?.code === 'REGISTRATION_CLOSED') closedByServer.value = true
  throw error
}

const {
  sending,
  sent,
  countdown,
  error: codeError,
  buttonText: codeButtonText,
  send
} = useEmailCode(
  (value) => authStore.sendRegisterCode(value).catch(checkClosed),
  { email }
)

const redirectQuery = computed(() => {
  const redirect = route.query.redirect
  return typeof redirect === 'string' ? { redirect } : {}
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

  const payload = { email: email.value, code: code.value, password: password.value }
  if (displayName.value) payload.display_name = displayName.value

  loading.value = true
  try {
    await authStore.register(payload).catch(checkClosed)
    await router.replace(safeRedirect(route.query.redirect) || '/')
  } catch (error) {
    formError.value = error?.message || '注册失败，请稍后再试'
  } finally {
    loading.value = false
  }
}
</script>
