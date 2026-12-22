import { defineStore } from 'pinia'
import { authApi } from '../api/auth.js'
import { useMusicStore } from './music.js'

let initializationPromise = null

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    initialized: false
  }),
  getters: {
    isAuthenticated: (state) => Boolean(state.user),
    isAdmin: (state) => state.user?.role === 'admin'
  },
  actions: {
    async ensureInitialized() {
      if (this.initialized) return
      if (!initializationPromise) {
        initializationPromise = authApi
          .me()
          .then((user) => {
            this.user = user
          })
          .catch((error) => {
            if (error?.status !== 401) {
              console.warn('恢复登录状态失败', error)
            }
            this.user = null
          })
          .finally(() => {
            this.initialized = true
            initializationPromise = null
          })
      }
      await initializationPromise
    },
    clearSession() {
      this.user = null
      this.initialized = true
    },
    setUser(user) {
      this.user = user
      this.initialized = true
    },
    async loginWithCode(email, code) {
      this.user = await authApi.loginWithCode({ email, code })
      this.initialized = true
      return this.user
    },
    async loginWithPassword(email, password) {
      this.user = await authApi.loginWithPassword({ email, password })
      this.initialized = true
      return this.user
    },
    async register(payload) {
      this.user = await authApi.register(payload)
      this.initialized = true
      return this.user
    },
    async logout() {
      try {
        await authApi.logout()
      } catch (error) {
        if (error?.status !== 401) throw error
      }
      this.clearSession()
      useMusicStore().stop()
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
