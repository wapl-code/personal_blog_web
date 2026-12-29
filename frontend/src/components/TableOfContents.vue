<template>
  <nav class="toc" :class="{ 'toc-open': open }" aria-label="目录">
    <button
      type="button"
      class="toc-toggle"
      :aria-expanded="open"
      :aria-controls="listId"
      @click="open = !open"
    >
      <span>目录</span>
      <span class="toc-count">{{ items.length }} 节</span>
    </button>
    <p class="toc-title">目录</p>
    <ol :id="listId" ref="list">
      <li ref="marker" class="toc-marker" aria-hidden="true"></li>
      <li v-for="item in items" :key="item.id" :class="`toc-depth-${item.depth}`">
        <a
          :href="`#${item.id}`"
          :aria-current="item.id === activeId ? 'location' : undefined"
          @click="select($event, item.id)"
        >
          {{ item.text }}
        </a>
      </li>
    </ol>
  </nav>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'

const props = defineProps({
  // [{ id, text, depth }]，来自 renderMarkdownWithToc。
  items: { type: Array, required: true },
  scroller: { type: Object, default: null }
})
const emit = defineEmits(['select'])

const listId = useId()
const list = ref(null)
const marker = ref(null)
const open = ref(false)
const activeId = ref('')
let frame = 0
let resizes = null

async function select(event, id) {
  if (event.button || event.metaKey || event.ctrlKey || event.shiftKey) return
  event.preventDefault()
  // 手机上先收起目录，再按收起后的布局滚动。
  open.value = false
  await nextTick()
  emit('select', id)
}

function updateActive() {
  frame = 0
  if (!props.scroller) return
  const { scrollTop, scrollHeight, clientHeight } = props.scroller
  // 最后几节滚不到顶部，接近页尾时让判断线逐渐下移，它们也能轮到。
  const remaining = scrollHeight - clientHeight - scrollTop
  const shift = scrollTop > 0 ? Math.max(0, clientHeight * 0.7 - remaining) : 0
  const line = props.scroller.getBoundingClientRect().top + 96 + shift
  let current = ''
  for (const { id } of props.items) {
    const heading = document.getElementById(id)
    if (!heading || heading.getBoundingClientRect().top > line) break
    current = id
  }
  activeId.value = current
}

function scheduleUpdate() {
  if (!frame) frame = requestAnimationFrame(updateActive)
}

watch(
  () => props.scroller,
  (element, previous) => {
    previous?.removeEventListener('scroll', scheduleUpdate)
    element?.addEventListener('scroll', scheduleUpdate, { passive: true })
    scheduleUpdate()
  },
  { immediate: true, flush: 'post' }
)
watch(() => props.items, scheduleUpdate, { flush: 'post' })

/** 把滑块移到当前小节；目录折叠或没有当前小节时隐藏。 */
function moveMarker() {
  const link = list.value?.querySelector('[aria-current]')
  const box = marker.value
  if (!box) return
  if (!link?.offsetHeight) {
    box.style.opacity = '0'
    return
  }
  box.style.opacity = '1'
  box.style.height = `${link.offsetHeight}px`
  box.style.transform = `translateY(${link.offsetTop}px)`
}

onMounted(() => {
  if (typeof ResizeObserver === 'undefined') return
  resizes = new ResizeObserver(moveMarker)
  resizes.observe(list.value)
})

// 目录比屏幕长时，让当前小节保持可见。
watch(
  activeId,
  () => {
    moveMarker()
    const box = list.value
    const link = box?.querySelector('[aria-current]')
    if (!link) return
    const top = link.getBoundingClientRect().top - box.getBoundingClientRect().top
    if (top < 0 || top > box.clientHeight - link.offsetHeight) {
      box.scrollTop += top - box.clientHeight / 2
    }
  },
  { flush: 'post' }
)

onBeforeUnmount(() => {
  props.scroller?.removeEventListener('scroll', scheduleUpdate)
  cancelAnimationFrame(frame)
  resizes?.disconnect()
})
</script>

<style scoped>
/* 材质（底色、边框、阴影）来自 styles/reading.css 的 .reading-toc，与正文卡片一致。 */
.toc {
  overflow: hidden;
  color: #33475f;
  font-size: 13px;
}
.toc-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  min-height: 48px;
  padding: 0 18px;
  border: none;
  background: transparent;
  color: #12263f;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}
.toc-count {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: #53677e;
  font-size: 12px;
  font-weight: 400;
}
.toc-count::after {
  width: 7px;
  height: 7px;
  border-right: 1.6px solid currentColor;
  border-bottom: 1.6px solid currentColor;
  content: '';
  transform: translateY(-2px) rotate(45deg);
  transition: transform var(--dur-base) var(--ease-out);
}
.toc-open .toc-count::after {
  transform: translateY(2px) rotate(225deg);
}
.toc-title {
  display: none;
  margin: 0;
  padding: 22px 22px 10px;
  color: #12263f;
  font-size: 14px;
  font-weight: 600;
}
.toc ol {
  position: relative;
  display: none;
  max-height: 50vh;
  margin: 0;
  padding: 0 12px 14px;
  overflow-y: auto;
  list-style: none;
  scrollbar-width: thin;
  scrollbar-color: rgba(30, 58, 95, 0.25) transparent;
}
.toc-open ol {
  display: block;
  animation: toc-open 0.35s var(--ease-out);
}
@keyframes toc-open {
  from {
    opacity: 0;
    translate: 0 -8px;
  }
}
.toc-marker {
  position: absolute;
  top: 0;
  right: 12px;
  left: 12px;
  z-index: 0;
  border-radius: 10px;
  background: linear-gradient(90deg, rgba(99, 102, 241, 0.16), rgba(56, 189, 248, 0.08));
  opacity: 0;
  pointer-events: none;
  transition:
    transform 0.45s var(--ease-out),
    opacity 0.25s ease;
}
.toc-marker::before {
  position: absolute;
  top: 8px;
  bottom: 8px;
  left: 0;
  width: 3px;
  border-radius: 3px;
  background: linear-gradient(180deg, #38bdf8, #818cf8);
  content: '';
}
.toc a {
  position: relative;
  z-index: 1;
  display: block;
  padding: 8px 10px 8px 14px;
  border-radius: 10px;
  color: inherit;
  line-height: 1.5;
  overflow-wrap: anywhere;
  text-decoration: none;
  transition: color var(--dur-fast) ease;
}
.toc a:hover {
  color: #1d4ed8;
}
.toc a[aria-current] {
  color: #1e3a9f;
  font-weight: 600;
}
.toc a:focus-visible,
.toc-toggle:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: -2px;
}
.toc .toc-depth-1 a {
  padding-left: 28px;
  font-size: 12.5px;
}
.toc .toc-depth-2 a {
  padding-left: 42px;
  font-size: 12.5px;
}
/* 详情页把滚动容器命名为 reading：够宽时固定在侧边，否则折叠在正文上方。 */
@container reading (min-width: 900px) {
  .toc {
    position: sticky;
    top: 0;
    display: flex;
    flex-direction: column;
    max-height: calc(100vh - 92px);
  }
  .toc-toggle {
    display: none;
  }
  .toc-title {
    display: block;
  }
  .toc ol {
    display: block;
    max-height: none;
    animation: none;
  }
}
@media (max-width: 900px) {
  .toc a {
    padding-top: 10px;
    padding-bottom: 10px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .toc ol,
  .toc-open ol {
    animation: none;
  }
  .toc a,
  .toc-marker,
  .toc-count::after {
    transition: none;
  }
}
</style>
