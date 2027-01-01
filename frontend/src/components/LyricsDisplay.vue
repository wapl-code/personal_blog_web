<template>
  <section class="lyrics" aria-label="歌词">
    <p v-if="message" class="lyrics-message">{{ message }}</p>
    <div v-else class="lyrics-window">
      <!-- 每行按序号固定位置，换行时移动整条轨道，同时各行绕着滚筒转过去。 -->
      <div class="lyrics-track" :style="{ '--focus': focusIndex }">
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
  --row: 32px;
  position: relative;
  height: calc(var(--row) * 3);
}
/* 整体侧过来，左近右远。 */
.lyrics-window {
  height: 100%;
  overflow: hidden;
  mask-image: linear-gradient(rgba(0, 0, 0, 0.35), #000 34%, #000 66%, rgba(0, 0, 0, 0.35));
  transform: perspective(380px) rotateY(24deg);
  transform-origin: left center;
}
.lyrics-track {
  position: absolute;
  top: 0;
  right: 0;
  left: 0;
  /* 当前句停在中间一行。 */
  transform: translateY(calc(var(--row) * (1 - var(--focus))));
  transition: transform 480ms var(--ease);
}
.lyrics-track p {
  position: absolute;
  top: calc(var(--row) * var(--row-index));
  right: 0;
  left: 0;
  height: var(--row);
  overflow: hidden;
  color: var(--text-2);
  /* 按当前句的大小排版，上下两句用变换缩小。 */
  font-size: 19px;
  line-height: var(--row);
  text-overflow: ellipsis;
  white-space: nowrap;
  transform: perspective(260px)
    rotateX(calc((var(--row-index) - var(--focus)) * -26deg))
    scale(calc(1 - 0.24 * min(1, max(var(--row-index) - var(--focus), var(--focus) - var(--row-index)))));
  transform-origin: left center;
  transition: color var(--dur-3) ease, transform 480ms var(--ease);
}
.lyrics-track p.active {
  color: var(--accent);
  font-weight: var(--fw-bold);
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
