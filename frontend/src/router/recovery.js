import { reactive } from 'vue'

// 页面打不开时显示给用户的状态，由 App.vue 渲染。
export const pageFailure = reactive({ message: '', href: '' })

const RELOAD_KEY = 'wapl:page-reload'
const CHUNK_ERROR =
  /dynamically imported module|importing a module script failed|unable to preload css|loading (css )?chunk/i

const chunkErrors = new WeakSet()

export function isChunkError(error) {
  if (error && typeof error === 'object' && chunkErrors.has(error)) return true
  return CHUNK_ERROR.test(String(error?.message || error || ''))
}

/**
 * 编辑器有未保存内容时会拦截 beforeunload。
 * 这里派发一次同名事件询问，编辑器同时会把草稿写到本地。
 */
export function hasUnsavedChanges() {
  const event = new Event('beforeunload', { cancelable: true })
  window.dispatchEvent(event)
  return event.defaultPrevented
}

// 每次失败只自动刷新一次；存储不可用时无法防止循环，因此不自动刷新。
function claimReload(href) {
  try {
    if (window.sessionStorage.getItem(RELOAD_KEY)) return false
    window.sessionStorage.setItem(RELOAD_KEY, href)
    return true
  } catch {
    return false
  }
}

function releaseReload() {
  try {
    window.sessionStorage.removeItem(RELOAD_KEY)
  } catch {
    // 存储不可用时本来就没有标记。
  }
}

/** 重新向服务器请求页面；目标与当前地址相同时 assign 不一定会刷新。 */
export function openFresh(href, browser = window.location) {
  const target = new URL(href || browser.href, browser.href)
  const samePage =
    target.pathname + target.search === browser.pathname + browser.search
  if (samePage) browser.reload()
  else browser.assign(target.href)
}

export function reportFailure(message, href = '') {
  pageFailure.message = message
  pageFailure.href = href
}

export function clearFailure() {
  reportFailure('')
}

/** 发布新版本后旧文件会消失，打开页面失败时刷新一次，仍失败则给出提示。 */
export function installRecovery(router, { open = openFresh } = {}) {
  window.addEventListener('vite:preloadError', ({ payload }) => {
    if (payload && typeof payload === 'object') chunkErrors.add(payload)
  })

  router.onError((error, to) => {
    const { href } = router.resolve(to.fullPath)
    if (!isChunkError(error)) {
      reportFailure('页面打开失败，请刷新后重试。', href)
      return
    }
    if (navigator.onLine === false) {
      reportFailure('网络已断开，页面没有加载出来。联网后请重试。', href)
      return
    }
    if (hasUnsavedChanges()) {
      reportFailure('页面没有加载出来，需要刷新。当前内容还没有保存，请先保存。', href)
      return
    }
    if (claimReload(href)) {
      open(href)
      return
    }
    reportFailure('页面没有加载出来，可能是网站刚更新或网络不稳定。', href)
  })

  router.afterEach((_to, _from, failure) => {
    if (failure) return
    releaseReload()
    clearFailure()
  })
}
