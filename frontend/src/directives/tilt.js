import { prefersReducedMotion } from '../utils/motion.js'

const DEFAULT_ANGLE = 14
// 超过这个边长的卡片按比例减小角度，否则大卡片边缘位移过大。
const FULL_ANGLE_SIZE = 560

export { prefersReducedMotion }

/**
 * 鼠标移动时设置 --rotate-x / --rotate-y（倾斜）、--glare-x / --glare-y（高光位置）
 * 和 --glare-o（高光强度 0–1）。具体样式由组件决定；带 liquid-glass 的卡片已有
 * 默认的倾斜、高光和边缘光。v-tilt="0" 只要高光，不倾斜。
 */
export const tilt = {
  mounted(el, binding) {
    el.classList.add('liquid-tiltable')
    const state = {
      angle: readAngle(binding.value),
      frame: 0,
      x: 0,
      y: 0,
      onMove(event) {
        if (event.pointerType === 'touch') return
        if (prefersReducedMotion()) {
          state.onReset()
          return
        }
        state.x = event.clientX
        state.y = event.clientY
        state.frame ||= requestAnimationFrame(state.apply)
      },
      apply() {
        state.frame = 0
        const rect = el.getBoundingClientRect()
        if (!rect.width || !rect.height) return
        const x = (state.x - rect.left) / rect.width - 0.5
        const y = (state.y - rect.top) / rect.height - 0.5
        const angle =
          state.angle *
          Math.min(1, FULL_ANGLE_SIZE / Math.max(rect.width, rect.height))
        el.style.setProperty('--rotate-y', `${(x * angle).toFixed(2)}deg`)
        el.style.setProperty('--rotate-x', `${(-y * angle).toFixed(2)}deg`)
        el.style.setProperty('--glare-x', `${((x + 0.5) * 100).toFixed(1)}%`)
        el.style.setProperty('--glare-y', `${((y + 0.5) * 100).toFixed(1)}%`)
        el.style.setProperty('--glare-o', '1')
      },
      onReset() {
        cancelAnimationFrame(state.frame)
        state.frame = 0
        el.style.setProperty('--rotate-y', '0deg')
        el.style.setProperty('--rotate-x', '0deg')
        el.style.setProperty('--glare-o', '0')
      }
    }
    el.__liquidTilt = state
    el.addEventListener('pointermove', state.onMove)
    el.addEventListener('pointerleave', state.onReset)
    el.addEventListener('pointercancel', state.onReset)
  },
  updated(el, binding) {
    // Vue 更新 class 时会整体覆盖，需要补回。
    el.classList.add('liquid-tiltable')
    if (el.__liquidTilt) el.__liquidTilt.angle = readAngle(binding.value)
  },
  unmounted(el) {
    const state = el.__liquidTilt
    if (!state) return
    cancelAnimationFrame(state.frame)
    el.removeEventListener('pointermove', state.onMove)
    el.removeEventListener('pointerleave', state.onReset)
    el.removeEventListener('pointercancel', state.onReset)
    delete el.__liquidTilt
  }
}

function readAngle(value) {
  const angle = Number(value ?? DEFAULT_ANGLE)
  return Number.isFinite(angle) ? angle : DEFAULT_ANGLE
}
