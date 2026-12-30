import { prefersReducedMotion } from './motion.js'

const BUTTONS = '.btn, .icon-btn, .play, [data-magnetic]'
// 后台以快速操作为主，按钮保持不动。
const EXCLUDED = '.admin-shell'
// 离按钮边缘这么近就开始吸附，最多移动 MAX_SHIFT。
const RANGE = 24
const PULL = 0.32
const MAX_SHIFT = 7
const EASE = 0.18
const SETTLED = 0.05
// 页面上的按钮不常变化，隔一会儿重新收集一次即可。
const REFRESH = 300

const limit = (value) => Math.min(MAX_SHIFT, Math.max(-MAX_SHIFT, value))

/** 磁吸按钮：鼠标靠近时，最近的一个按钮向鼠标移动一点，离开后弹回。全站只需安装一次。 */
export function installMagnet() {
  const moved = new Map()
  let pointer = null
  let frame = 0
  let buttons = []
  let collectedAt = -Infinity
  let collectedFrom = null

  function collect() {
    // 弹窗打开时只吸附弹窗里的按钮。
    const root = pointer.target?.closest?.('[aria-modal="true"]') || document
    const now = performance.now()
    if (root === collectedFrom && now - collectedAt < REFRESH) return
    buttons = [...root.querySelectorAll(BUTTONS)].filter(
      (button) => !button.disabled && !button.closest(EXCLUDED)
    )
    collectedAt = now
    collectedFrom = root
  }

  function findNearest() {
    let nearest = null
    for (const button of buttons) {
      const rect = button.getBoundingClientRect()
      if (!rect.width) continue
      const shift = moved.get(button) || { x: 0, y: 0 }
      const x = pointer.x - (rect.left + rect.width / 2 - shift.x)
      const y = pointer.y - (rect.top + rect.height / 2 - shift.y)
      const distance = Math.hypot(
        Math.max(0, Math.abs(x) - rect.width / 2),
        Math.max(0, Math.abs(y) - rect.height / 2)
      )
      if (distance < RANGE && (!nearest || distance < nearest.distance)) {
        nearest = { button, x, y, distance }
      }
    }
    return nearest
  }

  function aim() {
    for (const state of moved.values()) state.targetX = state.targetY = 0
    if (!pointer) return
    collect()
    const nearest = findNearest()
    if (!nearest) return
    const pull = PULL * (1 - nearest.distance / RANGE)
    const state = moved.get(nearest.button) || { x: 0, y: 0 }
    state.targetX = limit(nearest.x * pull)
    state.targetY = limit(nearest.y * pull)
    moved.set(nearest.button, state)
  }

  function step() {
    frame = 0
    aim()
    let moving = false
    for (const [button, state] of moved) {
      state.x += (state.targetX - state.x) * EASE
      state.y += (state.targetY - state.y) * EASE
      if (Math.hypot(state.targetX - state.x, state.targetY - state.y) > SETTLED) {
        moving = true
      } else if (!state.targetX && !state.targetY) {
        moved.delete(button)
        delete button.dataset.magnet
        button.style.removeProperty('--magnet-x')
        button.style.removeProperty('--magnet-y')
        continue
      }
      button.dataset.magnet = ''
      button.style.setProperty('--magnet-x', `${state.x.toFixed(2)}px`)
      button.style.setProperty('--magnet-y', `${state.y.toFixed(2)}px`)
    }
    if (moving) frame = requestAnimationFrame(step)
  }

  function release() {
    pointer = null
    if (moved.size) frame ||= requestAnimationFrame(step)
  }

  function onMove(event) {
    if (event.pointerType === 'touch' || prefersReducedMotion()) {
      release()
      return
    }
    pointer = { x: event.clientX, y: event.clientY, target: event.target }
    frame ||= requestAnimationFrame(step)
  }

  window.addEventListener('pointermove', onMove, { passive: true })
  document.documentElement.addEventListener('pointerleave', release)
  return () => {
    window.removeEventListener('pointermove', onMove)
    document.documentElement.removeEventListener('pointerleave', release)
    cancelAnimationFrame(frame)
  }
}
