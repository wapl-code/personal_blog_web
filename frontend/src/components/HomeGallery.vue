<template>
  <section
    class="home-gallery"
    aria-roledescription="carousel"
    aria-label="精选图片"
    @pointerdown="handlePointerDown"
    @pointermove="handleTilt"
    @pointerup="handlePointerUp"
    @pointerleave="resetTilt"
    @pointercancel="handlePointerCancel"
  >
    <div v-if="!validSlides.length" class="gallery-empty">还没有精选图片</div>

    <template v-else>
      <div class="gallery-stage">
        <Transition name="gallery-fade" mode="out-in">
          <div :key="activeSlide.url" class="gallery-slide">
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

      <div
        v-if="validSlides.length > 1"
        class="gallery-dots"
        aria-label="选择图片"
      >
        <button
          v-for="(slide, index) in validSlides"
          :key="`dot-${index}`"
          type="button"
          class="gallery-dot"
          :class="{ active: index === activeIndex }"
          :aria-label="`查看第 ${index + 1} 张图片`"
          :aria-current="index === activeIndex ? 'true' : undefined"
          @click="goTo(index)"
        ></button>
      </div>
    </template>
  </section>
</template>

<script setup>
import {
  computed,
  onBeforeUnmount,
  onMounted,
  reactive,
  ref,
  watch
} from 'vue'

const props = defineProps({
  slides: { type: Array, default: () => [] }
})

const brokenUrls = reactive(new Set())
const activeIndex = ref(0)
const rotateInterval = 2000
let timer = null
let pointerStartX = null

const validSlides = computed(() =>
  (props.slides || []).filter(
    (slide) => slide?.url && !brokenUrls.has(slide.url)
  )
)
const activeSlide = computed(() => validSlides.value[activeIndex.value] || null)

function markBroken(url) {
  brokenUrls.add(url)
}

function stopTimer() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

function startTimer() {
  stopTimer()
  if (validSlides.value.length <= 1) return
  timer = setInterval(() => {
    if (validSlides.value.length > 1) {
      activeIndex.value = (activeIndex.value + 1) % validSlides.value.length
    }
  }, rotateInterval)
}

function goTo(index) {
  activeIndex.value = index
  startTimer()
}

function goNext() {
  const length = validSlides.value.length
  if (length <= 1) return
  activeIndex.value = (activeIndex.value + 1) % length
  startTimer()
}

function goPrevious() {
  const length = validSlides.value.length
  if (length <= 1) return
  activeIndex.value = (activeIndex.value - 1 + length) % length
  startTimer()
}

function handlePointerDown(event) {
  if (event.pointerType === 'mouse' && event.button !== 0) return
  if (event.target.closest('button')) {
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
  if (Math.abs(delta) >= 40) {
    if (delta > 0) goNext()
    else goPrevious()
    return
  }
  if (Math.abs(delta) <= 6) goNext()
}

function handlePointerCancel() {
  pointerStartX = null
}

function handleTilt(event) {
  if (event.pointerType === 'touch') return
  const gallery = event.currentTarget
  const rect = gallery.getBoundingClientRect()
  const x = (event.clientX - rect.left) / rect.width - 0.5
  const y = (event.clientY - rect.top) / rect.height - 0.5
  gallery.style.setProperty('--rotate-y', `${(x * 26).toFixed(2)}deg`)
  gallery.style.setProperty('--rotate-x', `${(-y * 26).toFixed(2)}deg`)
  gallery.style.setProperty('--glare-x', `${((x + 0.5) * 100).toFixed(1)}%`)
  gallery.style.setProperty('--glare-y', `${((y + 0.5) * 100).toFixed(1)}%`)
}

function resetTilt(event) {
  const gallery = event.currentTarget
  gallery.style.setProperty('--rotate-y', '0deg')
  gallery.style.setProperty('--rotate-x', '0deg')
}

function preloadNext(index) {
  const length = validSlides.value.length
  if (length <= 1) return
  const next = validSlides.value[(index + 1) % length]
  if (next) {
    const image = new Image()
    image.src = next.url
  }
}

watch(activeIndex, (index) => {
  preloadNext(index)
})

onMounted(() => {
  preloadNext(activeIndex.value)
  startTimer()
})
onBeforeUnmount(stopTimer)

watch(
  () => validSlides.value.length,
  (length) => {
    if (!length) {
      activeIndex.value = 0
      stopTimer()
      return
    }
    if (activeIndex.value >= length) activeIndex.value = 0
    preloadNext(activeIndex.value)
    startTimer()
  }
)
</script>

<style scoped>
.home-gallery {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  isolation: isolate;
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: 32px;
  background: linear-gradient(
    135deg,
    rgba(255, 255, 255, 0.34),
    rgba(255, 255, 255, 0.18)
  );
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.35),
    0 16px 40px rgba(18, 38, 63, 0.2);
  -webkit-backdrop-filter: blur(20px) saturate(1.25);
  backdrop-filter: blur(20px) saturate(1.25);
  touch-action: pan-y;
  user-select: none;
  cursor: grab;
  transform: perspective(900px) rotateX(var(--rotate-x, 0deg))
    rotateY(var(--rotate-y, 0deg)) translateY(var(--lift, 0px));
  transition: transform 0.16s ease, box-shadow 0.2s ease, border-color 0.2s ease;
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
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease;
}
.home-gallery:hover::after {
  opacity: 1;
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
  transition: transform 1s ease;
}
.gallery-fade-enter-active,
.gallery-fade-leave-active {
  transition: opacity 0.45s ease, filter 0.45s ease, transform 0.45s ease;
}
.gallery-fade-enter-active {
  transition-delay: 0.1s;
}
.gallery-fade-enter-from,
.gallery-fade-leave-to {
  opacity: 0;
  filter: blur(10px);
  transform: scale(1.015);
}
@media (hover: hover) {
  .home-gallery:hover .gallery-image {
    transform: scale(1.04);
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
  color: rgba(255, 255, 255, 0.78);
  font-size: 13px;
  text-align: center;
}
.gallery-dots {
  position: absolute;
  right: 18px;
  bottom: 14px;
  z-index: 4;
  display: flex;
  align-items: center;
  gap: 6px;
}
.gallery-dot {
  width: 7px;
  height: 7px;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.58);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.35);
  cursor: pointer;
  transition: width 0.25s ease, background 0.25s ease;
}
.gallery-dot.active {
  width: 20px;
  border-radius: 999px;
  background: #fff;
}
.gallery-dot:focus-visible {
  outline: 2px solid #a6dfff;
  outline-offset: 3px;
}
@media (max-width: 900px) {
  .home-gallery {
    border-radius: 24px;
  }
}
</style>
