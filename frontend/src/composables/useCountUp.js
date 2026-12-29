import { onBeforeUnmount, shallowRef, watch } from 'vue'
import { prefersReducedMotion } from '../directives/tilt.js'

/**
 * 数字从当前值平滑滚动到新值。getValues 返回一组数字，未知的值用 null 或 undefined，
 * 原样保留；第一次拿到数字时从 0 开始。返回同样顺序的一组显示值。
 */
export function useCountUp(getValues, { duration = 1100 } = {}) {
  const shown = shallowRef([])
  let frame = 0

  function animate(targets) {
    cancelAnimationFrame(frame)
    const from = targets.map((_, index) => Number(shown.value[index]) || 0)
    if (prefersReducedMotion()) {
      shown.value = targets
      return
    }
    let start = null
    const tick = (now) => {
      start ??= now
      const progress = Math.min(1, (now - start) / duration)
      const eased = 1 - (1 - progress) ** 4
      shown.value = targets.map((target, index) =>
        Number.isFinite(target)
          ? Math.round(from[index] + (target - from[index]) * eased)
          : target
      )
      if (progress < 1) frame = requestAnimationFrame(tick)
    }
    shown.value = targets.map((target, index) =>
      Number.isFinite(target) ? from[index] : target
    )
    frame = requestAnimationFrame(tick)
  }

  // 展开成字符串比较：父组件重新渲染但数字没变时不重播。
  watch(() => JSON.stringify(getValues()), () => animate(getValues()), {
    immediate: true
  })
  onBeforeUnmount(() => cancelAnimationFrame(frame))

  return shown
}
