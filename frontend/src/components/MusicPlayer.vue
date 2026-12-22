<template>
  <section v-tilt="14" class="card liquid-glass music-card" aria-label="音乐播放器">
    <div class="card-content">
      <div class="player-top">
        <span class="player-badge">CLOUD MUSIC</span>
        <button
          v-if="music.currentTrack"
          type="button"
          class="shuffle shuffle-pill"
          :class="{ active: music.shuffleEnabled }"
          :aria-pressed="music.shuffleEnabled"
          title="随机播放"
          @click="music.toggleShuffle()"
        >
          随机
        </button>
      </div>

      <template v-if="music.currentTrack">
        <div class="player-main">
          <div class="cover" :class="{ spinning: music.isPlaying }">
            <img
              v-if="coverSrc"
              :src="coverSrc"
              alt=""
              referrerpolicy="no-referrer"
              decoding="async"
              @error="coverFailed = true"
            />
          </div>
          <div class="meta">
            <h3 :title="music.currentTrack.title">
              {{ music.currentTrack.title }}
            </h3>
            <p class="artist" :title="music.currentTrack.artist">
              {{ music.currentTrack.artist }}
            </p>
          </div>
        </div>

        <p
          class="player-line"
          :class="[
            playerLine.kind,
            { hint: playerLine.kind === 'hint', error: playerLine.kind === 'error' }
          ]"
        >
          <span class="player-line-text">{{ displayedLine }}</span>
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
            :style="{ '--progress': `${music.progress}%` }"
            :aria-label="`播放进度 ${Math.round(music.progress)}%`"
            @input="handleSeek"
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
        <div class="cover empty-cover" aria-hidden="true"></div>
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
import { computed, onBeforeUnmount, ref, watch } from 'vue'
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
  if (music.autoplayBlocked && !music.isPlaying) {
    return { kind: 'hint', text: '点击页面任意位置开始播放' }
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
    if (line.kind === 'lyric' && line.text) {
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
.music-card {
  height: 100%;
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
  color: #6366f1;
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.07em;
  box-shadow: 0 4px 12px rgba(99, 102, 241, 0.1);
}
.shuffle-pill {
  padding: 4px 10px;
  border: 1px solid rgba(148, 163, 184, 0.24);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.35);
  color: #64748b;
  font: inherit;
  font-size: 11px;
  cursor: pointer;
  transition: background 0.18s ease, color 0.18s ease, border-color 0.18s ease;
}
.shuffle-pill:hover {
  background: rgba(255, 255, 255, 0.72);
  color: #4f46e5;
}
.shuffle-pill.active {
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
.cover {
  position: relative;
  display: grid;
  width: 76px;
  height: 76px;
  flex: none;
  padding: 4px;
  place-items: center;
  overflow: hidden;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.9);
  background: rgba(255, 255, 255, 0.86);
  box-shadow: 0 10px 24px rgba(99, 102, 241, 0.2);
  font-size: 30px;
}
.cover::before {
  position: absolute;
  inset: 4px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: radial-gradient(
    circle at 30% 25%,
    #eef5ff,
    #dbeafe 45%,
    #fce7f3 100%
  );
  color: #6366f1;
  content: '♪';
  font-size: 30px;
  font-weight: 600;
}
.cover img {
  position: relative;
  z-index: 1;
  display: block;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  object-fit: cover;
}
.cover.spinning {
  animation: cover-spin 18s linear infinite;
}
@keyframes cover-spin {
  to {
    transform: rotate(360deg);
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
  color: #475569;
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
  color: #4f46e5;
  font-size: 13px;
  font-weight: 600;
  line-height: 1.45;
  white-space: nowrap;
}
.player-line.hint {
  color: #475569;
  font-weight: 500;
}
.player-line.error {
  color: #dc2626;
  font-weight: 600;
}
.player-line-text {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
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
  color: #334155;
  font-family: var(--font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  text-align: center;
}
.progress {
  -webkit-appearance: none;
  appearance: none;
  flex: 1;
  width: auto;
  height: 4px;
  min-width: 0;
  margin: 0;
  border-radius: 999px;
  outline: none;
  cursor: pointer;
  background: linear-gradient(
    90deg,
    #6d8cff 0%,
    #8b5cf6 var(--progress),
    rgba(148, 163, 184, 0.26) var(--progress),
    rgba(148, 163, 184, 0.26) 100%
  );
}
.progress::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 10px;
  height: 10px;
  border: 2px solid #fff;
  border-radius: 50%;
  background: #6d8cff;
  box-shadow: 0 0 0 3px rgba(109, 140, 255, 0.16);
}
.progress::-moz-range-thumb {
  width: 8px;
  height: 8px;
  border: 2px solid #fff;
  border-radius: 50%;
  background: #6d8cff;
  box-shadow: 0 0 0 3px rgba(109, 140, 255, 0.16);
}
.progress::-moz-range-track {
  background: transparent;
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
  color: #475569;
  cursor: pointer;
  transition: background 0.18s ease, color 0.18s ease, transform 0.18s ease;
}
.controls button:hover {
  background: rgba(99, 102, 241, 0.08);
  color: #4f46e5;
}
.controls button svg {
  width: 21px;
  height: 21px;
  fill: currentColor;
}
.controls .play {
  width: 50px;
  height: 50px;
  background: linear-gradient(135deg, #6d8cff, #7c3aed);
  color: #fff;
  box-shadow: 0 10px 20px rgba(99, 102, 241, 0.35);
}
.controls .play:hover {
  background: linear-gradient(135deg, #5f7dff, #6d28d9);
  color: #fff;
  transform: scale(1.04);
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
  color: #6b7280;
  font-size: 13px;
}
.empty-cover {
  width: 62px;
  height: 62px;
  font-size: 28px;
}
.empty-cover::before {
  font-size: 28px;
}
.retry {
  margin-top: 4px;
  padding: 8px 16px;
  border: 1px solid rgba(99, 102, 241, 0.24);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.6);
  color: #4f46e5;
  cursor: pointer;
  font-size: 13px;
}
.retry:hover {
  background: #fff;
}
</style>
