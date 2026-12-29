<template>
  <div class="post-filters">
    <form class="post-search" role="search" @submit.prevent="submit">
      <AppIcon class="post-search-icon" name="search" />
      <input
        ref="input"
        v-model="text"
        v-liquid
        class="input liquid"
        type="text"
        inputmode="search"
        enterkeyhint="search"
        maxlength="100"
        autocomplete="off"
        placeholder="搜索标题、摘要和正文"
        aria-label="搜索文章"
      />
      <button
        v-if="text"
        type="button"
        class="icon-btn post-search-clear"
        aria-label="清除搜索"
        title="清除搜索"
        @click="clearText"
      >
        <AppIcon name="close" :size="16" />
      </button>
    </form>

    <div
      v-if="chips.length"
      ref="chipRow"
      class="post-tags"
      role="group"
      aria-label="按标签筛选"
    >
      <button type="button" class="chip" :aria-pressed="!tag" @click="emit('tag', '')">
        全部
      </button>
      <button
        v-for="item in visibleChips"
        :key="item.name"
        type="button"
        class="chip"
        :aria-pressed="isActive(item)"
        @click="emit('tag', isActive(item) ? '' : item.name)"
      >
        <span class="post-tag-name">{{ item.name }}</span>
        <span v-if="item.count" class="post-tag-count">{{ item.count }}</span>
      </button>
      <button
        v-if="chips.length > VISIBLE_TAGS"
        type="button"
        class="chip"
        :aria-expanded="expanded"
        @click="expanded = !expanded"
      >
        {{ expanded ? '收起' : `更多标签（${chips.length - VISIBLE_TAGS}）` }}
        <AppIcon :name="expanded ? 'chevron-up' : 'chevron-down'" :size="14" />
      </button>
    </div>
    <div v-else-if="loading" class="post-tags" aria-hidden="true">
      <i v-for="width in [52, 76, 64, 88]" :key="width" class="chip" :style="{ width: `${width}px` }">
        <i class="skeleton post-tag-skeleton"></i>
      </i>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import AppIcon from './ui/AppIcon.vue'

const props = defineProps({
  q: { type: String, default: '' },
  tag: { type: String, default: '' },
  // [{ name, count }]
  tags: { type: Array, default: () => [] },
  // 标签还在读取：先占住位置，避免下面的列表跳动。
  loading: { type: Boolean, default: false }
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
.post-tags .chip {
  padding: 0 10px;
  color: var(--text-1);
}
.post-tags .chip[aria-pressed='true'] {
  background: rgba(255, 255, 255, 0.1);
  color: var(--accent);
}
.post-filters {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-3) var(--sp-5);
}
.post-search {
  position: relative;
  flex: none;
  width: 240px;
}
.post-search .input {
  --liquid-blur: 5px;
  padding-right: 44px;
  padding-left: 42px;
}
.post-search-icon {
  position: absolute;
  top: 13px;
  left: 14px;
  color: var(--text-3);
  pointer-events: none;
}
.post-search-clear {
  position: absolute;
  top: calc((44px - var(--control)) / 2);
  right: 2px;
}
.post-search-clear:hover:not(:disabled) {
  background: transparent;
}
/* 搜索图标要在有模糊底的输入框之上。 */
.post-search-icon {
  z-index: 1;
}
/* 标签放在一条雾面玻璃上，第一行与搜索框等高。 */
.post-tags {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1);
  min-width: 0;
  padding: 4px;
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: rgba(255, 255, 255, 0.05);
  -webkit-backdrop-filter: var(--glass-filter);
  backdrop-filter: var(--glass-filter);
}
.post-tag-name {
  max-width: 14em;
  overflow: hidden;
  text-overflow: ellipsis;
}
.post-tag-count {
  font-size: var(--fs-xs);
  font-variant-numeric: tabular-nums;
}
.post-tag-skeleton {
  width: 100%;
  height: 14px;
}
.chip[aria-pressed='false'] .post-tag-count {
  color: inherit;
}
@media (max-width: 1300px) {
  .post-filters {
    flex-direction: column;
  }
  .post-search {
    width: 320px;
  }
}
@media (max-width: 900px) {
  .post-filters {
    align-items: stretch;
  }
  .post-search {
    width: 100%;
  }
  /* 标签单行横向滚动，伸到屏幕两侧，右端渐隐提示后面还有。 */
  .post-tags {
    position: relative;
    flex-wrap: nowrap;
    margin: 0 calc(-1 * var(--page-x));
    padding: 2px var(--sp-7) 2px var(--page-x);
    border: none;
    background: none;
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
    overflow-x: auto;
    overscroll-behavior-x: contain;
    scrollbar-width: none;
    -webkit-mask: linear-gradient(90deg, #000 calc(100% - var(--sp-7)), transparent);
    mask: linear-gradient(90deg, #000 calc(100% - var(--sp-7)), transparent);
  }
  .post-tags .chip {
    min-height: 44px;
    text-shadow: var(--sky-shadow);
  }
  .post-tags .chip[aria-pressed='true'] {
    background: var(--overlay);
  }
  .post-tags .chip:focus-visible {
    outline-offset: -2px;
  }
}
</style>
