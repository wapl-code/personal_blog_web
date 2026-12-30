import { prefersReducedMotion } from '../utils/motion.js'

// 鼠标影响的范围：从每项边缘再向外这么远，约等于前后各一项半。
const REACH = 37
// 横向停靠栏换行后，隔行的项很快不受影响。
const ROW_REACH = 14
const EASE = 0.22
const SETTLED = 0.004

/**
 * v-dock="'选择器'"：竖向停靠栏，离鼠标越近的项越大；v-dock:x 是横向的，可以换行。
 * 每项得到 --dock（0 到 1，放大程度）和 --dock-push（-1 到 1，被挤开的方向），
 * 怎么放大由样式决定；点击区域不变，鼠标不用追着目标跑。
 */
export const dock = {
  mounted(el, { value: selector, arg }) {
    const horizontal = arg === 'x'
    const items = new Map()
    let frame = 0
    let pointer = null

    function goalOf(state) {
      if (!pointer) return { near: 0, push: 0 }
      const { x, y, width, height } = state
      const offset = horizontal ? x - pointer.x : y - pointer.y
      const half = (horizontal ? width : height) / 2
      const distance = offset / (REACH + half)
      const rows = horizontal ? Math.max(0, Math.abs(y - pointer.y) - height / 2) / ROW_REACH : 0
      const near = Math.exp(-distance * distance - rows * rows)
      // 鼠标所在的项留在原位，只有旁边的让开。
      const outside = Math.max(0, Math.abs(offset) - half) / REACH
      return { near, push: Math.sign(offset) * Math.tanh(outside) * near * 2 }
    }

    function step() {
      frame = 0
      let moving = false
      for (const [item, state] of items) {
        const goal = goalOf(state)
        for (const key of ['near', 'push']) {
          const gap = goal[key] - state[key]
          if (Math.abs(gap) > SETTLED) {
            state[key] += gap * EASE
            moving = true
          } else {
            state[key] = goal[key]
          }
        }
        if (!pointer && !state.near && !state.push) {
          item.style.removeProperty('--dock')
          item.style.removeProperty('--dock-push')
          items.delete(item)
        } else {
          item.style.setProperty('--dock', state.near.toFixed(3))
          item.style.setProperty('--dock-push', state.push.toFixed(3))
        }
      }
      if (moving) frame = requestAnimationFrame(step)
    }

    function onMove(event) {
      if (event.pointerType === 'touch' || prefersReducedMotion()) return
      pointer = { x: event.clientX, y: event.clientY }
      for (const item of el.querySelectorAll(selector)) {
        const { left, top, width, height } = item.getBoundingClientRect()
        const state = items.get(item) || { near: 0, push: 0 }
        Object.assign(state, { x: left + width / 2, y: top + height / 2, width, height })
        items.set(item, state)
      }
      frame ||= requestAnimationFrame(step)
    }

    function onLeave() {
      pointer = null
      if (items.size) frame ||= requestAnimationFrame(step)
    }

    el.addEventListener('pointermove', onMove)
    el.addEventListener('pointerleave', onLeave)
    el.__removeDock = () => {
      cancelAnimationFrame(frame)
      el.removeEventListener('pointermove', onMove)
      el.removeEventListener('pointerleave', onLeave)
    }
  },
  beforeUnmount(el) {
    el.__removeDock?.()
    delete el.__removeDock
  }
}
