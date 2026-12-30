<template>
  <div class="reading-bar" aria-hidden="true"><i ref="bar"></i></div>
  <Transition name="to-top">
    <button
      v-show="scrolled"
      v-liquid="{ edge: 16, strength: 50 }"
      type="button"
      class="icon-btn liquid to-top"
      aria-label="回到顶部"
      title="回到顶部"
      @click="toTop"
    >
      <AppIcon name="arrow-up" />
    </button>
  </Transition>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import AppIcon from './ui/AppIcon.vue'
import { prefersReducedMotion } from '../utils/motion.js'

const props = defineProps({
  // 实际滚动的页面容器；窗口本身不滚动。
  scroller: { type: Object, default: null }
})

const SHOW_AFTER = 480

const bar = ref(null)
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
  height: 2px;
  overflow: hidden;
  pointer-events: none;
}
.reading-bar i {
  display: block;
  height: 100%;
  background: var(--accent);
  transform: scaleX(0);
  transform-origin: left;
}
.to-top {
  --liquid-blur: 4px;
  position: absolute;
  right: var(--sp-5);
  bottom: calc(var(--sp-5) + var(--dock-space, 0px));
  z-index: 5;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  color: var(--text-1);
}
.to-top .app-icon {
  transition: transform var(--dur-2) var(--ease);
}
.to-top:hover .app-icon {
  transform: translateY(-2px);
}
.to-top-enter-active,
.to-top-leave-active {
  transition: opacity var(--dur-2) ease, transform var(--dur-2) var(--ease);
}
.to-top-enter-from,
.to-top-leave-to {
  opacity: 0;
  transform: translateY(var(--sp-2));
}
@media (max-width: 600px) {
  .to-top {
    right: var(--sp-4);
    bottom: calc(var(--sp-4) + var(--dock-space, 0px));
  }
}
@media (prefers-reduced-motion: reduce) {
  .to-top-enter-active,
  .to-top-leave-active,
  .to-top .app-icon {
    transition: none;
  }
  .to-top:hover .app-icon {
    transform: none;
  }
}
</style>
