<template>
  <section
    v-tilt="26"
    class="home-gallery"
    :class="{ empty: !activeSlide }"
    aria-roledescription="carousel"
    aria-label="精选图片"
    @pointerenter="handlePointerEnter"
    @pointerleave="hovered = false"
    @focusin="handleFocusIn"
    @focusout="focused = false"
    @pointerdown="handlePointerDown"
    @pointerup="handlePointerUp"
    @pointercancel="handlePointerCancel"
  >
    <div v-if="!activeSlide" class="gallery-empty">
      <div v-if="error || allBroken" class="gallery-message" role="alert">
        <p>{{ error || '图片暂时无法显示' }}</p>
        <button type="button" :disabled="loading" @click="retry">
          {{ loading ? '重试中…' : '重新加载' }}
        </button>
      </div>
      <template v-else>{{ loading ? '正在读取图片…' : '还没有精选图片' }}</template>
    </div>

    <template v-else>
      <div class="gallery-stage">
        <Transition name="gallery-fade" :duration="1200">
          <div
            :key="activeSlide.url"
            class="gallery-slide"
            :class="[`drift-${activeIndex % 3}`, { still: !rotating }]"
          >
            <img
              class="gallery-image"
              :src="activeSlide.url"
              :alt="activeSlide.alt || '精选图片'"
              draggable="false"
              decoding="async"
              @error="markBroken(activeSlide.url)"
            />
          </div>
        </Transition>
      </div>

      <template v-if="validSlides.length > 1">
        <button
          type="button"
          class="gallery-arrow previous"
          aria-label="上一张图片"
          @click="step(-1)"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>
        </button>
        <button
          type="button"
          class="gallery-arrow next"
          aria-label="下一张图片"
          @click="step(1)"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg>
        </button>
      </template>

      <div v-if="validSlides.length > 1" class="gallery-controls">
        <button
          type="button"
          class="gallery-toggle"
          :aria-label="paused ? '继续轮播' : '暂停轮播'"
          :title="paused ? '继续轮播' : '暂停轮播'"
          @click="paused = !paused"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path :d="paused ? 'M8 5v14l11-7z' : 'M6 5h4v14H6zm8 0h4v14h-4z'" />
          </svg>
        </button>
        <div class="gallery-dots" role="group" aria-label="选择图片">
          <button
            v-for="(slide, index) in validSlides"
            :key="slide.url"
            type="button"
            class="gallery-dot"
            :class="{ active: index === activeIndex, running: rotating }"
            :aria-label="`查看第 ${index + 1} 张图片`"
            :aria-current="index === activeIndex ? 'true' : undefined"
            @click="show(slide.url)"
          ></button>
        </div>
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { motionReduced } from '../utils/motion.js'

const ROTATE_INTERVAL = 5000

const props = defineProps({
  slides: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' }
})
const emit = defineEmits(['retry'])

const brokenUrls = reactive(new Set())
const activeUrl = ref('')
// 系统要求减少动态效果时默认不自动轮播，访客仍可手动开启。
const paused = ref(motionReduced.value)
watch(motionReduced, (reduced) => (paused.value = reduced))
const hovered = ref(false)
const focused = ref(false)
const pageHidden = ref(document.hidden)
let timer = null
let requestedUrl = ''
let pointerStartX = null

const validSlides = computed(() => {
  const urls = new Set()
  return (props.slides || []).filter((slide) => {
    if (!slide?.url || brokenUrls.has(slide.url) || urls.has(slide.url)) return false
    urls.add(slide.url)
    return true
  })
})
const allBroken = computed(() => !validSlides.value.length && brokenUrls.size > 0)
const activeIndex = computed(() =>
  Math.max(0, validSlides.value.findIndex((slide) => slide.url === activeUrl.value))
)
const activeSlide = computed(() => validSlides.value[activeIndex.value] || null)
const rotating = computed(
  () =>
    validSlides.value.length > 1 &&
    !paused.value &&
    !hovered.value &&
    !focused.value &&
    !pageHidden.value
)

function neighbor(offset) {
  const length = validSlides.value.length
  return validSlides.value[(activeIndex.value + offset + length) % length]
}

function markBroken(url) {
  // 当前图片失效时从它的下一张继续，而不是跳回第一张。
  if (activeSlide.value?.url === url && validSlides.value.length > 1) {
    activeUrl.value = neighbor(1).url
  }
  brokenUrls.add(url)
}

function retry() {
  brokenUrls.clear()
  if (props.error) emit('retry')
}

// 图片下载完再切换，网速慢时停留在当前图片，不会出现空框。
function show(url) {
  if (url === activeSlide.value?.url) {
    requestedUrl = ''
    return
  }
  requestedUrl = url
  const image = new Image()
  image.onload = () => {
    if (requestedUrl !== url) return
    requestedUrl = ''
    activeUrl.value = url
  }
  image.onerror = () => {
    markBroken(url)
    if (requestedUrl === url) requestedUrl = ''
    scheduleNext()
  }
  image.src = url
}

function step(offset) {
  if (validSlides.value.length > 1) show(neighbor(offset).url)
}

function stopTimer() {
  if (timer) clearTimeout(timer)
  timer = null
}

function scheduleNext() {
  stopTimer()
  if (rotating.value) timer = setTimeout(() => step(1), ROTATE_INTERVAL)
}

watch([rotating, () => activeSlide.value?.url], scheduleNext, { immediate: true })

function handlePointerEnter(event) {
  // 触屏没有悬停，手指离开后应继续轮播。
  if (event.pointerType !== 'touch') hovered.value = true
}

function handleFocusIn(event) {
  // 鼠标点按钮也会留下焦点，只在键盘操作时暂停。
  if (event.target.matches(':focus-visible')) focused.value = true
}

function handlePointerDown(event) {
  if (event.pointerType === 'mouse' && event.button !== 0) return
  if (event.target.closest('button, .gallery-controls')) {
    pointerStartX = null
    return
  }
  pointerStartX = event.clientX
  event.currentTarget.setPointerCapture?.(event.pointerId)
}

function handlePointerUp(event) {
  if (pointerStartX === null) return
  const delta = pointerStartX - event.clientX
  pointerStartX = null
  if (Math.abs(delta) >= 40) step(delta > 0 ? 1 : -1)
  else if (Math.abs(delta) <= 6) step(1)
}

function handlePointerCancel() {
  pointerStartX = null
}

function handleVisibility() {
  pageHidden.value = document.hidden
}

onMounted(() => document.addEventListener('visibilitychange', handleVisibility))
onBeforeUnmount(() => {
  stopTimer()
  requestedUrl = ''
  document.removeEventListener('visibilitychange', handleVisibility)
})
</script>

<style scoped>
.home-gallery {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  isolation: isolate;
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: 28px;
  background: #17263c;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.35),
    0 16px 40px rgba(18, 38, 63, 0.2);
  touch-action: pan-y;
  user-select: none;
  cursor: grab;
  transform: perspective(900px) rotateX(var(--rotate-x, 0deg))
    rotateY(var(--rotate-y, 0deg)) translateY(var(--lift, 0px));
  transition:
    transform 0.35s var(--ease-out),
    --glare-o 0.4s ease,
    box-shadow 0.3s ease,
    border-color 0.3s ease;
  will-change: transform;
}
.home-gallery:hover {
  --lift: -4px;
  border-color: rgba(255, 255, 255, 0.78);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.35),
    0 24px 46px rgba(4, 12, 28, 0.34);
}
.home-gallery::after {
  position: absolute;
  inset: 0;
  z-index: 3;
  background: radial-gradient(
    circle at var(--glare-x, 50%) var(--glare-y, 50%),
    rgba(255, 255, 255, 0.3),
    rgba(255, 255, 255, 0) 46%
  );
  content: '';
  opacity: var(--glare-o, 0);
  pointer-events: none;
}
.home-gallery:active {
  cursor: grabbing;
}
.gallery-stage {
  position: absolute;
  inset: 0;
}
.gallery-slide {
  position: absolute;
  inset: 0;
}
.gallery-image {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center;
  /* 图片缓慢推近并平移；停止轮播时停在当前位置。 */
  animation: gallery-drift 9s linear both;
  will-change: transform;
}
.still .gallery-image {
  animation-play-state: paused;
}
.drift-0 {
  --drift: translate(-1.6%, -1.2%);
}
.drift-1 {
  --drift: translate(1.6%, -0.8%);
}
.drift-2 {
  --drift: translate(0.6%, 1.6%);
}
@keyframes gallery-drift {
  from {
    transform: scale(1.02);
  }
  to {
    transform: scale(1.12) var(--drift);
  }
}
.gallery-stage::after {
  position: absolute;
  inset: 60% 0 0;
  z-index: 2;
  background: linear-gradient(transparent, rgba(4, 10, 24, 0.5));
  content: '';
  pointer-events: none;
}
/* 新图盖在旧图上渐显，旧图等过渡结束再移除，中间不会露出空白。 */
.gallery-fade-enter-active {
  z-index: 1;
  transition: opacity 1.2s var(--ease-in-out);
}
.gallery-fade-enter-from {
  opacity: 0;
}
.gallery-arrow {
  position: absolute;
  top: 50%;
  z-index: 4;
  display: grid;
  width: 40px;
  height: 40px;
  padding: 0;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, 0.45);
  border-radius: 50%;
  background: rgba(8, 18, 38, 0.42);
  color: #fff;
  cursor: pointer;
  opacity: 0;
  transform: translate(var(--from), -50%);
  transition:
    opacity 0.25s ease,
    transform 0.4s var(--ease-out),
    background 0.2s ease;
}
.gallery-arrow.previous {
  --from: -12px;
  left: 12px;
}
.gallery-arrow.next {
  --from: 12px;
  right: 12px;
}
.gallery-arrow svg {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 2.2;
}
.gallery-arrow:hover {
  background: rgba(8, 18, 38, 0.72);
}
.gallery-arrow:focus-visible {
  outline: 2px solid #a6dfff;
  outline-offset: 2px;
  opacity: 1;
  transform: translate(0, -50%);
}
@media (hover: hover) {
  .home-gallery:hover .gallery-arrow {
    opacity: 1;
    transform: translate(0, -50%);
  }
}
/* 触屏直接滑动切换，不显示箭头，避免误触。 */
@media (hover: none) {
  .gallery-arrow:not(:focus-visible) {
    visibility: hidden;
  }
}
.gallery-empty {
  display: grid;
  width: 100%;
  height: 100%;
  place-items: center;
  padding: 20px;
  background: linear-gradient(
    135deg,
    rgba(56, 189, 248, 0.55),
    rgba(37, 99, 235, 0.45) 55%,
    rgba(250, 204, 21, 0.35)
  );
  color: #fff;
  font-size: 13px;
  text-align: center;
  text-shadow: 0 1px 6px rgba(4, 12, 28, 0.55);
}
.gallery-message {
  display: grid;
  justify-items: center;
  gap: 10px;
}
.gallery-message p {
  margin: 0;
}
.gallery-message button {
  padding: 7px 16px;
  border: 1px solid rgba(255, 255, 255, 0.75);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.9);
  color: var(--glass-text);
  font: inherit;
  cursor: pointer;
}
.gallery-message button:disabled {
  opacity: 0.7;
  cursor: wait;
}
.gallery-message button:focus-visible {
  outline: 2px solid #fff;
  outline-offset: 2px;
}
.gallery-controls {
  position: absolute;
  right: 10px;
  bottom: 6px;
  z-index: 4;
  display: flex;
  max-width: calc(100% - 20px);
  align-items: center;
  cursor: default;
}
.gallery-dots {
  display: flex;
  min-width: 0;
  align-items: center;
}
/* 圆点只有 7px，按钮本身放大到便于点按的尺寸。 */
.gallery-dot,
.gallery-toggle {
  display: grid;
  height: 32px;
  padding: 0;
  place-items: center;
  border: none;
  background: transparent;
  cursor: pointer;
}
.gallery-dot {
  width: 24px;
  min-width: 10px;
  flex: 0 1 24px;
}
.gallery-dot::before {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.72);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.45);
  content: '';
  grid-area: 1 / 1;
  transition: width 0.45s var(--ease-out), background 0.25s ease;
}
.gallery-dot:hover::before {
  background: #fff;
}
.gallery-dot.active {
  width: 40px;
  flex-basis: 40px;
}
.gallery-dot.active::before {
  width: 30px;
  background: #fff;
}
/* 轮播进行时，当前圆点里的进度走满就切换下一张。 */
.gallery-dot.active.running::before {
  background: rgba(255, 255, 255, 0.42);
}
.gallery-dot.active.running::after {
  width: 30px;
  height: 7px;
  grid-area: 1 / 1;
  border-radius: 999px;
  background: #fff;
  content: '';
  transform-origin: left;
  animation: dot-progress 5s linear both;
}
@keyframes dot-progress {
  from {
    transform: scaleX(0.23);
  }
}
.gallery-toggle {
  width: 32px;
  flex: none;
  color: #fff;
}
.gallery-toggle svg {
  width: 16px;
  height: 16px;
  fill: currentColor;
  filter: drop-shadow(0 1px 3px rgba(0, 0, 0, 0.6));
}
.gallery-dot:focus-visible,
.gallery-toggle:focus-visible {
  border-radius: 10px;
  outline: 2px solid #a6dfff;
  outline-offset: -2px;
}
@media (prefers-reduced-motion: reduce) {
  .home-gallery,
  .home-gallery:hover {
    transform: none;
    transition: none;
  }
  .gallery-image,
  .gallery-dot.active.running::after {
    animation: none;
  }
  .gallery-arrow,
  .gallery-dot::before {
    transition: none;
  }
  .gallery-fade-enter-active {
    transition: none;
  }
}
@media (max-width: 900px) {
  .home-gallery {
    border-radius: 24px;
  }
}
</style>
