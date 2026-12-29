<template>
  <section v-tilt="14" class="card liquid-glass music-card" aria-label="音乐播放器">
    <div class="card-content" :class="{ playing: music.isPlaying }">
      <div class="player-top">
        <span class="player-badge">CLOUD MUSIC</span>
        <div v-if="music.currentTrack" class="player-options">
          <button
            type="button"
            class="option-pill"
            :class="{ active: music.autoplayEnabled }"
            :aria-pressed="music.autoplayEnabled"
            title="打开页面时自动开始播放，只对这个浏览器生效"
            @click="music.setAutoplay(!music.autoplayEnabled)"
          >
            自动播放
          </button>
          <button
            type="button"
            class="option-pill"
            :class="{ active: music.shuffleEnabled }"
            :aria-pressed="music.shuffleEnabled"
            title="随机播放"
            @click="music.toggleShuffle()"
          >
            随机
          </button>
        </div>
      </div>

      <template v-if="music.currentTrack">
        <div class="player-main">
          <div class="cover">
            <div class="disc">
              <div class="disc-label">
                <img
                  v-if="coverSrc"
                  :src="coverSrc"
                  alt=""
                  referrerpolicy="no-referrer"
                  decoding="async"
                  @error="coverFailed = true"
                />
              </div>
            </div>
          </div>
          <div class="meta">
            <h3 :title="music.currentTrack.title">
              {{ music.currentTrack.title }}
            </h3>
            <p class="artist" :title="music.currentTrack.artist">
              {{ music.currentTrack.artist }}
            </p>
          </div>
          <div class="equalizer" aria-hidden="true">
            <i></i><i></i><i></i><i></i><i></i>
          </div>
        </div>

        <p
          class="player-line"
          :class="[
            playerLine.kind,
            { hint: playerLine.kind === 'hint', error: playerLine.kind === 'error' }
          ]"
        >
          <button
            v-if="music.networkError"
            type="button"
            class="player-line-text player-line-retry"
            @click="music.retry()"
          >
            {{ displayedLine }}
          </button>
          <span v-else class="player-line-text">{{ displayedLine }}</span>
          <span
            v-if="playerLine.kind === 'lyric'"
            class="player-cursor"
            aria-hidden="true"
          ></span>
        </p>

        <div class="progress-row">
          <span class="time">{{ currentTimeText }}</span>
          <input
            class="progress"
            type="range"
            min="0"
            max="100"
            step="0.1"
            :value="music.progress"
            :style="{ '--progress': music.progress / 100 }"
            :disabled="!music.duration"
            aria-label="播放进度"
            :aria-valuetext="`${currentTimeText} / ${durationText}`"
            @input="handleSeek"
            @keydown="handleSeekKey"
          />
          <span class="time">{{ durationText }}</span>
        </div>

        <div class="controls">
          <button
            type="button"
            class="skip"
            title="上一首"
            aria-label="上一首"
            @click="music.playPrevious()"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M6 6h2v12H6zM9.5 12l8.5 6V6z" />
            </svg>
          </button>
          <button
            type="button"
            class="play"
            :title="music.isPlaying ? '暂停' : '播放'"
            :aria-label="music.isPlaying ? '暂停' : '播放'"
            @click="music.togglePlay()"
          >
            <svg v-if="music.isPlaying" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M6 5h4v14H6zm8 0h4v14h-4z" />
            </svg>
            <svg v-else viewBox="0 0 24 24" aria-hidden="true">
              <path d="M8 5v14l11-7z" />
            </svg>
          </button>
          <button
            type="button"
            class="skip"
            title="下一首"
            aria-label="下一首"
            @click="music.playNext()"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M6 18l8.5-6L6 6v12zM16 6h2v12h-2z" />
            </svg>
          </button>
        </div>
      </template>

      <div v-else class="empty-player">
        <div class="cover empty-cover" aria-hidden="true">
          <div class="disc"><div class="disc-label"></div></div>
        </div>
        <h3>{{ loading ? '正在加载音乐…' : '音乐暂时不可用' }}</h3>
        <p>
          {{ loading ? '正在连接外部音乐歌单' : music.error || '暂时没有可播放的歌曲' }}
        </p>
        <button
          v-if="!loading"
          type="button"
          class="retry"
          @click="music.reload()"
        >
          重新加载
        </button>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { prefersReducedMotion } from '../directives/tilt.js'
import { useMusicStore } from '../stores/music.js'

const music = useMusicStore()
const coverFailed = ref(false)
const displayedLine = ref('')
let typeTimer = null

const coverSrc = computed(() => {
  if (coverFailed.value) return ''
  return music.currentTrack?.cover_url || ''
})

const loading = computed(
  () => music.isLoading || (!music.initialized && !music.error)
)

const currentTimeText = computed(() => formatTime(music.currentTime))
const durationText = computed(() => formatTime(music.duration))

const playerLine = computed(() => {
  if (music.error) return { kind: 'error', text: music.error }
  if (!music.isPlaying && !music.currentTime) {
    return {
      kind: 'hint',
      text: music.autoplayBlocked ? '点击页面空白处开始播放' : '点击播放'
    }
  }
  const index =
    music.currentLyricIndex >= 0 ? music.currentLyricIndex : 0
  const line = music.lyricLines[index]
  if (line?.text) return { kind: 'lyric', text: line.text }
  if (music.lyricState === 'error') {
    return { kind: 'hint', text: music.lyricError || '歌词加载失败' }
  }
  if (music.lyricState === 'loading') {
    return { kind: 'hint', text: '歌词加载中…' }
  }
  return { kind: 'hint', text: '暂无歌词' }
})

function formatTime(value) {
  if (!Number.isFinite(value) || value <= 0) return '00:00'
  const total = Math.floor(value)
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
}

function startTyping(text) {
  if (typeTimer) window.clearInterval(typeTimer)
  displayedLine.value = ''
  let index = 0
  typeTimer = window.setInterval(() => {
    index += 1
    displayedLine.value = text.slice(0, index)
    if (index >= text.length) {
      window.clearInterval(typeTimer)
      typeTimer = null
    }
  }, 45)
}

watch(
  playerLine,
  (line) => {
    if (typeTimer) {
      window.clearInterval(typeTimer)
      typeTimer = null
    }
    if (line.kind === 'lyric' && line.text && !prefersReducedMotion()) {
      startTyping(line.text)
      return
    }
    displayedLine.value = line.text
  },
  { immediate: true }
)

watch(
  () => music.currentTrackId,
  () => {
    coverFailed.value = false
  }
)

function handleSeek(event) {
  music.seek(event.target.value)
}

// 滑块步长很细，键盘每次移动 5 秒更实用。
const SEEK_KEYS = { ArrowLeft: -5, ArrowDown: -5, ArrowRight: 5, ArrowUp: 5 }

function handleSeekKey(event) {
  const seconds = SEEK_KEYS[event.key]
  if (!seconds) return
  event.preventDefault()
  music.seekBy(seconds)
}

onMounted(() => {
  void music.initialize()
})

onBeforeUnmount(() => {
  if (typeTimer) window.clearInterval(typeTimer)
})
</script>

<style scoped>
.card {
  position: relative;
  height: 100%;
  overflow: hidden;
  border-radius: 28px;
  color: #1f2937;
}
/* 宽度足够时（音乐页、平板单栏）换成左侧大唱片的布局。 */
.music-card {
  container-type: inline-size;
}
.card-content {
  position: relative;
  height: 100%;
  padding: 16px 22px 14px;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 6px;
  text-align: left;
}
.player-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-height: 22px;
  flex-shrink: 0;
}
.player-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border: 1px solid rgba(255, 255, 255, 0.78);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.62);
  color: var(--glass-accent);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.07em;
  box-shadow: 0 4px 12px rgba(99, 102, 241, 0.1);
}
.player-options {
  display: flex;
  gap: 6px;
}
.option-pill {
  padding: 4px 10px;
  border: 1px solid rgba(51, 65, 85, 0.24);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.5);
  color: var(--glass-muted);
  font: inherit;
  font-size: 11px;
  cursor: pointer;
  transition: background 0.18s ease, color 0.18s ease, border-color 0.18s ease;
}
.option-pill:hover {
  background: rgba(255, 255, 255, 0.72);
  color: #4f46e5;
}
.option-pill.active {
  border-color: transparent;
  background: #4f46e5;
  color: #fff;
}
.player-main {
  display: flex;
  align-items: center;
  gap: 16px;
  min-width: 0;
  margin: 2px 0 2px;
}
/* 唱片：纹路和封面一起转，反光固定不动，所以看起来像真的在转。 */
.cover {
  --size: 84px;
  position: relative;
  width: var(--size);
  height: var(--size);
  flex: none;
  border-radius: 50%;
  box-shadow: 0 12px 26px rgba(15, 23, 42, 0.34);
}
.cover::after {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: conic-gradient(
    from 24deg,
    transparent 0 8%,
    rgba(255, 255, 255, 0.34) 13%,
    transparent 19% 58%,
    rgba(255, 255, 255, 0.26) 63%,
    transparent 69%
  );
  -webkit-mask: radial-gradient(circle, transparent 34%, #000 35%);
  mask: radial-gradient(circle, transparent 34%, #000 35%);
  content: '';
  pointer-events: none;
}
.disc {
  display: grid;
  width: 100%;
  height: 100%;
  place-items: center;
  border-radius: 50%;
  background:
    repeating-radial-gradient(
      circle,
      rgba(255, 255, 255, 0.09) 0 1px,
      transparent 1px 3.5px
    ),
    #10131f;
  animation: disc-spin 16s linear infinite paused;
}
.playing .disc {
  animation-play-state: running;
}
@keyframes disc-spin {
  to {
    transform: rotate(360deg);
  }
}
.disc-label {
  position: relative;
  display: grid;
  width: 68%;
  height: 68%;
  place-items: center;
  overflow: hidden;
  border: 2px solid rgba(255, 255, 255, 0.85);
  border-radius: 50%;
  background: linear-gradient(135deg, #a5c8ff, #c4b5fd 55%, #fbcfe8);
  color: #fff;
  font-size: calc(var(--size) * 0.3);
}
.disc-label::before {
  position: absolute;
  content: '♪';
}
.disc-label img {
  position: relative;
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
/* 音频条：只在播放时跳动，暂停时落下。 */
.equalizer {
  display: flex;
  flex: none;
  align-items: flex-end;
  gap: 3px;
  height: 26px;
  margin-left: auto;
}
.equalizer i {
  width: 3px;
  height: 100%;
  border-radius: 3px;
  background: linear-gradient(#a855f7, #4f7cff);
  opacity: 0.4;
  transform: scaleY(0.16);
  transform-origin: bottom;
  transition: opacity 0.4s ease;
}
.playing .equalizer i {
  opacity: 1;
  animation: equalize 0.9s var(--ease-in-out) infinite alternate;
}
.playing .equalizer i:nth-child(1) {
  animation-duration: 0.72s;
}
.playing .equalizer i:nth-child(2) {
  animation-duration: 0.94s;
  animation-delay: -0.5s;
}
.playing .equalizer i:nth-child(3) {
  animation-duration: 0.63s;
  animation-delay: -0.25s;
}
.playing .equalizer i:nth-child(4) {
  animation-duration: 0.85s;
  animation-delay: -0.7s;
}
.playing .equalizer i:nth-child(5) {
  animation-duration: 0.77s;
  animation-delay: -0.1s;
}
@keyframes equalize {
  from {
    transform: scaleY(0.2);
  }
  to {
    transform: scaleY(1);
  }
}
.meta {
  min-width: 0;
}
.meta h3 {
  margin: 0 0 5px;
  overflow: hidden;
  color: #111827;
  font-size: 20px;
  font-weight: 600;
  line-height: 1.25;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.artist {
  margin: 0;
  overflow: hidden;
  color: var(--glass-muted);
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.player-line {
  display: flex;
  align-items: center;
  gap: 3px;
  min-height: 19px;
  margin: 0;
  overflow: hidden;
  color: var(--glass-accent);
  font-size: 13px;
  font-weight: 600;
  line-height: 1.45;
  white-space: nowrap;
}
.player-line.hint {
  color: var(--glass-muted);
  font-weight: 500;
}
.player-line.error {
  color: var(--glass-danger);
  font-weight: 600;
}
.player-line-text {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}
.player-line-retry {
  padding: 0;
  border: none;
  background: none;
  color: inherit;
  font: inherit;
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
}
.player-cursor {
  width: 2px;
  height: 14px;
  flex: none;
  border-radius: 1px;
  background: #6366f1;
  animation: cursor-blink 0.9s step-end infinite;
}
@keyframes cursor-blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0;
  }
}
.progress-row {
  display: flex;
  align-items: center;
  gap: 9px;
  min-height: 18px;
}
.time {
  flex: none;
  width: 34px;
  color: var(--glass-muted);
  font-family: var(--font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  text-align: center;
}
.progress {
  -webkit-appearance: none;
  appearance: none;
  --thumb: 14px;
  /* 轨道只有 5px，输入框保留 18px 高度，方便手指点按。 */
  --track: linear-gradient(
      90deg,
      #5b8cff,
      #a855f7 calc(var(--thumb) / 2 + (100% - var(--thumb)) * var(--progress)),
      rgba(30, 41, 59, 0.24) 0
    );
  flex: 1;
  width: auto;
  min-width: 0;
  height: 18px;
  margin: 0;
  border-radius: 999px;
  outline: none;
  background: transparent;
  cursor: pointer;
}
.progress:focus-visible {
  outline: 2px solid #4f46e5;
  outline-offset: 2px;
}
.progress:disabled {
  cursor: default;
}
.progress::-webkit-slider-runnable-track {
  height: 5px;
  border-radius: 999px;
  background: var(--track);
}
.progress::-moz-range-track {
  height: 5px;
  border-radius: 999px;
  background: var(--track);
}
.progress::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  box-sizing: border-box;
  width: var(--thumb);
  height: var(--thumb);
  margin-top: -4.5px;
  border: 3px solid #fff;
  border-radius: 50%;
  background: #7c5cff;
  box-shadow: 0 2px 8px rgba(76, 29, 149, 0.45);
  transition: transform 0.3s var(--ease-spring), box-shadow 0.3s ease;
}
.progress::-moz-range-thumb {
  box-sizing: border-box;
  width: var(--thumb);
  height: var(--thumb);
  border: 3px solid #fff;
  border-radius: 50%;
  background: #7c5cff;
  box-shadow: 0 2px 8px rgba(76, 29, 149, 0.45);
  transition: transform 0.3s var(--ease-spring), box-shadow 0.3s ease;
}
.progress:hover:not(:disabled)::-webkit-slider-thumb {
  box-shadow: 0 2px 8px rgba(76, 29, 149, 0.45), 0 0 0 6px rgba(124, 92, 255, 0.22);
  transform: scale(1.18);
}
.progress:hover:not(:disabled)::-moz-range-thumb {
  box-shadow: 0 2px 8px rgba(76, 29, 149, 0.45), 0 0 0 6px rgba(124, 92, 255, 0.22);
  transform: scale(1.18);
}
.controls {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 26px;
  margin-top: 2px;
}
.controls button {
  display: grid;
  width: 40px;
  height: 40px;
  padding: 0;
  place-items: center;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: var(--glass-muted);
  cursor: pointer;
  transition:
    background 0.2s ease,
    color 0.2s ease,
    transform 0.4s var(--ease-spring);
}
.controls button:hover {
  background: rgba(255, 255, 255, 0.6);
  color: #4f46e5;
}
.controls .skip:first-child:hover {
  transform: translateX(-3px);
}
.controls .skip:last-child:hover {
  transform: translateX(3px);
}
.controls button:active,
.controls .skip:active {
  transform: scale(0.88);
  transition-duration: 0.1s;
}
.controls button:focus-visible,
.option-pill:focus-visible,
.player-line-retry:focus-visible,
.retry:focus-visible {
  outline: 2px solid #4f46e5;
  outline-offset: 2px;
}
.controls button svg {
  width: 21px;
  height: 21px;
  fill: currentColor;
}
.controls .play {
  position: relative;
  width: 52px;
  height: 52px;
  background: linear-gradient(135deg, #5b8cff, #8b3df0);
  color: #fff;
  box-shadow:
    0 10px 24px rgba(99, 72, 241, 0.48),
    inset 0 1px 1px rgba(255, 255, 255, 0.5);
}
.controls .play:hover {
  background: linear-gradient(135deg, #5b8cff, #8b3df0);
  color: #fff;
  transform: scale(1.1);
}
.controls .play:active {
  transform: scale(0.92);
}
/* 播放时向外散开的光圈。 */
.controls .play::before {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: #8b5cf6;
  content: '';
  opacity: 0;
}
.playing .controls .play::before {
  animation: play-halo 2.4s var(--ease-out) infinite;
}
@keyframes play-halo {
  from {
    opacity: 0.45;
    transform: scale(1);
  }
  to {
    opacity: 0;
    transform: scale(1.65);
  }
}
.controls .play svg {
  position: relative;
}
.controls .play svg {
  width: 24px;
  height: 24px;
}
.empty-player {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 0;
  text-align: center;
}
.empty-player h3 {
  margin: 4px 0 0;
  color: #111827;
  font-size: 20px;
}
.empty-player p {
  margin: 0;
  color: var(--glass-muted);
  font-size: 13px;
}
.empty-cover {
  --size: 68px;
}
.retry {
  margin-top: 4px;
  padding: 8px 16px;
  border: 1px solid rgba(99, 102, 241, 0.24);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.6);
  color: var(--glass-accent);
  cursor: pointer;
  font-size: 13px;
}
.retry:hover {
  background: #fff;
}
@container (min-width: 620px) {
  .card-content:not(:has(.empty-player)) {
    display: grid;
    padding: 24px 34px 24px 30px;
    align-content: center;
    grid-template-areas:
      'cover top'
      'cover meta'
      'cover line'
      'cover progress'
      'cover controls';
    grid-template-columns: auto minmax(0, 1fr);
    gap: 7px 34px;
  }
  .player-top {
    grid-area: top;
  }
  .player-main {
    display: contents;
  }
  .cover:not(.empty-cover) {
    --size: 196px;
    grid-area: cover;
    align-self: center;
  }
  .disc-label {
    border-width: 3px;
  }
  .meta {
    grid-area: meta;
    padding-right: 60px;
  }
  .meta h3 {
    font-size: 26px;
  }
  .equalizer {
    grid-area: meta;
    align-self: center;
    height: 32px;
  }
  .player-line {
    grid-area: line;
  }
  .progress-row {
    grid-area: progress;
  }
  .controls {
    grid-area: controls;
  }
}
@media (prefers-reduced-motion: reduce) {
  .disc,
  .playing .equalizer i,
  .playing .controls .play::before,
  .player-cursor {
    animation: none;
  }
  .playing .equalizer i {
    transform: scaleY(0.6);
  }
  .controls button,
  .progress::-webkit-slider-thumb {
    transition: none;
  }
}
</style>
