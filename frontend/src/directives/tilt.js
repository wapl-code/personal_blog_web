import { prefersReducedMotion } from '../utils/motion.js'

const DEFAULT_ANGLE = 8
// 大卡片按比例减小角度，否则边缘位移过大。
const FULL_ANGLE_SIZE = 380
const MIN_ANGLE = 2
// 每帧向目标靠近的比例，数值越小越“沉”。
const EASE = 0.14
// 光斑的尾巴跟得更慢：移动时光被拉长，停下后重新聚成一团。
const TRAIL_EASE = 0.07
const SETTLED = 0.002
// 鼠标离卡片这么近时，靠近的那条边开始发亮。
const NEAR_RANGE = 170

const VARIABLES = {
  x: '--tilt-x',
  y: '--tilt-y',
  light: '--tilt-light',
  near: '--tilt-near',
  glowX: '--glow-x',
  glowY: '--glow-y',
  trailX: '--trail-x',
  trailY: '--trail-y'
}
const KEYS = Object.keys(VARIABLES)
const atRest = () => Object.fromEntries(KEYS.map((key) => [key, 0]))

function readAngle(value) {
  const angle = Number(value ?? DEFAULT_ANGLE)
  return Number.isFinite(angle) ? angle : DEFAULT_ANGLE
}

const clamp = (value) => Math.min(0.5, Math.max(-0.5, value))

// 追光：全站只监听一次鼠标，每帧统一检查附近有哪些卡片。
const cards = new Set()
let pointer = null
let nearFrame = 0

function updateNearby() {
  nearFrame = 0
  const nearby = []
  for (const card of cards) {
    if (card.target.light) continue
    // 正在回正的卡片外框还在变，沿用进入时的位置。
    const rect = card.mode === 'on' ? card.rect : card.el.getBoundingClientRect()
    const dx = Math.max(rect.left - pointer.x, 0, pointer.x - rect.right)
    const dy = Math.max(rect.top - pointer.y, 0, pointer.y - rect.bottom)
    const distance = Math.hypot(dx, dy)
    // 距离为 0 却没有进入，说明卡片被别的内容挡住了。
    const near = distance && rect.width ? Math.max(0, 1 - distance / NEAR_RANGE) : 0
    if (near || card.target.near) nearby.push([card, near, rect])
  }
  // 先读完位置再写样式，避免反复重新排版。
  for (const [card, near, rect] of nearby) card.approach(near, rect)
}

function trackPointer(event) {
  if (event.pointerType === 'touch' || prefersReducedMotion()) return
  pointer = { x: event.clientX, y: event.clientY }
  nearFrame ||= requestAnimationFrame(updateNearby)
}

function forgetPointer() {
  for (const card of cards) if (card.target.near) card.approach(0)
}

function register(card) {
  if (!cards.size) {
    window.addEventListener('pointermove', trackPointer, { passive: true })
    document.documentElement.addEventListener('pointerleave', forgetPointer)
  }
  cards.add(card)
}

function unregister(card) {
  cards.delete(card)
  if (cards.size) return
  window.removeEventListener('pointermove', trackPointer)
  document.documentElement.removeEventListener('pointerleave', forgetPointer)
  cancelAnimationFrame(nearFrame)
  nearFrame = 0
}

/**
 * 跟随鼠标的 3D 倾斜与光斑，样式在 styles/glass.css。元素自身需要是定位元素。
 *
 * - v-tilt：倾斜，默认最多 8°；v-tilt="5" 指定角度。
 * - v-tilt="0"：不倾斜，只有光斑和边缘光，用于正文、表单等大面积内容。
 * - 鼠标从旁边经过时，靠近的那条边会先亮起来。
 * - 内部元素加 class="tilt-layer" 会产生前后层次，可用 --depth 调整距离。
 *
 * 触屏和关闭动效时不启用；静止时移除全部变换，不影响文字清晰度。
 */
export const tilt = {
  mounted(el, { value }) {
    const state = {
      el,
      angle: readAngle(value),
      // '' 静止；near 只有边缘光；light 光斑；on 倾斜。
      mode: '',
      frame: 0,
      rect: null,
      target: atRest(),
      current: atRest()
    }

    function setMode(mode) {
      state.mode = mode
      if (mode) el.dataset.tilt = mode
      else delete el.dataset.tilt
    }

    function clear() {
      setMode('')
      for (const name of Object.values(VARIABLES)) el.style.removeProperty(name)
      el.style.removeProperty('--tilt-angle')
    }

    function aim(x, y) {
      // 刚亮起时光直接出现在鼠标处，不从卡片中间飞过来。
      const places = state.mode ? [state.target] : [state.target, state.current]
      for (const place of places) {
        place.glowX = place.trailX = x
        place.glowY = place.trailY = y
      }
    }

    function placeIn(x, y, { left, top, width, height }) {
      return [(x - left) / width - 0.5, (y - top) / height - 0.5]
    }

    function step() {
      state.frame = 0
      const { target, current } = state
      let moving = false
      for (const key of KEYS) {
        const distance = target[key] - current[key]
        if (Math.abs(distance) > SETTLED) {
          current[key] += distance * (key.startsWith('trail') ? TRAIL_EASE : EASE)
          moving = true
        } else {
          current[key] = target[key]
        }
      }
      if (!target.light && !current.light && !current.x && !current.y) {
        if (!target.near && !current.near) {
          clear()
          return
        }
        setMode('near')
      }
      for (const key of KEYS) el.style.setProperty(VARIABLES[key], current[key].toFixed(4))
      if (moving) state.frame = requestAnimationFrame(step)
    }

    function start() {
      state.frame ||= requestAnimationFrame(step)
    }

    state.onMove = (event) => {
      if (event.pointerType === 'touch' || prefersReducedMotion()) return
      const entering = state.mode !== 'on' && state.mode !== 'light'
      if (entering) {
        // 倾斜后外框会变化，全程使用进入时的位置计算，避免抖动。
        state.rect = el.getBoundingClientRect()
        const size = Math.max(state.rect.width, state.rect.height)
        const angle = state.angle * Math.min(1, FULL_ANGLE_SIZE / size)
        const applied = state.angle ? Math.max(MIN_ANGLE, angle) : 0
        el.style.setProperty('--tilt-angle', `${applied.toFixed(2)}deg`)
      }
      const [x, y] = placeIn(event.clientX, event.clientY, state.rect).map(clamp)
      Object.assign(state.target, { x, y, light: 1, near: 0 })
      aim(x, y)
      if (entering) setMode(state.angle ? 'on' : 'light')
      start()
    }
    state.onLeave = () => {
      if (!state.target.light) return
      Object.assign(state.target, { x: 0, y: 0, light: 0 })
      start()
    }
    /** 鼠标在卡片外面：near 为 0 到 1，越近越亮。 */
    state.approach = (near, rect) => {
      state.target.near = near
      if (near) aim(...placeIn(pointer.x, pointer.y, rect))
      if (!state.mode) setMode('near')
      start()
    }
    // 滚动后，进入时记录的位置已经失效。
    state.onScroll = () => {
      if (state.target.light) state.rect = el.getBoundingClientRect()
    }
    state.stop = () => {
      cancelAnimationFrame(state.frame)
      clear()
    }

    el.addEventListener('pointermove', state.onMove)
    el.addEventListener('pointerleave', state.onLeave)
    el.addEventListener('pointercancel', state.onLeave)
    window.addEventListener('scroll', state.onScroll, { capture: true, passive: true })
    register(state)
    el.__tilt = state
  },
  updated(el, { value }) {
    if (el.__tilt) el.__tilt.angle = readAngle(value)
  },
  beforeUnmount(el) {
    const state = el.__tilt
    if (!state) return
    unregister(state)
    state.stop()
    el.removeEventListener('pointermove', state.onMove)
    el.removeEventListener('pointerleave', state.onLeave)
    el.removeEventListener('pointercancel', state.onLeave)
    window.removeEventListener('scroll', state.onScroll, { capture: true })
    delete el.__tilt
  }
}
