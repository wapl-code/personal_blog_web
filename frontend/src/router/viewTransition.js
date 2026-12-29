import { nextTick } from 'vue'
import { prefersReducedMotion } from '../directives/tilt.js'

const COVER_NAME = 'page-cover'
let coverSource = null

/**
 * 点击列表卡片时调用，传入封面图元素：跳转后它会飞到详情页封面的位置。
 * 详情页封面需要写上 view-transition-name: page-cover，并在组件首次渲染时就存在。
 */
export function morphCover(el) {
  if (coverSource) coverSource.style.viewTransitionName = ''
  coverSource = el || null
  if (coverSource) coverSource.style.viewTransitionName = COVER_NAME
}

/** 用浏览器的 View Transitions 给页面切换加淡入淡出；不支持的浏览器直接切换。 */
export function installViewTransition(router) {
  // 正在等待新页面渲染的转场：{ path, done }
  let pending = null

  function finish() {
    const done = pending?.done
    pending = null
    done?.()
  }

  router.beforeResolve((to, from) => {
    // 只在真正换页时播放；筛选、翻页只改 query，不需要。
    if (
      !document.startViewTransition ||
      prefersReducedMotion() ||
      !from.matched.length ||
      to.path === from.path
    ) {
      return undefined
    }
    return new Promise((resolve) => {
      const transition = document.startViewTransition(() => {
        finish()
        return new Promise((done) => {
          pending = { path: to.fullPath, done }
          resolve()
        })
      })
      // 连续点击时前一次会被跳过，属于正常情况。
      transition.ready.catch(() => {})
      transition.updateCallbackDone.catch(() => {})
      transition.finished.catch(() => {}).finally(() => {
        if (!pending) morphCover(null)
      })
    })
  })

  async function settle(to) {
    if (pending?.path !== to.fullPath) return
    await nextTick()
    if (pending?.path === to.fullPath) finish()
  }
  router.afterEach(settle)
  router.onError((_error, to) => settle(to))
}
