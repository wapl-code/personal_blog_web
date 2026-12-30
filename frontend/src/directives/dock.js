import { prefersReducedMotion } from '../utils/motion.js'

// 鼠标影响的范围，约等于上下各一项半。
const REACH = 58
const EASE = 0.22
const SETTLED = 0.004

/**
 * v-dock="'选择器'"：竖向停靠栏，离鼠标越近的项越大。
 * 每项得到 --dock（0 到 1，放大程度）和 --dock-push（-1 到 1，被挤开的方向），
 * 怎么放大由样式决定；点击区域不变，鼠标不用追着目标跑。
 */
export const dock = {
  mounted(el, { value: selector }) {
    const items = new Map()
    let frame = 0
    let pointerY = null

    function goalOf(state) {
      if (pointerY === null) return { near: 0, push: 0 }
      const distance = (state.center - pointerY) / REACH
      const near = Math.exp(-distance * distance)
      return { near, push: Math.tanh(distance) * near * 2 }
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
        if (pointerY === null && !state.near && !state.push) {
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
      pointerY = event.clientY
      for (const item of el.querySelectorAll(selector)) {
        const { top, height } = item.getBoundingClientRect()
        const state = items.get(item) || { near: 0, push: 0 }
        state.center = top + height / 2
        items.set(item, state)
      }
      frame ||= requestAnimationFrame(step)
    }

    function onLeave() {
      pointerY = null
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
