import { setUnauthorizedHandler } from '../api/http.js'
import { useAuthStore } from '../stores/auth.js'
import { useSiteStore } from '../stores/site.js'
import { safeRedirect } from '../utils/redirect.js'
import {
  acknowledgeSessionChange,
  isSessionEvent,
  sessionChangedElsewhere
} from './sessionSignal.js'

/** 处理会话失效，并让其他标签页和后退恢复的页面跟随登录状态变化。 */
export function installSession(
  router,
  { reload = () => window.location.reload() } = {}
) {
  let leaving = null

  async function leaveIfClosed(justExpired) {
    const authStore = useAuthStore()
    const siteStore = useSiteStore()
    const current = router.currentRoute.value
    if (!current.meta.requiresAuth || authStore.isAuthenticated) return
    if (current.meta.section) {
      // 公开栏目可能刚被关闭，先核对再决定是否需要登录。
      await siteStore.refreshPublic()
      const now = router.currentRoute.value
      if (authStore.isAuthenticated || now.fullPath !== current.fullPath) return
      if (siteStore.canRead(current.meta.section)) {
        // 退出时设置已清空，留在公开页面需要按访客身份重新读取。
        if (justExpired) void siteStore.ensureLoaded()
        return
      }
    }
    await router.replace({ name: 'login', query: { redirect: current.fullPath } })
  }

  function leaveOnce(justExpired) {
    leaving ??= leaveIfClosed(justExpired).finally(() => {
      leaving = null
    })
    return leaving
  }

  async function syncSession() {
    const authStore = useAuthStore()
    if (!authStore.initialized) await authStore.whenInitialized()
    const result = await authStore.revalidate()
    if (result === 'switched') {
      reload()
    } else if (result === 'signed-out') {
      await leaveOnce(true)
    } else if (result === 'signed-in') {
      const route = router.currentRoute.value
      if (route.meta.guestOnly) {
        await router.replace(safeRedirect(route.query.redirect) || '/')
      } else {
        void useSiteStore().ensureLoaded()
      }
    }
  }

  setUnauthorizedHandler(() => {
    const authStore = useAuthStore()
    const justExpired = authStore.isAuthenticated
    if (justExpired) authStore.expireSession()
    void leaveOnce(justExpired)
  })

  window.addEventListener('storage', (event) => {
    if (!isSessionEvent(event)) return
    acknowledgeSessionChange()
    void syncSession()
  })

  // 浏览器后退可能直接恢复旧页面，其中还留着之前账号的内容。
  window.addEventListener('pageshow', (event) => {
    if (!event.persisted) return
    if (sessionChangedElsewhere()) reload()
    else void syncSession()
  })
}
