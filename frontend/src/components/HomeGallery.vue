<template>
  <LoadError
    v-if="!activeSlide && (error || allBroken)"
    :message="error || '图片暂时无法显示'"
    :busy="loading"
    @retry="retry"
  />
  <span v-else-if="!activeSlide && loading" class="skeleton gallery-skeleton" role="status">
    <span class="visually-hidden">正在读取图片…</span>
  </span>
  <EmptyState v-else-if="!activeSlide" compact heading="h3" title="还没有精选图片" />
  <section
    v-else
    v-tilt
    class="frame gallery"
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
    <Transition name="fade">
      <img
        :key="activeSlide.url"
        class="gallery-image"
        :alt="activeSlide.alt || '精选图片'"
        draggable="false"
        decoding="async"
        v-bind="mediaImage(activeSlide.url, IMAGE_SIZE)"
        @error="markBroken(activeSlide.url)"
      />
    </Transition>

    <div v-if="validSlides.length > 1" v-liquid class="gallery-controls liquid tilt-layer">
      <button type="button" class="icon-btn" aria-label="上一张图片" @click="step(-1)">
        <AppIcon name="chevron-left" />
      </button>
      <span class="gallery-count" aria-live="off">{{ activeIndex + 1 }} / {{ validSlides.length }}</span>
      <button
        type="button"
        class="icon-btn"
        :aria-label="paused ? '继续轮播' : '暂停轮播'"
        :title="paused ? '继续轮播' : '暂停轮播'"
        @click="paused = !paused"
      >
        <AppIcon :name="paused ? 'play' : 'pause'" :size="16" />
      </button>
      <button type="button" class="icon-btn" aria-label="下一张图片" @click="step(1)">
        <AppIcon name="chevron-right" />
      </button>
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { mediaImage } from '../utils/media.js'
import { motionReduced } from '../utils/motion.js'
import AppIcon from './ui/AppIcon.vue'
import EmptyState from './ui/EmptyState.vue'
import LoadError from './LoadError.vue'

const ROTATE_INTERVAL = 5000

const IMAGE_SIZE = { desktop: 600, phone: 100 }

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
  // 和页面上的图片用同一组尺寸，切换时才能直接用缓存。
  Object.assign(image, mediaImage(url, IMAGE_SIZE))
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
.gallery,
.gallery-skeleton {
  display: block;
  aspect-ratio: 4 / 5;
  border-radius: var(--r-lg);
}
.gallery {
  touch-action: pan-y;
  cursor: pointer;
}
.gallery-image {
  position: absolute;
  inset: 0;
  /* 竖图裁成横图时保留上半部分，人物的脸通常在那里。 */
  object-position: 50% 25%;
  user-select: none;
}
.gallery[data-tilt='on'] .gallery-image {
  scale: calc(1 + var(--tilt-light) * 0.05);
  translate: calc(var(--tilt-x) * -12px) calc(var(--tilt-y) * -12px);
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity var(--dur-3) ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
.gallery-controls {
  position: absolute;
  right: var(--sp-3);
  bottom: var(--sp-3);
  z-index: 1;
  display: flex;
  align-items: center;
  border-radius: var(--r-full);
  /* 轮播图可能是纯白的，压得更暗才能看清白色图标。 */
  --liquid-tone: brightness(0.38) saturate(1.5);
  color: #fff;
  cursor: default;
}
.gallery-controls .icon-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  color: inherit;
}
.gallery-count {
  min-width: 40px;
  font-size: var(--fs-xs);
  font-variant-numeric: tabular-nums;
  text-align: center;
}
@media (max-width: 1000px) {
  .gallery,
  .gallery-skeleton {
    aspect-ratio: 4 / 3;
  }
}
@media (max-width: 900px) {
  .gallery-controls .icon-btn {
    width: 44px;
    height: 44px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .fade-enter-active,
  .fade-leave-active {
    transition: none;
  }
}
</style>
