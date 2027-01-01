<template>
  <nav v-tilt="0" class="toc" :class="{ 'toc-open': open }" aria-label="目录">
    <button
      type="button"
      class="toc-toggle"
      :aria-expanded="open"
      :aria-controls="listId"
      @click="open = !open"
    >
      <span>目录</span>
      <span class="toc-count">{{ items.length }} 节</span>
      <AppIcon class="toc-chevron" name="chevron-down" />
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
import AppIcon from './ui/AppIcon.vue'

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

/** 把竖线上的标记移到当前小节；目录折叠或没有当前小节时隐藏。 */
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
/* 窄屏：两条细线之间的一行，点开后展开列表。 */
.toc {
  position: relative;
  border-block: 1px solid var(--line);
  font-size: 14px;
}
.toc-toggle {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  width: 100%;
  min-height: 48px;
  padding: 0;
  border: none;
  background: transparent;
  color: var(--text-1);
  font-weight: var(--fw-medium);
  text-align: left;
}
.toc-toggle:focus-visible {
  outline-offset: -2px;
}
.toc-count {
  margin-left: auto;
  color: var(--text-3);
  font-size: var(--fs-sm);
  font-weight: var(--fw-regular);
  font-variant-numeric: tabular-nums;
}
.toc-chevron {
  color: var(--text-3);
  transition: transform var(--dur-2) var(--ease);
}
.toc-open .toc-chevron {
  transform: rotate(180deg);
}
.toc-title {
  display: none;
  margin-bottom: var(--sp-3);
  color: var(--text-3);
  font-size: var(--fs-sm);
}
.toc ol {
  position: relative;
  display: none;
  max-height: 50vh;
  margin: 0 0 var(--sp-4);
  padding: 0;
  overflow-y: auto;
  list-style: none;
}
.toc-open ol {
  display: block;
}
/* 细线画在每一项上，列表滚动时不会断开。 */
.toc a {
  display: block;
  padding: 11px var(--sp-2) 11px var(--sp-4);
  border-left: 1px solid var(--line-strong);
  color: var(--text-2);
  line-height: 1.6;
  overflow-wrap: anywhere;
  text-decoration: none;
  transition: color var(--dur-1) ease;
}
.toc a:hover,
.toc a[aria-current] {
  color: var(--text-1);
}
.toc a:focus-visible {
  outline-offset: -2px;
}
.toc .toc-depth-1 a {
  padding-left: var(--sp-6);
}
.toc .toc-depth-2 a {
  padding-left: var(--sp-7);
}
.toc-marker {
  position: absolute;
  top: 0;
  left: 0;
  width: 2px;
  background: var(--accent);
  opacity: 0;
  pointer-events: none;
  transition: transform var(--dur-2) var(--ease), opacity var(--dur-2) ease;
}
/* 宽度条件与 styles/reading.css 一致：够宽时固定在正文右侧。 */
@container reading (min-width: 900px) {
  .toc {
    position: sticky;
    top: 0;
    display: flex;
    flex-direction: column;
    max-height: calc(100vh - 2 * var(--page-y));
    border: none;
    font-size: var(--fs-sm);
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
    margin-bottom: 0;
  }
  .toc a {
    padding-top: 6px;
    padding-bottom: 6px;
  }
  .toc .toc-depth-1 a {
    padding-left: 28px;
  }
  .toc .toc-depth-2 a {
    padding-left: 40px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .toc a,
  .toc-marker,
  .toc-chevron {
    transition: none;
  }
}
</style>
