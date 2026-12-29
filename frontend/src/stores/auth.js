import { watch } from 'vue'
import { defineStore } from 'pinia'
import { authApi } from '../api/auth.js'
import { ApiError } from '../api/http.js'
import { announceSessionChange } from '../router/sessionSignal.js'
import { useMusicStore } from './music.js'
import { useSiteStore } from './site.js'

const RETRY_DELAYS = [800, 2000]
const REQUEST_TIMEOUT = 10000

let initializationPromise = null
// 登录状态每变化一次就加一，用来丢弃变化之前发出的查询结果。
let sessionEpoch = 0

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

function fetchCurrentUser() {
  let timer
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(
      () => reject(new ApiError(0, 'TIMEOUT', '服务器响应超时，请稍后再试')),
      REQUEST_TIMEOUT
    )
  })
  return Promise.race([authApi.me(), timeout]).finally(() => clearTimeout(timer))
}

/** 只有 401 表示未登录；断网和 5xx 重试后仍失败则抛出。 */
async function restoreUser() {
  for (let attempt = 0; ; attempt += 1) {
    try {
      return await fetchCurrentUser()
    } catch (error) {
      if (error?.status === 401) return null
      if (attempt >= RETRY_DELAYS.length || error?.code === 'TIMEOUT') throw error
      await wait(RETRY_DELAYS[attempt])
    }
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    initialized: false,
    initializing: false,
    // 无法确认登录状态时的提示，此时 initialized 保持 false。
    initError: '',
    // 会话在使用中失效，登录页据此说明原因。
    expired: false
  }),
  getters: {
    isAuthenticated: (state) => Boolean(state.user),
    isAdmin: (state) => state.user?.role === 'admin'
  },
  actions: {
    async ensureInitialized() {
      if (this.initialized) return
      if (!initializationPromise) {
        const epoch = sessionEpoch
        this.initializing = true
        initializationPromise = restoreUser()
          .then((user) => {
            if (epoch !== sessionEpoch) return
            this.user = user
            this.initialized = true
            this.initError = ''
          })
          .catch((error) => {
            if (epoch !== sessionEpoch) return
            console.warn('恢复登录状态失败', error)
            this.initError =
              (error instanceof ApiError && error.message) ||
              '无法连接服务器，请稍后再试'
          })
          .finally(() => {
            this.initializing = false
            initializationPromise = null
          })
      }
      await initializationPromise
    },
    /** 等到登录状态确定为止，期间由启动页显示错误和重试。 */
    whenInitialized() {
      if (this.initialized) return Promise.resolve()
      return new Promise((resolve) => {
        const stop = watch(
          () => this.initialized,
          (initialized) => {
            if (!initialized) return
            stop()
            resolve()
          },
          { flush: 'sync' }
        )
      })
    },
    clearSession() {
      const hadUser = this.isAuthenticated
      sessionEpoch += 1
      this.user = null
      this.initialized = true
      this.initError = ''
      this.expired = false
      useMusicStore().reset()
      useSiteStore().reset()
      if (hadUser) announceSessionChange()
    },
    expireSession() {
      this.clearSession()
      this.expired = true
    },
    beginSession(user, { announce = true } = {}) {
      sessionEpoch += 1
      this.user = user
      this.initialized = true
      this.initError = ''
      this.expired = false
      // 未登录时读到的站点设置不含关于和联系方式，登录后需要重新读取。
      useSiteStore().reset({ keepPublic: true })
      if (announce) announceSessionChange()
    },
    /** 更新当前账号的资料，不代表登录状态变化。 */
    setUser(user) {
      this.user = user
      this.initialized = true
    },
    /**
     * 向服务器核对登录状态，返回 signed-in、signed-out、switched、
     * unchanged 或 unknown（请求失败，保持现状）。
     */
    async revalidate() {
      const epoch = sessionEpoch
      let user = null
      try {
        user = await fetchCurrentUser()
      } catch (error) {
        if (error?.status !== 401) return 'unknown'
      }
      if (epoch !== sessionEpoch) return 'unchanged'
      if (!user) {
        if (!this.isAuthenticated) return 'unchanged'
        this.clearSession()
        return 'signed-out'
      }
      if (!this.isAuthenticated) {
        this.beginSession(user, { announce: false })
        return 'signed-in'
      }
      if (this.user.id !== user.id) return 'switched'
      this.user = user
      return 'unchanged'
    },
    async loginWithCode(email, code) {
      this.beginSession(await authApi.loginWithCode({ email, code }))
      return this.user
    },
    async loginWithPassword(email, password) {
      this.beginSession(await authApi.loginWithPassword({ email, password }))
      return this.user
    },
    async register(payload) {
      this.beginSession(await authApi.register(payload))
      return this.user
    },
    async logout() {
      try {
        await authApi.logout()
      } catch (error) {
        if (error?.status !== 401) throw error
      }
      this.clearSession()
    },
    sendLoginCode(email) {
      return authApi.sendLoginCode(email)
    },
    sendRegisterCode(email) {
      return authApi.sendRegisterCode(email)
    },
    sendPasswordResetCode(email) {
      return authApi.sendPasswordResetCode(email)
    },
    resetPassword(payload) {
      return authApi.resetPassword(payload)
    }
  }
})
