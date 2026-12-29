<template>
  <Teleport to="body">
    <Transition name="viewer">
      <div
        v-if="open"
        ref="panel"
        class="viewer"
        role="dialog"
        aria-modal="true"
        aria-label="照片大图"
        tabindex="-1"
        @click.self="close"
        @keydown.left.prevent="step(-1)"
        @keydown.right.prevent="step(1)"
        @pointerdown="startSwipe"
        @pointerup="endSwipe"
      >
        <!-- 用当前照片的小图做环境光，换图时交叉淡入。 -->
        <div class="viewer-ambient" aria-hidden="true">
          <Transition name="ambient">
            <img :key="photo.id" :src="mediaUrl(photo.url, 160)" alt="" />
          </Transition>
        </div>

        <button
          type="button"
          class="viewer-round viewer-close"
          aria-label="关闭大图"
          @click="close"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M6 6l12 12M18 6L6 18" />
          </svg>
        </button>

        <figure class="viewer-figure" @click.self="close">
          <div v-if="state === 'error'" class="viewer-state" role="alert">
            <span>这张照片加载失败。</span>
            <button type="button" class="viewer-button" @click="retry">重试</button>
          </div>
          <template v-else>
            <p v-if="state === 'loading'" class="viewer-state is-loading" role="status">
              <span class="viewer-spinner" aria-hidden="true"></span>
              正在加载照片……
            </p>
            <img
              v-show="state === 'ready'"
              :key="`${photo.id}-${attempt}`"
              class="viewer-image"
              :class="`from-${entrance}`"
              :style="originStyle"
              :src="mediaUrl(photo.url, 1600)"
              :alt="photo.alt || `第 ${index + 1} 张照片`"
              draggable="false"
              @load="handleReady"
              @error="state = 'error'"
            />
          </template>
        </figure>

        <div class="viewer-bar">
          <button
            v-if="photos.length > 1"
            type="button"
            class="viewer-round viewer-prev"
            aria-label="上一张"
            @click="step(-1)"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M14.5 5.5L8 12l6.5 6.5" />
            </svg>
          </button>
          <span class="viewer-count" aria-live="polite">
            {{ index + 1 }} / {{ photos.length }}
          </span>
          <button
            v-if="photos.length > 1"
            type="button"
            class="viewer-round viewer-next"
            aria-label="下一张"
            @click="step(1)"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M9.5 5.5L16 12l-6.5 6.5" />
            </svg>
          </button>
          <a class="viewer-button" :href="photo.url" target="_blank" rel="noopener">
            查看原图
          </a>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useDialogFocus } from '../../composables/useDialogFocus.js'
import { mediaUrl } from '../../utils/media.js'

const SWIPE_DISTANCE = 48

const props = defineProps({
  // [{ id, url, alt }]
  photos: { type: Array, required: true },
  // 当前照片的序号，-1 表示关闭。
  index: { type: Number, default: -1 },
  // 点击处的元素位置（DOMRect），打开时照片从这里放大。
  origin: { type: Object, default: null }
})
const emit = defineEmits(['update:index'])

const panel = ref(null)
const state = ref('loading')
const attempt = ref(0)
// 照片出现的方向：origin 从点击处放大，next / prev 从两侧滑入。
const entrance = ref('origin')
let swipe = null

const photo = computed(() => props.photos[props.index] || null)
const open = computed(() => Boolean(photo.value))
const originStyle = computed(() => {
  if (entrance.value !== 'origin' || !props.origin) return null
  const { left, top, width, height } = props.origin
  return {
    '--from-x': `${Math.round(left + width / 2 - window.innerWidth / 2)}px`,
    '--from-y': `${Math.round(top + height / 2 - window.innerHeight / 2)}px`
  }
})

useDialogFocus(open, panel, { onClose: close })

watch(
  () => photo.value?.id,
  (_id, previous) => {
    state.value = 'loading'
    if (previous === undefined) entrance.value = 'origin'
  },
  { flush: 'sync' }
)

function close() {
  emit('update:index', -1)
}

/** 到头后从另一端继续；只有一张时不动。 */
function step(offset) {
  const total = props.photos.length
  if (total < 2) return
  entrance.value = offset > 0 ? 'next' : 'prev'
  emit('update:index', (props.index + offset + total) % total)
}

function handleReady() {
  state.value = 'ready'
  // 提前取前后两张，翻页时不用等。
  const total = props.photos.length
  if (total < 2) return
  for (const offset of [1, -1]) {
    const next = props.photos[(props.index + offset + total) % total]
    if (next) new Image().src = mediaUrl(next.url, 1600)
  }
}

function retry() {
  attempt.value += 1
  state.value = 'loading'
  // 重试按钮随即消失，把焦点留在弹窗里。
  panel.value?.focus()
}

function startSwipe(event) {
  swipe =
    event.pointerType === 'touch' && event.isPrimary
      ? { x: event.clientX, y: event.clientY }
      : null
}

function endSwipe(event) {
  if (!swipe) return
  const dx = event.clientX - swipe.x
  const dy = event.clientY - swipe.y
  swipe = null
  if (Math.abs(dx) > SWIPE_DISTANCE && Math.abs(dx) > Math.abs(dy) * 1.5) {
    step(dx < 0 ? 1 : -1)
  }
}
</script>

<style scoped>
.viewer {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 18px;
  box-sizing: border-box;
  padding: 40px 104px 24px;
  overflow: hidden;
  background: #04070f;
  color: #fff;
  /* 左右滑动用来换图，双指缩放仍交给浏览器。 */
  touch-action: pinch-zoom;
}
.viewer:focus {
  outline: none;
}
.viewer-ambient {
  position: absolute;
  inset: 0;
  opacity: 0.5;
  pointer-events: none;
}
.viewer-ambient img {
  position: absolute;
  inset: -12%;
  width: 124%;
  height: 124%;
  object-fit: cover;
  filter: blur(64px) saturate(1.4) brightness(0.62);
}
.ambient-enter-active,
.ambient-leave-active {
  transition: opacity 0.6s ease;
}
.ambient-enter-from,
.ambient-leave-to {
  opacity: 0;
}
.viewer-figure {
  position: relative;
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 0;
  margin: 0;
}
.viewer-image {
  display: block;
  max-width: 100%;
  max-height: 100%;
  border-radius: 16px;
  box-shadow:
    0 30px 90px rgba(0, 0, 0, 0.55),
    0 0 0 1px rgba(255, 255, 255, 0.12);
  object-fit: contain;
  user-select: none;
  animation: photo-from-origin 0.5s var(--ease-out) both;
}
.viewer-image.from-next {
  --shift: 56px;
  animation-name: photo-slide;
}
.viewer-image.from-prev {
  --shift: -56px;
  animation-name: photo-slide;
}
@keyframes photo-from-origin {
  from {
    opacity: 0;
    transform: translate(var(--from-x, 0), var(--from-y, 0)) scale(0.16);
  }
  40% {
    opacity: 1;
  }
}
@keyframes photo-slide {
  from {
    opacity: 0;
    transform: translateX(var(--shift)) scale(0.97);
  }
}
.viewer-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
  margin: 0;
  color: rgba(255, 255, 255, 0.86);
  font-size: 14px;
}
/* 延迟出现，加载很快时不闪。 */
.viewer-state.is-loading {
  position: absolute;
  animation: state-in 0.3s ease 0.25s both;
}
@keyframes state-in {
  from {
    opacity: 0;
  }
}
.viewer-spinner {
  width: 30px;
  height: 30px;
  border: 2px solid rgba(255, 255, 255, 0.22);
  border-top-color: #7dd3fc;
  border-radius: 50%;
  animation: viewer-spin 0.8s linear infinite;
}
@keyframes viewer-spin {
  to {
    transform: rotate(360deg);
  }
}
.viewer-bar {
  position: relative;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  gap: 14px;
}
.viewer-count {
  min-width: 64px;
  color: rgba(255, 255, 255, 0.86);
  font-family: var(--font-mono);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  text-align: center;
  white-space: nowrap;
}
.viewer-round {
  display: grid;
  width: 48px;
  height: 48px;
  flex: none;
  padding: 0;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, 0.22);
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
  cursor: pointer;
  transition:
    background 0.2s ease,
    scale 0.3s var(--ease-spring),
    rotate 0.4s var(--ease-out);
}
.viewer-round:hover {
  background: rgba(255, 255, 255, 0.22);
  scale: 1.08;
}
.viewer-round:active {
  scale: 0.94;
}
.viewer-round svg {
  width: 22px;
  height: 22px;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.8;
}
.viewer-close {
  position: absolute;
  top: 26px;
  right: 30px;
  z-index: 1;
}
.viewer-close:hover {
  rotate: 90deg;
}
/* 宽屏时前后按钮放在照片两侧。 */
@media (min-width: 769px) {
  .viewer-prev,
  .viewer-next {
    position: fixed;
    top: 50%;
    margin-top: -24px;
  }
  .viewer-prev {
    left: 30px;
  }
  .viewer-next {
    right: 30px;
  }
}
.viewer-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  min-height: 44px;
  padding: 0 18px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
  font-size: 13px;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: background 0.2s ease;
}
.viewer-button:hover {
  background: rgba(255, 255, 255, 0.22);
}
.viewer-round:focus-visible,
.viewer-button:focus-visible {
  outline: 2px solid #7dd3fc;
  outline-offset: 2px;
}
.viewer-enter-active {
  transition: opacity 0.3s ease;
}
.viewer-leave-active {
  transition: opacity 0.26s ease;
  pointer-events: none;
}
.viewer-leave-active .viewer-image {
  scale: 0.92;
  transition: scale 0.26s ease;
}
.viewer-enter-from,
.viewer-leave-to {
  opacity: 0;
}
@media (max-width: 768px) {
  .viewer {
    padding: 72px 12px 18px;
  }
  .viewer-close {
    top: 14px;
    right: 14px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .viewer-image,
  .viewer-state.is-loading {
    animation: none;
  }
  .viewer-enter-active,
  .viewer-leave-active,
  .ambient-enter-active,
  .ambient-leave-active,
  .viewer-leave-active .viewer-image,
  .viewer-round,
  .viewer-button {
    transition: none;
  }
  .viewer-leave-active .viewer-image,
  .viewer-round:hover,
  .viewer-round:active {
    scale: 1;
  }
  .viewer-close:hover {
    rotate: none;
  }
}
</style>
