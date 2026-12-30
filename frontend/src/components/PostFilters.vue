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

    <div v-if="chips.length || loading" class="tag-dock">
      <span v-liquid="{ edge: 14, strength: 60 }" class="tag-glass liquid" aria-hidden="true"></span>
      <div
        v-if="chips.length"
        ref="chipRow"
        v-dock:x="'.chip'"
        v-fluid="{ items: '.chip', rest: '[aria-pressed=\'true\']' }"
        class="post-tags has-fluid"
        role="group"
        aria-label="按标签筛选"
      >
        <button type="button" class="chip" :aria-pressed="!tag" @click="emit('tag', '')">
          <span class="chip-face">全部</span>
        </button>
        <button
          v-for="item in visibleChips"
          :key="item.name"
          type="button"
          class="chip"
          :aria-pressed="isActive(item)"
          @click="emit('tag', isActive(item) ? '' : item.name)"
        >
          <span class="chip-face">
            <span class="post-tag-name">{{ item.name }}</span>
            <span v-if="item.count" class="post-tag-count">{{ item.count }}</span>
          </span>
        </button>
        <button
          v-if="chips.length > VISIBLE_TAGS"
          type="button"
          class="chip"
          :aria-expanded="expanded"
          @click="expanded = !expanded"
        >
          <span class="chip-face">
            {{ expanded ? '收起' : `更多标签（${chips.length - VISIBLE_TAGS}）` }}
            <AppIcon :name="expanded ? 'chevron-up' : 'chevron-down'" :size="14" />
          </span>
        </button>
      </div>
      <div v-else class="post-tags" aria-hidden="true">
        <i v-for="width in [52, 76, 64, 88]" :key="width" class="chip" :style="{ width: `${width}px` }">
          <i class="skeleton post-tag-skeleton"></i>
        </i>
      </div>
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
  padding: 0 11px;
  border-radius: 11px;
  /* 底面由流动的高亮负责，按钮自己不画。 */
  background: none;
  color: var(--text-1);
}
.post-tags .chip[aria-pressed='true'] {
  color: var(--accent);
}
/* 放大的是里面的文字，按钮的点击范围不变。 */
.chip-face {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  transform: translate(calc(var(--dock-push, 0) * 9px), calc(var(--dock, 0) * -2px))
    scale(calc(1 + var(--dock, 0) * 0.22));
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
  border-radius: 14px;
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
/* 标签放在横向的玻璃停靠栏上，第一行与搜索框等高。 */
.tag-dock {
  position: relative;
  min-width: 0;
}
.tag-glass {
  --liquid-tone: brightness(0.44) saturate(1.4);
  --liquid-blur: 5px;
  position: absolute;
  inset: 0;
  border-radius: 14px;
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.06), rgba(255, 255, 255, 0.02) 42%, rgba(255, 255, 255, 0.08));
  pointer-events: none;
}
.post-tags {
  --fluid-radius: 11px;
  --fluid-tone: linear-gradient(160deg, rgba(255, 255, 255, 0.13), rgba(255, 255, 255, 0.05));
  position: relative;
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1);
  padding: 5px 7px;
}
/* 鼠标在停靠栏里时，高亮跟着文字一起变大。 */
.post-tags :deep(.fluid) {
  transition: opacity var(--dur-2) ease, scale var(--dur-2) var(--ease);
}
.post-tags:hover :deep(.fluid) {
  scale: 1.06 1.08;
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
  /* 标签单行，在玻璃里横向滚动，右端渐隐提示后面还有。 */
  .post-tags {
    flex-wrap: nowrap;
    padding: 2px var(--sp-7) 2px 4px;
    border-radius: 14px;
    overflow-x: auto;
    overscroll-behavior-x: contain;
    scrollbar-width: none;
    -webkit-mask: linear-gradient(90deg, #000 calc(100% - var(--sp-7)), transparent);
    mask: linear-gradient(90deg, #000 calc(100% - var(--sp-7)), transparent);
  }
  .post-tags .chip {
    min-height: 44px;
  }
  .post-tags .chip:focus-visible {
    outline-offset: -2px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .post-tags :deep(.fluid) {
    transition: none;
  }
}
</style>
