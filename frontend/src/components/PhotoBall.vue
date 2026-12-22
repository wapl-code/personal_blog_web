<template>
  <div
    ref="viewport"
    class="photo-ball-viewport"
    :class="{ dragging: isDragging }"
    @pointerdown="handlePointerDown"
  >
    <div ref="ball" class="photo-ball">
      <button
        v-for="item in positionedItems"
        :key="item.id"
        type="button"
        class="ball-item"
        :class="{ 'is-back': backfaceIds.has(item.id) }"
        :style="{ transform: item.transform }"
        :aria-label="`查看照片：${item.alt || '照片'}`"
        @click="handleItemClick(item)"
      >
        <img
          :src="item.url"
          :alt="item.alt"
          draggable="false"
          loading="lazy"
          decoding="async"
        />
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  images: { type: Array, default: () => [] }
})

const emit = defineEmits(['select'])

const viewport = ref(null)
const ball = ref(null)
const radius = ref(280)
const backfaceIds = ref(new Set())
const isDragging = ref(false)

let angleX = 0
let angleY = 0
let velX = 0
let velY = 0
let userHasInteracted = false
let drag = null
let rafId = 0
let lastFrame = 0
let resizeObserver = null
let suppressClick = false
let suppressTimer = 0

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

function updateBackfaces() {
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
  }
  if (
    next.size !== backfaceIds.value.size ||
    [...next].some((id) => !backfaceIds.value.has(id))
  ) {
    backfaceIds.value = next
  }
}

function animate(now) {
  const dt = lastFrame ? Math.min((now - lastFrame) / 1000, 0.05) : 1 / 60
  lastFrame = now
  const frameScale = dt * 60

  if (!isDragging.value) {
    if (!userHasInteracted) {
      angleY += 0.05 * frameScale
    } else {
      angleX += velX * frameScale
      angleY += velY * frameScale
      const friction = Math.pow(0.98, frameScale)
      velX *= friction
      velY *= friction
      if (Math.abs(velX) < 0.0001) velX = 0
      if (Math.abs(velY) < 0.0001) velY = 0
    }
  }

  if (ball.value) {
    ball.value.style.transform =
      `translate(-50%, -50%) rotateY(${angleY}deg) rotateX(${-angleX}deg)`
  }
  updateBackfaces()
  rafId = requestAnimationFrame(animate)
}

function handlePointerDown(event) {
  if (event.pointerType === 'mouse' && event.button !== 0) return
  drag = {
    pointerId: event.pointerId,
    startX: event.clientX,
    startY: event.clientY,
    lastX: event.clientX,
    lastY: event.clientY,
    moved: false
  }
  isDragging.value = true
  userHasInteracted = true
  velX = 0
  velY = 0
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
    const signY = Math.cos((angleY * Math.PI) / 180) >= 0 ? 1 : -1
    const dAngleX = dy * 0.08 * signY
    const dAngleY = dx * 0.08
    angleX += dAngleX
    angleY += dAngleY
    velX = velX * 0.6 + dAngleX * 0.4
    velY = velY * 0.6 + dAngleY * 0.4
  }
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
  drag = null
  isDragging.value = false
  removeWindowListeners()
}

function handleItemClick(item) {
  if (suppressClick) {
    suppressClick = false
    if (suppressTimer) {
      window.clearTimeout(suppressTimer)
      suppressTimer = 0
    }
    return
  }
  emit('select', item)
}

watch(
  () => props.images,
  () => {
    window.requestAnimationFrame(() => updateBackfaces())
  }
)

onMounted(() => {
  updateRadius()
  resizeObserver = new ResizeObserver(() => {
    updateRadius()
  })
  if (viewport.value) resizeObserver.observe(viewport.value)
  lastFrame = performance.now()
  rafId = requestAnimationFrame(animate)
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
  position: relative;
  width: min(78vmin, 760px);
  height: min(78vmin, 760px);
  max-width: 100vw;
  max-height: 100vh;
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
  width: clamp(44px, 7.2vmin, 84px);
  height: clamp(44px, 7.2vmin, 84px);
  margin: 0;
  padding: 0;
  border: none;
  border-radius: 12px;
  background: transparent;
  color: inherit;
  cursor: pointer;
  transform-origin: 0 0;
  will-change: transform;
  transition: opacity 0.2s ease;
}
.ball-item img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  border: 2px solid rgba(255, 255, 255, 0.18);
  border-radius: 12px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  pointer-events: auto;
  transition:
    transform 0.25s ease,
    border-color 0.25s ease,
    box-shadow 0.25s ease;
}
.ball-item:hover {
  z-index: 10;
}
.ball-item:hover img {
  transform: scale(1.12);
  border-color: rgba(125, 211, 252, 0.75);
  box-shadow: 0 12px 30px rgba(56, 189, 248, 0.35);
}
.ball-item.is-back {
  opacity: 0.34;
  pointer-events: none;
}
.ball-item.is-back img {
  pointer-events: none;
}
.ball-item:focus-visible {
  outline: 2px solid #7dd3fc;
  outline-offset: 4px;
}
@media (max-width: 768px) {
  .photo-ball-viewport {
    width: min(84vmin, 600px);
    height: min(84vmin, 600px);
  }
  .ball-item {
    width: clamp(38px, 9vmin, 56px);
    height: clamp(38px, 9vmin, 56px);
    border-radius: 9px;
  }
  .ball-item img {
    border-width: 1.5px;
    border-radius: 9px;
  }
}
</style>
