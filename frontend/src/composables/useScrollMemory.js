import { nextTick, onBeforeUnmount, watch } from 'vue'
import { useRoute } from 'vue-router'

// 站点在各页面自己的容器里滚动，浏览器无法自动恢复位置，这里按历史记录保存。
const positions = new Map()
const MAX_ENTRIES = 50

function historyKey(route) {
  return `${window.history.state?.position ?? 0}|${route.fullPath}`
}

/**
 * 记住滚动容器的位置。点击浏览器返回时恢复，正常打开新页面时从顶部开始。
 * 返回的 restore() 需要在内容渲染完成（数据加载结束）后调用。
 */
export function useScrollMemory(scroller) {
  const route = useRoute()
  const ownRouteName = route.name
  let key = historyKey(route)
  let pending = positions.get(key) ?? 0
  let waiting = true

  function onScroll() {
    // 内容还没恢复时，高度变化引起的滚动事件不能覆盖已保存的位置。
    if (waiting || !scroller.value) return
    positions.delete(key)
    positions.set(key, scroller.value.scrollTop)
    if (positions.size > MAX_ENTRIES) {
      positions.delete(positions.keys().next().value)
    }
  }

  async function restore() {
    if (!waiting) return
    await nextTick()
    if (scroller.value) scroller.value.scrollTop = pending
    waiting = false
  }

  watch(
    scroller,
    (element, previous) => {
      previous?.removeEventListener('scroll', onScroll)
      element?.addEventListener('scroll', onScroll, { passive: true })
    },
    { immediate: true, flush: 'post' }
  )

  watch(
    () => route.fullPath.split('#')[0],
    () => {
      if (route.name !== ownRouteName) return
      key = historyKey(route)
      pending = positions.get(key) ?? 0
      waiting = true
    },
    { flush: 'sync' }
  )

  onBeforeUnmount(() => scroller.value?.removeEventListener('scroll', onScroll))

  return { restore }
}
