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
        <!-- 当前照片模糊压暗后铺满背景，玻璃按钮才有东西可以透出来。 -->
        <Transition name="ambient">
          <img
            :key="photo.id"
            class="viewer-ambient"
            :src="mediaUrl(photo.url, 160)"
            alt=""
            draggable="false"
          />
        </Transition>

        <div class="viewer-bar" @click.self="close">
          <span class="viewer-count" aria-live="polite">{{ index + 1 }} / {{ photos.length }}</span>
          <div v-liquid class="liquid viewer-tools">
            <a
              class="icon-btn"
              :href="photo.url"
              target="_blank"
              rel="noopener"
              aria-label="查看原图"
              title="查看原图"
            >
              <AppIcon name="external" :size="20" />
            </a>
            <button
              type="button"
              class="icon-btn"
              aria-label="关闭大图"
              title="关闭"
              @click="close"
            >
              <AppIcon name="close" :size="20" />
            </button>
          </div>
        </div>

        <figure class="viewer-figure" @click.self="close">
          <div v-if="state === 'error'" class="viewer-state" role="alert">
            <span>这张照片加载失败。</span>
            <button type="button" class="btn btn-secondary" @click="retry">重试</button>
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

        <div v-if="photos.length > 1" class="viewer-steps" @click.self="close">
          <button
            v-liquid
            type="button"
            class="icon-btn liquid viewer-prev"
            aria-label="上一张"
            @click="step(-1)"
          >
            <AppIcon name="chevron-left" :size="22" />
          </button>
          <button
            v-liquid
            type="button"
            class="icon-btn liquid viewer-next"
            aria-label="下一张"
            @click="step(1)"
          >
            <AppIcon name="chevron-right" :size="22" />
          </button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useDialogFocus } from '../../composables/useDialogFocus.js'
import { mediaUrl } from '../../utils/media.js'
import AppIcon from '../ui/AppIcon.vue'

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
  --control: 44px;
  position: fixed;
  inset: 0;
  z-index: 100;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  outline: none;
  background: #05070b;
  color: var(--text-1);
  /* 左右滑动用来换图，双指缩放仍交给浏览器。 */
  touch-action: pinch-zoom;
}
.viewer-bar {
  display: flex;
  flex: none;
  align-items: center;
  gap: var(--sp-1);
  padding: var(--sp-3) var(--sp-4);
}
.viewer-ambient {
  position: absolute;
  inset: -10%;
  width: 120%;
  max-width: none;
  height: 120%;
  object-fit: cover;
  filter: blur(56px) brightness(0.3) saturate(1.3);
  pointer-events: none;
}
.ambient-enter-active,
.ambient-leave-active {
  transition: opacity var(--dur-3) ease;
}
.ambient-enter-from,
.ambient-leave-to {
  opacity: 0;
}
.viewer-bar,
.viewer-figure {
  position: relative;
}
.viewer-tools {
  display: flex;
  border-radius: var(--r-full);
}
.viewer .icon-btn {
  border-radius: var(--r-full);
  color: var(--text-1);
}
.viewer-count {
  margin-right: auto;
  color: var(--text-1);
  font-size: 14px;
  font-variant-numeric: tabular-nums;
}
.viewer-figure {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  min-height: 0;
  margin: 0;
  /* 下方留出和顶栏一样的高度，照片正好居中。 */
  padding: 0 80px 68px;
}
.viewer-image {
  max-width: 100%;
  max-height: 100%;
  border-radius: var(--r-sm);
  object-fit: contain;
  user-select: none;
  animation: photo-from-origin var(--dur-3) var(--ease) both;
}
.viewer-image.from-next {
  --shift: 32px;
  animation-name: photo-slide;
}
.viewer-image.from-prev {
  --shift: -32px;
  animation-name: photo-slide;
}
@keyframes photo-from-origin {
  from {
    opacity: 0;
    transform: translate(var(--from-x, 0), var(--from-y, 0)) scale(0.2);
  }
}
@keyframes photo-slide {
  from {
    opacity: 0;
    transform: translateX(var(--shift));
  }
}
.viewer-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--sp-4);
  color: var(--text-2);
  font-size: 14px;
}
/* 延迟出现，加载很快时不闪。 */
.viewer-state.is-loading {
  position: absolute;
  animation: state-in var(--dur-3) ease 250ms both;
}
@keyframes state-in {
  from {
    opacity: 0;
  }
}
.viewer-spinner {
  width: 24px;
  height: 24px;
  border: 2px solid var(--line-strong);
  border-top-color: var(--text-1);
  border-radius: 50%;
  animation: viewer-spin 0.8s linear infinite;
}
@keyframes viewer-spin {
  to {
    transform: rotate(360deg);
  }
}
/* 宽屏时前后按钮在照片两侧，窄屏时在底部，拇指够得到。 */
.viewer-prev,
.viewer-next {
  position: absolute;
  top: 50%;
  margin-top: -22px;
}
.viewer-prev {
  left: var(--sp-4);
}
.viewer-next {
  right: var(--sp-4);
}
.viewer-enter-active,
.viewer-leave-active {
  transition: opacity var(--dur-2) ease;
}
.viewer-leave-active {
  pointer-events: none;
}
.viewer-enter-from,
.viewer-leave-to {
  opacity: 0;
}
@media (max-width: 768px) {
  .viewer-bar {
    padding: var(--sp-2) var(--sp-2) var(--sp-2) var(--sp-4);
  }
  .viewer-figure {
    padding: 0 0 var(--sp-2);
  }
  .viewer-image {
    border-radius: 0;
  }
  .viewer-steps {
    display: flex;
    flex: none;
    justify-content: center;
    gap: var(--sp-6);
    padding: var(--sp-2) 0 calc(var(--sp-4) + env(safe-area-inset-bottom));
  }
  .viewer-prev,
  .viewer-next {
    position: static;
    margin-top: 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  .viewer-image,
  .viewer-state.is-loading {
    animation: none;
  }
  .viewer-spinner {
    animation-duration: 2.4s;
  }
  .viewer-enter-active,
  .viewer-leave-active,
  .ambient-enter-active,
  .ambient-leave-active {
    transition: none;
  }
}
</style>
