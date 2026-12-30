import { prefersReducedMotion } from '../utils/motion.js'

// 朝移动方向的一侧先到，另一侧后到，高亮因此会像水滴一样拉长再收回。
const LEAD = 0.34
const FOLLOW = 0.16
const SETTLED = 0.3

/** 相对容器的位置；用布局坐标，不受倾斜和缩放影响。 */
function placeOf(item, host) {
  let top = 0
  let left = 0
  for (let node = item; node && node !== host; node = node.offsetParent) {
    top += node.offsetTop
    left += node.offsetLeft
  }
  return { top, left, bottom: top + item.offsetHeight, right: left + item.offsetWidth }
}

/**
 * v-fluid="'选择器'"：鼠标在匹配的子项之间移动时，一块高亮跟着流过去。
 * 子项的文字颜色等仍由自己的 :hover 决定；键盘焦点使用原有的焦点框。
 */
export const fluid = {
  mounted(host, { value: selector }) {
    const blob = document.createElement('span')
    blob.className = 'fluid'
    blob.setAttribute('aria-hidden', 'true')
    host.append(blob)

    let frame = 0
    let current = null
    let target = null

    function draw() {
      const { top, left, bottom, right } = current
      blob.style.transform = `translate(${left.toFixed(1)}px, ${top.toFixed(1)}px)`
      blob.style.width = `${(right - left).toFixed(1)}px`
      blob.style.height = `${(bottom - top).toFixed(1)}px`
    }

    function step() {
      frame = 0
      let moving = false
      for (const side of ['top', 'left', 'bottom', 'right']) {
        const distance = target[side] - current[side]
        if (Math.abs(distance) <= SETTLED) {
          current[side] = target[side]
          continue
        }
        const leading = (side === 'bottom' || side === 'right') === distance > 0
        current[side] += distance * (leading ? LEAD : FOLLOW)
        moving = true
      }
      draw()
      if (moving) frame = requestAnimationFrame(step)
    }

    function hide() {
      blob.classList.remove('is-shown')
    }

    function onOver(event) {
      if (event.pointerType === 'touch') return
      const item = event.target.closest(selector)
      if (!item || !host.contains(item) || item.disabled) {
        hide()
        return
      }
      const appearing = !blob.classList.contains('is-shown')
      target = placeOf(item, host)
      blob.classList.add('is-shown')
      if (appearing || prefersReducedMotion()) {
        cancelAnimationFrame(frame)
        frame = 0
        current = { ...target }
        draw()
        return
      }
      frame ||= requestAnimationFrame(step)
    }

    host.addEventListener('pointerover', onOver)
    host.addEventListener('pointerleave', hide)
    host.__removeFluid = () => {
      cancelAnimationFrame(frame)
      host.removeEventListener('pointerover', onOver)
      host.removeEventListener('pointerleave', hide)
      blob.remove()
    }
  },
  beforeUnmount(host) {
    host.__removeFluid?.()
    delete host.__removeFluid
  }
}
