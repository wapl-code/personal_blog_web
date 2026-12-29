<template>
  <div class="post-filters">
    <form class="post-search" role="search" @submit.prevent="submit">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="11" cy="11" r="6.5" />
        <path d="m16 16 4.5 4.5" />
      </svg>
      <input
        ref="input"
        v-model="text"
        type="text"
        inputmode="search"
        enterkeyhint="search"
        maxlength="100"
        autocomplete="off"
        placeholder="搜索标题、摘要和正文"
        aria-label="搜索文章"
      />
      <button v-if="text" type="button" class="post-search-clear" @click="clearText">
        清除
      </button>
    </form>

    <div
      v-if="chips.length"
      ref="chipRow"
      class="post-tag-filter"
      role="group"
      aria-label="按标签筛选"
    >
      <button type="button" :aria-pressed="!tag" @click="emit('tag', '')">全部</button>
      <button
        v-for="item in visibleChips"
        :key="item.name"
        type="button"
        :aria-pressed="isActive(item)"
        @click="emit('tag', isActive(item) ? '' : item.name)"
      >
        {{ item.name }}<span v-if="item.count" class="post-tag-count">{{ item.count }}</span>
      </button>
      <button
        v-if="chips.length > VISIBLE_TAGS"
        type="button"
        class="post-tag-more"
        :aria-expanded="expanded"
        @click="expanded = !expanded"
      >
        {{ expanded ? '收起' : `更多标签（${chips.length - VISIBLE_TAGS}）` }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'

const props = defineProps({
  q: { type: String, default: '' },
  tag: { type: String, default: '' },
  // [{ name, count }]
  tags: { type: Array, default: () => [] }
})
const emit = defineEmits(['search', 'tag'])

const VISIBLE_TAGS = 10
const SEARCH_DELAY = 300

const input = ref(null)
const chipRow = ref(null)
const text = ref(props.q)
const expanded = ref(false)
let sent = props.q
let timer = 0

function isActive(item) {
  return item.name.toLowerCase() === props.tag.toLowerCase()
}

// 地址里的标签可能已经没有文章，仍然显示出来，方便取消。
const chips = computed(() =>
  !props.tag || props.tags.some(isActive)
    ? props.tags
    : [{ name: props.tag, count: 0 }, ...props.tags]
)
const visibleChips = computed(() => {
  if (expanded.value) return chips.value
  const visible = chips.value.slice(0, VISIBLE_TAGS)
  const active = chips.value.find(isActive)
  return active && !visible.includes(active) ? [...visible.slice(0, -1), active] : visible
})

function submit() {
  clearTimeout(timer)
  const value = text.value.trim()
  if (value === sent) return
  sent = value
  emit('search', value)
}

function clearText() {
  text.value = ''
  submit()
  input.value?.focus()
}

// 中文输入法组词期间 v-model 不会更新，不会拿拼音去搜索。
watch(text, () => {
  clearTimeout(timer)
  timer = setTimeout(submit, SEARCH_DELAY)
})

// 浏览器前进、后退改变条件时同步输入框；自己发出的变化不覆盖正在输入的内容。
watch(
  () => props.q,
  (value) => {
    if (value === sent) return
    sent = value
    text.value = value
  }
)

// 手机上标签排成一行横向滚动，从链接打开时让选中的标签露出来。
watch(
  () => [props.tag, props.tags],
  async () => {
    await nextTick()
    const row = chipRow.value
    const active = row?.querySelector('[aria-pressed="true"]')
    if (!active || row.scrollWidth <= row.clientWidth) return
    row.scrollLeft = active.offsetLeft - (row.clientWidth - active.offsetWidth) / 2
  },
  { immediate: true }
)

onBeforeUnmount(() => clearTimeout(timer))
</script>

<style scoped>
.post-filters {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.post-search {
  position: relative;
  width: 100%;
  max-width: 300px;
  transition: max-width 0.45s var(--ease-out);
}
.post-search:focus-within {
  max-width: 400px;
}
/* 聚焦时的光晕单独一层，只改变透明度。 */
.post-search::before {
  position: absolute;
  inset: -5px;
  border-radius: 999px;
  background: linear-gradient(90deg, #38bdf8, #818cf8, #f0abfc);
  content: '';
  filter: blur(12px);
  opacity: 0;
  transition: opacity 0.4s ease;
}
.post-search:focus-within::before {
  opacity: 0.6;
}
.post-search svg {
  position: absolute;
  top: 50%;
  left: 17px;
  z-index: 2;
  width: 18px;
  height: 18px;
  fill: none;
  stroke: rgba(255, 255, 255, 0.85);
  stroke-linecap: round;
  stroke-width: 1.8;
  transform: translateY(-50%);
  transition: stroke var(--dur-base) ease, scale var(--dur-base) var(--ease-spring);
  pointer-events: none;
}
.post-search:focus-within svg {
  stroke: #1d4ed8;
  scale: 1.1;
}
.post-search input {
  position: relative;
  z-index: 1;
  box-sizing: border-box;
  width: 100%;
  height: 44px;
  padding: 0 62px 0 45px;
  border: 1px solid rgba(255, 255, 255, 0.42);
  border-radius: 999px;
  outline: none;
  background: rgba(10, 24, 48, 0.38);
  -webkit-backdrop-filter: blur(16px) saturate(1.6);
  backdrop-filter: blur(16px) saturate(1.6);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18);
  color: #fff;
  font-size: 14px;
  transition:
    background var(--dur-base) ease,
    border-color var(--dur-base) ease,
    color var(--dur-base) ease;
}
.post-search input::placeholder {
  color: rgba(255, 255, 255, 0.78);
}
.post-search input:hover {
  border-color: rgba(255, 255, 255, 0.7);
}
.post-search:focus-within input {
  border-color: #fff;
  background: rgba(247, 250, 254, 0.95);
  color: #12263f;
}
.post-search:focus-within input::placeholder {
  color: #5a6d85;
}
/* 高对比度模式下光晕不可见，保留系统轮廓。 */
@media (forced-colors: active) {
  .post-search input:focus {
    outline: 2px solid;
  }
}
.post-search-clear {
  position: absolute;
  top: 4px;
  right: 6px;
  z-index: 2;
  height: 36px;
  padding: 0 12px;
  border: none;
  border-radius: 999px;
  background: transparent;
  color: rgba(255, 255, 255, 0.92);
  font-size: 13px;
  cursor: pointer;
}
.post-search:focus-within .post-search-clear {
  color: #1d4ed8;
}
.post-tag-filter {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.post-tag-filter button {
  max-width: 100%;
  min-height: 34px;
  padding: 5px 14px;
  border: 1px solid rgba(255, 255, 255, 0.34);
  border-radius: 999px;
  background: rgba(10, 24, 48, 0.36);
  -webkit-backdrop-filter: blur(12px) saturate(1.6);
  backdrop-filter: blur(12px) saturate(1.6);
  color: #fff;
  font-size: 13px;
  overflow-wrap: anywhere;
  cursor: pointer;
  transition:
    background var(--dur-base) ease,
    border-color var(--dur-base) ease,
    color var(--dur-base) ease,
    box-shadow var(--dur-base) ease,
    transform 0.4s var(--ease-spring);
}
.post-tag-filter button:hover {
  border-color: rgba(255, 255, 255, 0.7);
  background: rgba(255, 255, 255, 0.22);
  transform: translateY(-2px);
}
.post-tag-filter button:active {
  transform: scale(0.93);
}
.post-tag-filter button[aria-pressed='true'] {
  border-color: #fff;
  background: rgba(255, 255, 255, 0.95);
  box-shadow: 0 6px 22px rgba(147, 197, 253, 0.5);
  color: #1d4ed8;
}
.post-tag-filter .post-tag-more {
  border-style: dashed;
}
.post-tag-count {
  margin-left: 6px;
  font-size: 12px;
  opacity: 0.8;
}
.post-filters button:focus-visible {
  outline: 2px solid #38bdf8;
  outline-offset: 2px;
}
@media (max-width: 700px) {
  .post-search,
  .post-search:focus-within {
    max-width: none;
  }
  .post-search input {
    font-size: 16px;
  }
  /* 标签单行横向滚动，左右伸到屏幕边缘并渐隐。20px 对应页面左右边距。 */
  .post-tag-filter {
    position: relative;
    flex-wrap: nowrap;
    margin: -6px -20px;
    padding: 6px 36px 6px 20px;
    overflow-x: auto;
    overscroll-behavior-x: contain;
    scrollbar-width: none;
    -webkit-mask: linear-gradient(90deg, transparent, #000 20px calc(100% - 36px), transparent);
    mask: linear-gradient(90deg, transparent, #000 20px calc(100% - 36px), transparent);
  }
  .post-tag-filter::-webkit-scrollbar {
    display: none;
  }
  .post-tag-filter button {
    flex: none;
    max-width: 70vw;
    min-height: 40px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
@media (prefers-reduced-motion: reduce) {
  .post-search,
  .post-search::before,
  .post-search svg,
  .post-search input,
  .post-tag-filter button {
    transition: none;
  }
  .post-tag-filter button:hover,
  .post-tag-filter button:active {
    transform: none;
  }
}
</style>
