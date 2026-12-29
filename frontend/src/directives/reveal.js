import { prefersReducedMotion } from './tilt.js'

const STEP = 70
const MAX_DELAY = 490

let observer = null

function getObserver() {
  observer ??= new IntersectionObserver((entries) => {
    for (const { isIntersecting, target } of entries) {
      if (!isIntersecting) continue
      observer.unobserve(target)
      target.dataset.reveal = 'in'
    }
  })
  return observer
}

function finish(el) {
  delete el.dataset.reveal
  el.style.removeProperty('--reveal-delay')
}

/**
 * 滚动到可见时淡入上移一次。值是同组里的序号，用来错开时间：v-reveal="index"。
 * 可以和 v-tilt 一起用。不要用在 position: sticky 或需要立即可见的元素上。
 */
export const reveal = {
  created(el, { value }) {
    if (typeof IntersectionObserver === 'undefined' || prefersReducedMotion()) return
    const delay = Math.min((Number(value) || 0) * STEP, MAX_DELAY)
    if (delay) el.style.setProperty('--reveal-delay', `${delay}ms`)
    el.dataset.reveal = 'wait'
    el.__revealEnd = (event) => {
      if (event.target === el && event.animationName === 'reveal-in') finish(el)
    }
    el.addEventListener('animationend', el.__revealEnd)
  },
  mounted(el) {
    if (el.dataset.reveal === 'wait') getObserver().observe(el)
  },
  unmounted(el) {
    if (!el.__revealEnd) return
    observer?.unobserve(el)
    el.removeEventListener('animationend', el.__revealEnd)
    delete el.__revealEnd
  }
}
