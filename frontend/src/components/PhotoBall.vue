<template>
  <div
    ref="viewport"
    class="photo-ball-viewport"
    :class="{ dragging: isDragging }"
    role="group"
    aria-label="照片球，可用方向键旋转"
    :style="{ '--count-scale': countScale }"
    @pointerdown="handlePointerDown"
    @pointerover="updateHover"
    @pointerleave="hovering = false"
    @keydown="handleKeydown"
  >
    <div ref="ball" class="photo-ball">
      <button
        v-for="item in positionedItems"
        :key="item.id"
        :ref="(element) => setItemElement(item.id, element)"
        type="button"
        class="ball-item"
        :class="{ 'is-back': backfaceIds.has(item.id) }"
        :style="{ transform: item.transform }"
        :tabindex="backfaceIds.has(item.id) ? -1 : 0"
        :aria-label="`查看${item.alt || '照片'}`"
        @click="handleItemClick(item, $event)"
      >
        <img
          v-if="!broken.has(item.id)"
          :src="item.url"
          alt=""
          draggable="false"
          loading="lazy"
          decoding="async"
          @error="broken.add(item.id)"
        />
        <AppIcon v-else name="photo" :size="24" />
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { motionReduced } from '../utils/motion.js'
import AppIcon from './ui/AppIcon.vue'

const props = defineProps({
  images: { type: Array, default: () => [] },
  // 打开大图时停下，既不分散注意力也不占用显卡。
  paused: { type: Boolean, default: false }
})

const emit = defineEmits(['select'])

const viewport = ref(null)
const ball = ref(null)
const radius = ref(280)
const backfaceIds = ref(new Set())
const isDragging = ref(false)
const broken = reactive(new Set())

const KEY_STEP = 12
// 自动旋转的速度（度/帧），以及刚进入页面时的速度：先快后慢地停到自动旋转。
const AUTO_SPEED = 0.05
const ENTER_SPEED = 1.5
// 手停下超过这个时间再松开，就不再有惯性。
const FLICK_WINDOW = 80
// 惯性结束后，过一会儿重新开始自动旋转。
const RESUME_DELAY = 2500
const BACK_OPACITY = 0.16
// 深度（0 最远，1 最近）超过它就完全不透明，前面的照片不会透出后面的。
const SOLID_DEPTH = 0.82

let angleX = 0
let angleY = 0
let velX = 0
let velY = 0
let autoSpeed = ENTER_SPEED
let resumeAt = 0
let hovering = false
let drag = null
let rafId = 0
let lastFrame = 0
let resizeObserver = null
let suppressClick = false
let suppressTimer = 0
const itemElements = new Map()

// 照片少时放大一些，多时缩小一些，保持球面的疏密。
const countScale = computed(() => {
  const count = Math.max(props.images.length, 1)
  return Math.min(1.5, Math.max(0.72, Math.sqrt(36 / count))).toFixed(3)
})

const positionedItems = computed(() => {
  const images = props.images || []
  const total = images.length
  const radiusValue = radius.value
  const goldenAngle = Math.PI * (3 - Math.sqrt(5))
  return images.map((image, index) => {
    const y = total ? 1 - (2 * (index + 0.5)) / total : 0
    const radiusAtY = Math.sqrt(Math.max(1 - y * y, 0.01))
    const theta = goldenAngle * index
    const x = Math.cos(theta) * radiusAtY
    const z = Math.sin(theta) * radiusAtY
    const yaw = (Math.atan2(x, z) * 180) / Math.PI
    const pitch = (Math.atan2(y, Math.sqrt(x * x + z * z)) * 180) / Math.PI
    return {
      ...image,
      x,
      y,
      z,
      transform:
        `translate3d(${x * radiusValue}px, ${y * radiusValue}px, ${z * radiusValue}px)` +
        ` rotateY(${yaw}deg) rotateX(${-pitch}deg) translate(-50%, -50%)`
    }
  })
})

function updateRadius() {
  const element = viewport.value
  if (!element) return
  radius.value = Math.min(element.clientWidth, element.clientHeight) / 2.4
}

/** 开始时让中间那张照片朝前：照片很少、又不自动旋转时，画面不会是空的。 */
function faceMiddle() {
  const item = positionedItems.value[Math.floor(props.images.length / 2)]
  if (item) angleY = (-Math.atan2(item.x, item.z) * 180) / Math.PI
}

function setItemElement(id, element) {
  if (element) itemElements.set(id, element)
  else itemElements.delete(id)
}

/** 离观众越远越淡；背面的照片不能点击，也不进入键盘顺序。 */
function updateDepth() {
  if (!positionedItems.value.length) {
    if (backfaceIds.value.size) backfaceIds.value = new Set()
    return
  }
  const ax = (-angleX * Math.PI) / 180
  const ay = (angleY * Math.PI) / 180
  const cosX = Math.cos(ax)
  const sinX = Math.sin(ax)
  const cosY = Math.cos(ay)
  const sinY = Math.sin(ay)
  const next = new Set()
  for (const item of positionedItems.value) {
    const zAfterX = item.y * sinX + item.z * cosX
    const viewZ = -item.x * sinY + zAfterX * cosY
    if (viewZ < 0) next.add(item.id)
    const near = Math.min(1, (viewZ + 1) / 2 / SOLID_DEPTH)
    const depth = BACK_OPACITY + (1 - BACK_OPACITY) * near ** 1.8
    const opacity = String(Math.round(depth * 100) / 100)
    const element = itemElements.get(item.id)
    if (element && element.style.opacity !== opacity) element.style.opacity = opacity
  }
  if (
    next.size !== backfaceIds.value.size ||
    [...next].some((id) => !backfaceIds.value.has(id))
  ) {
    backfaceIds.value = next
  }
}

function render() {
  if (ball.value) {
    ball.value.style.transform =
      `translate(-50%, -50%) rotateY(${angleY}deg) rotateX(${-angleX}deg)`
  }
  updateDepth()
}

// 自动旋转或松手后的惯性。用户要求减少动态效果时两者都没有，拖动仍然可用。
function isMoving() {
  return !(props.paused || motionReduced.value || isDragging.value)
}

function animate(now) {
  rafId = 0
  if (isMoving()) {
    const dt = lastFrame ? Math.min((now - lastFrame) / 1000, 0.05) : 1 / 60
    const frameScale = dt * 60
    const friction = Math.pow(0.98, frameScale)
    angleX += velX * frameScale
    angleY += velY * frameScale
    velX = Math.abs(velX) < 0.002 ? 0 : velX * friction
    velY = Math.abs(velY) < 0.002 ? 0 : velY * friction
    if (velX || velY) resumeAt = now + RESUME_DELAY
    // 鼠标停在照片上时慢慢停住，方便点击。
    const target = hovering || now < resumeAt ? 0 : AUTO_SPEED
    autoSpeed += (target - autoSpeed) * (1 - Math.pow(0.965, frameScale))
    angleY += autoSpeed * frameScale
  }
  render()
  const moving = isMoving()
  lastFrame = moving ? now : 0
  if (moving) schedule()
}

// 只在画面需要变化时请求下一帧；拖动、看大图时由事件触发，页面不可见时浏览器会暂停。
function schedule() {
  if (!rafId) rafId = requestAnimationFrame(animate)
}

/** 旋转并返回实际增量；球翻到背面时上下方向需要反过来。 */
function rotate(deltaX, deltaY) {
  const signY = Math.cos((angleY * Math.PI) / 180) >= 0 ? 1 : -1
  angleX += deltaX * signY
  angleY += deltaY
  schedule()
  return { x: deltaX * signY, y: deltaY }
}

function handleKeydown(event) {
  const step = {
    ArrowLeft: [0, -KEY_STEP],
    ArrowRight: [0, KEY_STEP],
    ArrowUp: [-KEY_STEP, 0],
    ArrowDown: [KEY_STEP, 0]
  }[event.key]
  if (!step) return
  event.preventDefault()
  stopMotion()
  rotate(...step)
}

function stopMotion() {
  velX = 0
  velY = 0
  autoSpeed = 0
  resumeAt = performance.now() + RESUME_DELAY
}

function updateHover(event) {
  hovering = event.pointerType === 'mouse' && Boolean(event.target.closest('.ball-item'))
}

function handlePointerDown(event) {
  if (event.pointerType === 'mouse' && event.button !== 0) return
  drag = {
    pointerId: event.pointerId,
    startX: event.clientX,
    startY: event.clientY,
    lastX: event.clientX,
    lastY: event.clientY,
    lastTime: event.timeStamp,
    moved: false
  }
  isDragging.value = true
  stopMotion()
  suppressClick = false
  if (suppressTimer) {
    window.clearTimeout(suppressTimer)
    suppressTimer = 0
  }
  window.addEventListener('pointermove', handlePointerMove)
  window.addEventListener('pointerup', handlePointerUp)
  window.addEventListener('pointercancel', handlePointerUp)
}

function handlePointerMove(event) {
  if (!drag || event.pointerId !== drag.pointerId) return
  const totalMove = Math.hypot(
    event.clientX - drag.startX,
    event.clientY - drag.startY
  )
  if (totalMove >= 4) drag.moved = true
  if (drag.moved) {
    const dx = event.clientX - drag.lastX
    const dy = event.clientY - drag.lastY
    // 按球的大小换算角度，照片大致跟着手指走。
    const ratio = 42 / Math.max(radius.value, 120)
    const delta = rotate(dy * ratio, dx * ratio)
    // 事件频率因设备而异，统一折算成每帧的速度。
    const frames = Math.max((event.timeStamp - drag.lastTime) / (1000 / 60), 0.25)
    velX = velX * 0.6 + (delta.x / frames) * 0.4
    velY = velY * 0.6 + (delta.y / frames) * 0.4
  }
  drag.lastTime = event.timeStamp
  drag.lastX = event.clientX
  drag.lastY = event.clientY
}

function removeWindowListeners() {
  window.removeEventListener('pointermove', handlePointerMove)
  window.removeEventListener('pointerup', handlePointerUp)
  window.removeEventListener('pointercancel', handlePointerUp)
}

function handlePointerUp(event) {
  if (!drag || event.pointerId !== drag.pointerId) return
  if (drag.moved) {
    suppressClick = true
    suppressTimer = window.setTimeout(() => {
      suppressClick = false
      suppressTimer = 0
    }, 80)
  }
  if (motionReduced.value || event.timeStamp - drag.lastTime > FLICK_WINDOW) stopMotion()
  drag = null
  isDragging.value = false
  removeWindowListeners()
  schedule()
}

function handleItemClick(item, event) {
  if (suppressClick) {
    suppressClick = false
    if (suppressTimer) {
      window.clearTimeout(suppressTimer)
      suppressTimer = 0
    }
    return
  }
  emit('select', item, event.currentTarget.getBoundingClientRect())
}

watch([positionedItems, motionReduced, () => props.paused], schedule, {
  flush: 'post'
})

onMounted(() => {
  updateRadius()
  faceMiddle()
  resizeObserver = new ResizeObserver(updateRadius)
  if (viewport.value) resizeObserver.observe(viewport.value)
  schedule()
})

onBeforeUnmount(() => {
  cancelAnimationFrame(rafId)
  removeWindowListeners()
  resizeObserver?.disconnect()
  if (suppressTimer) window.clearTimeout(suppressTimer)
})
</script>

<style scoped>
.photo-ball-viewport {
  --size: clamp(56px, 11vmin, 128px);
  position: relative;
  width: min(90vmin, 1000px);
  height: min(90vmin, 1000px);
  max-width: 100vw;
  perspective: 1000px;
  cursor: grab;
  touch-action: none;
  user-select: none;
}
.photo-ball-viewport.dragging {
  cursor: grabbing;
}
.photo-ball {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
  transform-origin: center center;
  will-change: transform;
  transform: translate(-50%, -50%);
}
.ball-item {
  position: absolute;
  top: 50%;
  left: 50%;
  width: calc(var(--size) * var(--count-scale, 1));
  height: calc(var(--size) * var(--count-scale, 1));
  padding: 0;
  border: none;
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text-3);
  cursor: pointer;
  transform-origin: 0 0;
  will-change: transform, opacity;
}
.ball-item img {
  width: 100%;
  height: 100%;
  border-radius: inherit;
  object-fit: cover;
  box-shadow: 0 10px 28px rgba(3, 6, 18, 0.5);
}
.ball-item > * {
  transition: scale var(--dur-2) var(--ease);
}
/* 照片边缘的一圈受光，悬停时更亮。 */
.ball-item::after {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.12);
  content: '';
  pointer-events: none;
  transition:
    scale var(--dur-2) var(--ease),
    box-shadow var(--dur-2) ease;
}
.ball-item:hover > *,
.ball-item:hover::after {
  scale: 1.1;
}
.ball-item:hover::after {
  box-shadow: inset 0 0 0 1.5px rgba(255, 255, 255, 0.7);
}
.ball-item .app-icon {
  margin: auto;
}
.ball-item.is-back {
  pointer-events: none;
}
.ball-item:focus-visible {
  outline-offset: 3px;
}
@media (max-width: 768px) {
  .photo-ball-viewport {
    --size: clamp(52px, 15.5vmin, 96px);
    width: min(100vmin, 640px);
    height: min(100vmin, 640px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .ball-item > *,
  .ball-item::after {
    transition: none;
  }
}
</style>
