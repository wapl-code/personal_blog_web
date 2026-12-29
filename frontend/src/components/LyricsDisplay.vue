<template>
  <section v-tilt="14" class="card liquid-glass lyrics-card">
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
.card {
  position: relative;
  overflow: hidden;
  border-radius: 28px;
  color: var(--glass-muted);
}
.lyrics-window {
  --row: 32px;
  height: 100%;
  overflow: hidden;
  -webkit-mask-image: linear-gradient(transparent, #000 32%, #000 68%, transparent);
  mask-image: linear-gradient(transparent, #000 32%, #000 68%, transparent);
}
.lyrics-track {
  position: absolute;
  top: 50%;
  right: 24px;
  left: 24px;
  transform: translateY(calc(var(--row) * (var(--row-index) * -1 - 0.5)));
  transition: transform 0.65s var(--ease-out);
}
.lyrics-track p {
  position: absolute;
  top: calc(var(--row) * var(--row-index));
  /* 当前行会放大，左右留出放大后的空间，长句不会被切掉。 */
  right: 13%;
  left: 13%;
  height: var(--row);
  margin: 0;
  overflow: hidden;
  color: var(--glass-muted);
  font-size: 15px;
  line-height: var(--row);
  opacity: 0.8;
  text-align: center;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: transform 0.65s var(--ease-out), color 0.4s ease, opacity 0.4s ease;
}
.lyrics-track p.active {
  color: var(--glass-text);
  font-weight: 600;
  opacity: 1;
  transform: scale(1.34);
}
.lyrics-message {
  display: grid;
  height: 100%;
  margin: 0;
  padding: 0 24px;
  place-items: center;
  color: var(--glass-muted);
  font-size: 15px;
  text-align: center;
}
@media (max-width: 700px) {
  .lyrics-window {
    --row: 28px;
  }
  .lyrics-track {
    right: 14px;
    left: 14px;
  }
  .lyrics-track p {
    font-size: 14px;
  }
  .lyrics-track p.active {
    transform: scale(1.25);
  }
}
@media (prefers-reduced-motion: reduce) {
  .lyrics-track,
  .lyrics-track p {
    transition: none;
  }
}
</style>
