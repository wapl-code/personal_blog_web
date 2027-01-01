<template>
  <div class="carousel">
    <div
      ref="list"
      class="lyrics-list"
      tabindex="0"
      role="group"
      aria-label="歌词，上下键可以跳到上一句或下一句"
      @wheel.passive="handleWheel"
      @touchstart.passive="touching = true"
      @touchmove.passive="startBrowsing"
      @touchend.passive="handleTouchEnd"
      @touchcancel.passive="handleTouchEnd"
      @scroll.passive="handleScroll"
      @keydown="handleKeydown"
    >
      <p
        v-for="(line, index) in music.lyricLines"
        :key="`${index}-${line.time}`"
        class="lyric-line"
        :class="{
          active: index === focusIndex && (browsing || music.currentLyricIndex >= 0),
          playing: browsing && index === music.currentLyricIndex
        }"
        :aria-current="index === music.currentLyricIndex ? 'true' : undefined"
        :style="lineStyle(index)"
        @click="jumpTo(index)"
      >
        {{ line.text }}
      </p>
    </div>
    <Transition name="hint">
      <span v-if="hint" class="jump-hint" aria-hidden="true">{{ hint }}</span>
    </Transition>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useMusicStore } from '../stores/music.js'
import { formatTime } from '../utils/format.js'
import { prefersReducedMotion } from '../utils/motion.js'

// 停止滚动这么久后，跳到停在中间的那一句。
const SETTLE_DELAY = 500
// 超过这个距离的歌词不再继续变小、变淡。
const MAX_DISTANCE = 5

const music = useMusicStore()
const list = ref(null)
// 访客正在翻歌词：此时不自动跟随，中间那句由滚动位置决定。
const browsing = ref(false)
const browseIndex = ref(0)
const touching = ref(false)
let moved = false
let settleTimer = 0
let observer = null

const playingIndex = computed(() => Math.max(0, music.currentLyricIndex))
const focusIndex = computed(() => (browsing.value ? browseIndex.value : playingIndex.value))

// 试听片段比歌词短，后面的歌词没有声音可跳。
const canJump = (index) => {
  const line = music.lyricLines[index]
  return Boolean(line) && music.duration > 0 && line.time < music.duration
}

const hint = computed(() => {
  if (!browsing.value || !music.duration) return ''
  const line = music.lyricLines[browseIndex.value]
  if (!line) return ''
  return canJump(browseIndex.value) ? `跳到 ${formatTime(line.time)}` : '试听片段里没有这一句'
})

function lineStyle(index) {
  const offset = Math.max(-MAX_DISTANCE, Math.min(MAX_DISTANCE, index - focusIndex.value))
  return { '--offset': offset, '--distance': Math.abs(offset) }
}

function center(index, { instant = false } = {}) {
  const container = list.value
  const line = container?.children[index]
  if (!line) return
  container.scrollTo({
    top: line.offsetTop + line.offsetHeight / 2 - container.clientHeight / 2,
    behavior: instant || prefersReducedMotion() ? 'auto' : 'smooth'
  })
}

/** 离中线最近的一句；用布局位置计算，不受缩放影响。 */
function findCentered() {
  const container = list.value
  const middle = container.scrollTop + container.clientHeight / 2
  let nearest = 0
  let best = Infinity
  for (let index = 0; index < music.lyricLines.length; index += 1) {
    const line = container.children[index]
    const distance = Math.abs(line.offsetTop + line.offsetHeight / 2 - middle)
    if (distance > best) break
    best = distance
    nearest = index
  }
  return nearest
}

function startBrowsing() {
  if (!browsing.value) {
    browseIndex.value = findCentered()
    browsing.value = true
    moved = false
  }
  waitForRest()
}

function waitForRest() {
  clearTimeout(settleTimer)
  if (!touching.value) settleTimer = setTimeout(settle, SETTLE_DELAY)
}

function stopBrowsing() {
  clearTimeout(settleTimer)
  browsing.value = false
  moved = false
}

// 没有翻到别的句子就不跳，只回到正在唱的位置。
function settle() {
  const target = browseIndex.value
  const wanted = moved && target !== music.currentLyricIndex
  stopBrowsing()
  if (wanted && canJump(target)) music.seekTo(music.lyricLines[target].time)
  center(playingIndex.value)
}

function jumpTo(index) {
  stopBrowsing()
  if (canJump(index)) music.seekTo(music.lyricLines[index].time)
  center(playingIndex.value)
}

function handleWheel(event) {
  if (event.deltaY && !event.ctrlKey) startBrowsing()
}

function handleTouchEnd(event) {
  touching.value = event.touches.length > 0
  if (browsing.value) waitForRest()
}

// 程序自己的滚动也会触发，只处理访客翻动期间的。
function handleScroll() {
  if (!browsing.value) return
  const index = findCentered()
  if (index !== browseIndex.value) {
    browseIndex.value = index
    moved = true
  }
  waitForRest()
}

function handleKeydown(event) {
  const step = { ArrowUp: -1, ArrowDown: 1 }[event.key]
  if (!step) {
    if (['PageUp', 'PageDown', 'Home', 'End'].includes(event.key)) startBrowsing()
    return
  }
  event.preventDefault()
  const next = focusIndex.value + step
  if (music.lyricLines[next]) jumpTo(next)
}

watch(
  () => music.currentLyricIndex,
  () => {
    if (!browsing.value && !touching.value) center(playingIndex.value)
  },
  { flush: 'post' }
)
watch(
  () => music.lyricLines,
  async () => {
    stopBrowsing()
    await nextTick()
    center(playingIndex.value, { instant: true })
  }
)

onMounted(() => {
  center(playingIndex.value, { instant: true })
  if (typeof ResizeObserver === 'undefined') return
  // 窗口或字体变化后，当前句仍然停在中间。
  observer = new ResizeObserver(() => {
    if (!browsing.value) center(playingIndex.value, { instant: true })
  })
  observer.observe(list.value)
})
onBeforeUnmount(() => {
  clearTimeout(settleTimer)
  observer?.disconnect()
})
</script>

<style scoped>
.carousel {
  position: relative;
  height: 100%;
  container-type: size;
}
.lyrics-list {
  position: relative;
  height: 100%;
  /* 上下各留半屏，第一句和最后一句也能停在中间。 */
  padding: 50cqh 0;
  overflow: hidden auto;
  overscroll-behavior: contain;
  outline-offset: -2px;
  scrollbar-width: none;
  mask-image: linear-gradient(transparent, #000 24%, #000 76%, transparent);
}
.lyrics-list::-webkit-scrollbar {
  display: none;
}
/* 按最大的字号排版，其余句子用变换缩小：换句时不会重新换行，位置也不会跳。 */
.lyric-line {
  padding: 5px 8px;
  color: var(--text-2);
  cursor: pointer;
  font-size: clamp(24px, 5.6cqw, 36px);
  font-weight: var(--fw-bold);
  line-height: 1.4;
  opacity: calc(0.84 - var(--distance) * 0.05);
  overflow-wrap: anywhere;
  text-align: center;
  text-wrap: balance;
  transform: perspective(700px) rotateX(calc(var(--offset) * -9deg))
    scale(calc(0.7 - var(--distance) * 0.03));
  transition:
    color var(--dur-3) ease,
    opacity var(--dur-3) ease,
    transform 420ms var(--ease);
}
.lyric-line:not(.active):hover {
  color: var(--text-1);
  opacity: 1;
}
.lyric-line.active {
  color: var(--accent);
  opacity: 1;
  text-shadow: 0 10px 24px rgba(6, 10, 26, 0.6);
  transform: none;
}
/* 翻歌词时，正在唱的那句留一点颜色，方便找回来。 */
.lyric-line.playing:not(.active) {
  color: color-mix(in srgb, var(--accent) 70%, var(--text-2));
}
.jump-hint {
  position: absolute;
  right: 0;
  bottom: 0;
  padding: 4px 12px;
  border: 1px solid var(--line-strong);
  border-radius: var(--r-full);
  background: var(--surface-solid);
  color: var(--text-1);
  font-size: var(--fs-sm);
  font-variant-numeric: tabular-nums;
  pointer-events: none;
}
.hint-enter-active,
.hint-leave-active {
  transition: opacity var(--dur-2) ease;
}
.hint-enter-from,
.hint-leave-to {
  opacity: 0;
}
@media (prefers-reduced-motion: reduce) {
  .lyric-line,
  .hint-enter-active,
  .hint-leave-active {
    transition: none;
  }
}
</style>
