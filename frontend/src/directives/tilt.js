import { prefersReducedMotion } from '../utils/motion.js'

const DEFAULT_ANGLE = 8
// 大卡片按比例减小角度，否则边缘位移过大。
const FULL_ANGLE_SIZE = 380
const MIN_ANGLE = 2
// 每帧向目标靠近的比例，数值越小越“沉”。
const EASE = 0.14
const SETTLED = 0.002
const PROPERTIES = ['--tilt-x', '--tilt-y', '--tilt-light', '--tilt-angle']

function readAngle(value) {
  const angle = Number(value ?? DEFAULT_ANGLE)
  return Number.isFinite(angle) ? angle : DEFAULT_ANGLE
}

const clamp = (value) => Math.min(0.5, Math.max(-0.5, value))

/**
 * 跟随鼠标的 3D 倾斜与光斑，样式在 styles/glass.css。元素自身需要是定位元素。
 *
 * - v-tilt：倾斜，默认最多 8°；v-tilt="5" 指定角度。
 * - v-tilt="0"：不倾斜，只有光斑和边缘光，用于正文、表单等大面积内容。
 * - 内部元素加 class="tilt-layer" 会产生前后层次，可用 --depth 调整距离。
 *
 * 触屏和关闭动效时不启用；静止时移除全部变换，不影响文字清晰度。
 */
export const tilt = {
  mounted(el, { value }) {
    const state = {
      angle: readAngle(value),
      frame: 0,
      rect: null,
      target: { x: 0, y: 0, light: 0 },
      current: { x: 0, y: 0, light: 0 }
    }

    function clear() {
      delete el.dataset.tilt
      for (const name of PROPERTIES) el.style.removeProperty(name)
    }

    function step() {
      state.frame = 0
      let moving = false
      for (const key of ['x', 'y', 'light']) {
        const distance = state.target[key] - state.current[key]
        if (Math.abs(distance) > SETTLED) {
          state.current[key] += distance * EASE
          moving = true
        } else {
          state.current[key] = state.target[key]
        }
      }
      if (!moving && !state.target.light) {
        clear()
        return
      }
      el.style.setProperty('--tilt-x', state.current.x.toFixed(4))
      el.style.setProperty('--tilt-y', state.current.y.toFixed(4))
      el.style.setProperty('--tilt-light', state.current.light.toFixed(3))
      if (moving) state.frame = requestAnimationFrame(step)
    }

    function start() {
      state.frame ||= requestAnimationFrame(step)
    }

    state.onMove = (event) => {
      if (event.pointerType === 'touch' || prefersReducedMotion()) return
      if (!el.dataset.tilt) {
        // 倾斜后外框会变化，全程使用进入时的位置计算，避免抖动。
        state.rect = el.getBoundingClientRect()
        const size = Math.max(state.rect.width, state.rect.height)
        const angle = state.angle * Math.min(1, FULL_ANGLE_SIZE / size)
        const applied = state.angle ? Math.max(MIN_ANGLE, angle) : 0
        el.style.setProperty('--tilt-angle', `${applied.toFixed(2)}deg`)
        el.dataset.tilt = state.angle ? 'on' : 'light'
      }
      const { left, top, width, height } = state.rect
      state.target.x = clamp((event.clientX - left) / width - 0.5)
      state.target.y = clamp((event.clientY - top) / height - 0.5)
      state.target.light = 1
      start()
    }
    state.onLeave = () => {
      if (!el.dataset.tilt) return
      state.target = { x: 0, y: 0, light: 0 }
      start()
    }
    // 滚动后，进入时记录的位置已经失效。
    state.onScroll = () => {
      if (el.dataset.tilt && state.target.light) state.rect = el.getBoundingClientRect()
    }
    state.stop = () => {
      cancelAnimationFrame(state.frame)
      clear()
    }

    el.addEventListener('pointermove', state.onMove)
    el.addEventListener('pointerleave', state.onLeave)
    el.addEventListener('pointercancel', state.onLeave)
    window.addEventListener('scroll', state.onScroll, { capture: true, passive: true })
    el.__tilt = state
  },
  updated(el, { value }) {
    if (el.__tilt) el.__tilt.angle = readAngle(value)
  },
  beforeUnmount(el) {
    const state = el.__tilt
    if (!state) return
    state.stop()
    el.removeEventListener('pointermove', state.onMove)
    el.removeEventListener('pointerleave', state.onLeave)
    el.removeEventListener('pointercancel', state.onLeave)
    window.removeEventListener('scroll', state.onScroll, { capture: true })
    delete el.__tilt
  }
}
