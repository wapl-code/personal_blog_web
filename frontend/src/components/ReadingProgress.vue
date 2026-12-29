<template>
  <div class="reading-bar" aria-hidden="true"><i ref="bar"></i></div>
  <Transition name="to-top">
    <button
      v-show="scrolled"
      type="button"
      class="to-top"
      aria-label="回到顶部"
      title="回到顶部"
      @click="toTop"
    >
      <svg viewBox="0 0 48 48" aria-hidden="true">
        <circle class="to-top-track" cx="24" cy="24" r="21" />
        <circle ref="ring" class="to-top-ring" cx="24" cy="24" r="21" pathLength="1" />
        <path d="M24 31V18m-6 5.5 6-6 6 6" />
      </svg>
    </button>
  </Transition>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { prefersReducedMotion } from '../utils/motion.js'

const props = defineProps({
  // 实际滚动的页面容器；窗口本身不滚动。
  scroller: { type: Object, default: null }
})

const SHOW_AFTER = 480

const bar = ref(null)
const ring = ref(null)
const scrolled = ref(false)
let frame = 0
let sizes = null

function update() {
  frame = 0
  const { scroller } = props
  if (!scroller || !bar.value) return
  const range = scroller.scrollHeight - scroller.clientHeight
  const progress = range > 0 ? Math.min(1, Math.max(0, scroller.scrollTop / range)) : 0
  bar.value.style.transform = `scaleX(${progress.toFixed(4)})`
  ring.value.style.strokeDashoffset = String(1 - progress)
  scrolled.value = scroller.scrollTop > SHOW_AFTER
}

function schedule() {
  frame ||= requestAnimationFrame(update)
}

function toTop() {
  const { scroller } = props
  scroller?.scrollTo({ top: 0, behavior: prefersReducedMotion() ? 'instant' : 'smooth' })
  // 按钮随后会消失，把焦点交还给正文。
  scroller?.focus({ preventScroll: true })
}

function detach(element) {
  element?.removeEventListener('scroll', schedule)
  sizes?.disconnect()
  sizes = null
}

watch(
  () => props.scroller,
  (element, previous) => {
    detach(previous)
    if (!element) return
    element.addEventListener('scroll', schedule, { passive: true })
    // 图片和正文加载后总高度会变化。
    if (typeof ResizeObserver !== 'undefined') {
      sizes = new ResizeObserver(schedule)
      sizes.observe(element)
      if (element.firstElementChild) sizes.observe(element.firstElementChild)
    }
    schedule()
  },
  { immediate: true, flush: 'post' }
)

onBeforeUnmount(() => {
  detach(props.scroller)
  cancelAnimationFrame(frame)
})
</script>

<style scoped>
.reading-bar {
  position: absolute;
  top: 0;
  right: 0;
  left: 0;
  z-index: 5;
  height: 3px;
  overflow: hidden;
  pointer-events: none;
}
.reading-bar i {
  display: block;
  height: 100%;
  border-radius: 0 3px 3px 0;
  background: linear-gradient(90deg, #38bdf8, #818cf8 45%, #f0abfc 75%, #fde68a);
  transform: scaleX(0);
  transform-origin: left;
}
.to-top {
  position: absolute;
  right: 28px;
  bottom: 28px;
  z-index: 5;
  width: 48px;
  height: 48px;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: rgba(247, 250, 254, 0.9);
  box-shadow: 0 12px 30px rgba(4, 12, 32, 0.34);
  color: #1e3a5f;
  cursor: pointer;
}
.to-top svg {
  display: block;
  width: 100%;
  height: 100%;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 2.2;
}
.to-top .to-top-track {
  stroke: rgba(30, 58, 95, 0.12);
}
.to-top .to-top-ring {
  stroke: #6366f1;
  stroke-dasharray: 1;
  stroke-dashoffset: 1;
  transform: rotate(-90deg);
  transform-origin: center;
}
.to-top path {
  transition: translate var(--dur-base) var(--ease-spring);
}
.to-top:hover path {
  translate: 0 -3px;
}
.to-top:focus-visible {
  outline: 3px solid #7dd3fc;
  outline-offset: 3px;
}
.to-top-enter-active,
.to-top-leave-active {
  transition: opacity 0.25s ease, transform var(--dur-base) var(--ease-spring);
}
.to-top-enter-from,
.to-top-leave-to {
  opacity: 0;
  transform: translateY(14px) scale(0.85);
}
@media (max-width: 700px) {
  .to-top {
    right: 16px;
    bottom: 18px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .to-top-enter-active,
  .to-top-leave-active,
  .to-top path {
    transition: none;
  }
}
</style>
