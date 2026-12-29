<template>
  <section class="lyrics" aria-label="歌词">
    <p v-if="message" class="lyrics-message">{{ message }}</p>
    <div v-else class="lyrics-window">
      <!-- 每行按序号固定位置，换行时只移动整条轨道，因此能平滑滑动。 -->
      <div class="lyrics-track" :style="{ '--row-index': focusIndex }">
        <p
          v-for="line in visibleLines"
          :key="line.index"
          :class="{ active: line.index === focusIndex && current >= 0 }"
          :style="{ '--row-index': line.index }"
          :title="line.text"
        >
          {{ line.text }}
        </p>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'

// 当前行前后各渲染几行，多出的几行供滑动时进入画面。
const OVERSCAN = 4

const props = defineProps({
  lines: { type: Array, default: () => [] },
  current: { type: Number, default: -1 },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' }
})

const message = computed(() => {
  if (props.loading) return '歌词加载中…'
  if (props.error) return props.error
  return props.lines?.length ? '' : '暂时没有歌词'
})
const focusIndex = computed(() =>
  Math.max(0, Math.min(props.current, props.lines.length - 1))
)
const visibleLines = computed(() => {
  const start = Math.max(0, focusIndex.value - OVERSCAN)
  return props.lines
    .slice(start, focusIndex.value + OVERSCAN + 1)
    .map((text, offset) => ({ index: start + offset, text }))
})
</script>

<style scoped>
.lyrics {
  --row: 28px;
  position: relative;
  height: calc(var(--row) * 2);
  overflow: hidden;
}
.lyrics-window {
  height: 100%;
  mask-image: linear-gradient(#000 60%, rgba(0, 0, 0, 0.6));
}
.lyrics-track {
  position: absolute;
  top: 0;
  right: 0;
  left: 0;
  transform: translateY(calc(var(--row) * var(--row-index) * -1));
  transition: transform var(--dur-3) var(--ease);
}
.lyrics-track p {
  position: absolute;
  top: calc(var(--row) * var(--row-index));
  right: 0;
  left: 0;
  height: var(--row);
  overflow: hidden;
  color: var(--text-3);
  font-size: 14px;
  line-height: var(--row);
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color var(--dur-3) ease;
}
.lyrics-track p.active {
  color: var(--accent);
  font-weight: 500;
}
.lyrics-message {
  display: flex;
  align-items: center;
  height: 100%;
  color: var(--text-3);
  font-size: 14px;
}
@media (prefers-reduced-motion: reduce) {
  .lyrics-track,
  .lyrics-track p {
    transition: none;
  }
}
</style>
