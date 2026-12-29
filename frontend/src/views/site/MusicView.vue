<template>
  <section class="music-page">
    <div class="music-inner">
      <header v-reveal class="music-head">
        <p class="eyebrow">WAPL · MUSIC</p>
        <h1>音乐</h1>
        <p class="subtitle">歌单来自外部音乐接口，歌词会跟随播放进度高亮。</p>
      </header>

      <div v-reveal="1" class="player-slot">
        <MusicPlayer />
      </div>

      <div
        class="view-tabs"
        :class="{ second: activeTab === 'playlist' }"
        role="tablist"
        aria-label="音乐内容"
      >
        <button
          id="lyrics-tab"
          type="button"
          class="view-tab"
          :class="{ active: activeTab === 'lyrics' }"
          role="tab"
          :aria-selected="activeTab === 'lyrics'"
          aria-controls="music-lyrics"
          @click="activeTab = 'lyrics'"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M9 18V5l12-2v13" />
            <circle cx="6" cy="18" r="3" />
            <circle cx="18" cy="16" r="3" />
          </svg>
          <span>歌词</span>
        </button>
        <button
          id="playlist-tab"
          type="button"
          class="view-tab"
          :class="{ active: activeTab === 'playlist' }"
          role="tab"
          :aria-selected="activeTab === 'playlist'"
          aria-controls="music-playlist"
          @click="activeTab = 'playlist'"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M8 6h13M8 12h13M8 18h13" />
            <circle cx="3.5" cy="6" r="1" fill="currentColor" stroke="none" />
            <circle cx="3.5" cy="12" r="1" fill="currentColor" stroke="none" />
            <circle cx="3.5" cy="18" r="1" fill="currentColor" stroke="none" />
          </svg>
          <span>播放列表</span>
        </button>
      </div>

      <section
        v-if="activeTab === 'lyrics'"
        id="music-lyrics"
        class="lyrics-view"
        role="tabpanel"
        aria-labelledby="lyrics-tab"
      >
        <p v-if="music.currentTrack" class="lyrics-caption">
          {{ music.currentTrack.title }} · {{ music.currentTrack.artist }}
        </p>
        <p v-if="loading && !music.currentTrack" class="lyrics-state">
          正在加载音乐…
        </p>
        <p v-else-if="!music.currentTrack" class="lyrics-state">
          {{ music.error || '播放歌曲后这里会显示歌词' }}
        </p>
        <p
          v-else-if="music.lyricState === 'loading'"
          class="lyrics-state"
        >
          正在读取歌词…
        </p>
        <p
          v-else-if="music.lyricState === 'error'"
          class="lyrics-state error"
          role="alert"
        >
          {{ music.lyricError || '歌词加载失败' }}
        </p>
        <p v-else-if="!music.lyricLines.length" class="lyrics-state">
          这首歌暂时没有歌词
        </p>
        <div v-else class="lyrics-stage">
          <div ref="lyricsContainer" class="lyrics-list">
            <p
              v-for="(line, index) in music.lyricLines"
              :key="`${index}-${line.time}`"
              :ref="(element) => setLyricElement(element, index)"
              class="lyric-line"
              :class="{ active: index === music.currentLyricIndex }"
              :style="{ '--distance': lyricDistance(index) }"
              :title="music.duration ? '点击跳到这一句' : undefined"
              @click="seekToLine(line)"
            >
              {{ line.text }}
            </p>
          </div>
        </div>
      </section>

      <section
        v-else
        id="music-playlist"
        v-tilt="6"
        class="playlist-card liquid-glass"
        role="tabpanel"
        aria-labelledby="playlist-tab"
        aria-label="歌单"
      >
        <p v-if="loading && !music.tracks.length" class="state">
          正在读取歌单…
        </p>
        <p v-else-if="!music.tracks.length" class="state">
          {{ music.error || '歌单里暂时没有歌曲' }}
        </p>
        <div v-else ref="trackList" class="track-list">
          <button
            v-for="(track, index) in music.tracks"
            :key="track.id"
            type="button"
            class="track-item"
            :class="{
              active: track.id === music.currentTrackId,
              unavailable: !track.audio_url
            }"
            :disabled="!track.audio_url"
            :aria-current="
              track.id === music.currentTrackId ? 'true' : undefined
            "
            @click="music.playTrack(track.id)"
          >
            <span class="track-index">
              <span
                v-if="track.id === music.currentTrackId"
                class="track-wave"
                :class="{ paused: !music.isPlaying }"
                aria-hidden="true"
              >
                <i></i><i></i><i></i>
              </span>
              <template v-else>{{ formatTrackIndex(index) }}</template>
            </span>
            <span class="track-cover">
              <img
                v-if="track.cover_url && !brokenCovers.has(track.id)"
                :src="track.cover_url"
                alt=""
                loading="lazy"
                referrerpolicy="no-referrer"
                @error="markCoverBroken(track.id)"
              />
            </span>
            <span class="track-meta">
              <strong>{{ track.title }}</strong>
              <span>{{ track.artist }}</span>
            </span>
            <span
              v-if="!music.isTrackAvailable(track)"
              class="track-flag"
            >
              {{ track.audio_url ? '播放失败，点击重试' : '无音源' }}
            </span>
          </button>
        </div>
      </section>
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'
import MusicPlayer from '../../components/MusicPlayer.vue'
import { prefersReducedMotion } from '../../directives/tilt.js'
import { useMusicStore } from '../../stores/music.js'

const music = useMusicStore()
const activeTab = ref('lyrics')
const brokenCovers = reactive(new Set())
const lyricsContainer = ref(null)
const trackList = ref(null)
const lyricElements = []
// 超过这个距离的歌词不再继续变淡。
const MAX_DISTANCE = 5
// 当前句停在歌词区域偏上的位置，首屏就能看到；与样式里的上内边距一致。
const FOCUS_RATIO = 0.3

const loading = computed(
  () => music.isLoading || (!music.initialized && !music.error)
)

function formatTrackIndex(index) {
  return String(index + 1).padStart(2, '0')
}

function markCoverBroken(trackId) {
  brokenCovers.add(trackId)
}

function setLyricElement(element, index) {
  lyricElements[index] = element || null
}

function lyricDistance(index) {
  const current = Math.max(0, music.currentLyricIndex)
  return Math.min(MAX_DISTANCE, Math.abs(index - current))
}

function seekToLine(line) {
  if (!music.duration) return
  music.seek((line.time / music.duration) * 100)
}

function showCurrentTrack() {
  const list = trackList.value
  const row = list?.querySelector('.track-item.active')
  if (row) list.scrollTop = row.offsetTop - (list.clientHeight - row.offsetHeight) / 2
}

function scrollBehavior() {
  return prefersReducedMotion() ? 'auto' : 'smooth'
}

function scrollToLyric(index) {
  const container = lyricsContainer.value
  const element = lyricElements[index]
  if (!container || !element) return
  const top =
    element.offsetTop - container.clientHeight * FOCUS_RATIO
  container.scrollTo({
    top: Math.max(0, top),
    behavior: scrollBehavior()
  })
}

watch(
  [
    activeTab,
    () => music.currentLyricIndex,
    () => music.currentTrackId,
    () => music.lyricLines.length
  ],
  async ([tab], [previousTab] = []) => {
    await nextTick()
    const container = lyricsContainer.value
    if (activeTab.value === 'playlist' && tab !== previousTab) showCurrentTrack()
    if (activeTab.value !== 'lyrics' || !container) return
    if (music.currentLyricIndex < 0) {
      container.scrollTo({ top: 0, behavior: scrollBehavior() })
      return
    }
    scrollToLyric(music.currentLyricIndex)
  },
  { immediate: true }
)
</script>

<style scoped>
.music-page {
  height: 100%;
  overflow-x: hidden;
  overflow-y: auto;
  padding: 36px 48px 40px;
  color: #fff;
}
.music-inner {
  width: 100%;
  max-width: 1080px;
  margin: 0 auto;
}
.music-head {
  margin-bottom: 20px;
}
.eyebrow {
  margin: 0 0 6px;
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 0.18em;
  opacity: 0.78;
}
h1 {
  margin: 0;
  font-size: 34px;
  line-height: 1.2;
}
.subtitle {
  margin: 8px 0 0;
  font-size: 14px;
  opacity: 0.82;
}
.player-slot {
  min-height: 260px;
  height: 260px;
  flex-shrink: 0;
}
.view-tabs {
  position: sticky;
  top: 12px;
  z-index: 10;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
  margin: 18px 0;
  padding: 6px;
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.34);
  box-shadow: 0 10px 28px rgba(18, 38, 63, 0.18);
  -webkit-backdrop-filter: var(--liquid-filter);
  backdrop-filter: var(--liquid-filter);
}
/* 选中标签的白底是一整块滑块，在两个标签之间滑动。 */
.view-tabs::before {
  position: absolute;
  top: 6px;
  bottom: 6px;
  left: 6px;
  width: calc(50% - 9px);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 6px 18px rgba(18, 38, 63, 0.16);
  content: '';
  transition: transform 0.5s var(--ease-out);
}
.view-tabs.second::before {
  transform: translateX(calc(100% + 6px));
}
.view-tab {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 11px 14px;
  border: none;
  border-radius: 14px;
  background: transparent;
  color: var(--glass-muted);
  font: inherit;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.2s ease, color 0.3s ease;
}
.view-tab:hover:not(.active) {
  background: rgba(255, 255, 255, 0.25);
  color: #22344c;
}
.view-tab.active {
  color: var(--glass-accent);
}
.view-tab:focus-visible,
.track-item:focus-visible {
  outline: 2px solid #4f46e5;
  outline-offset: -3px;
}
.view-tab svg {
  width: 18px;
  height: 18px;
  flex: none;
}
.lyrics-view {
  position: relative;
  isolation: isolate;
  width: 100%;
  max-width: 960px;
  margin: 12px auto 0;
  padding: 0 8px 24px;
  color: #f8fafc;
  perspective: 1200px;
  perspective-origin: 50% 50%;
}
.lyrics-view,
.playlist-card {
  animation: panel-in 0.6s var(--ease-out);
}
@keyframes panel-in {
  from {
    opacity: 0;
    translate: 0 22px;
  }
}
.lyrics-view::before {
  position: absolute;
  inset: 60px -40px 1px;
  z-index: -1;
  background: radial-gradient(
    ellipse at 50% 50%,
    rgba(2, 6, 23, 0.52) 0%,
    rgba(2, 6, 23, 0.28) 48%,
    rgba(2, 6, 23, 0) 78%
  );
  filter: blur(18px);
  content: '';
  pointer-events: none;
}
.lyrics-caption {
  margin: 0 0 16px;
  color: rgba(226, 232, 240, 0.78);
  font-size: 13px;
  line-height: 1.5;
  text-shadow: 0 2px 12px rgba(2, 6, 23, 0.7);
}
.lyrics-state {
  margin: 0;
  padding: 18px 0;
  color: rgba(226, 232, 240, 0.82);
  font-size: 15px;
  line-height: 1.8;
  text-shadow: 0 2px 12px rgba(2, 6, 23, 0.7);
}
.lyrics-state.error {
  color: #fecaca;
}
.lyrics-list {
  --lyrics-height: clamp(420px, 56vh, 620px);
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 2px;
  height: var(--lyrics-height);
  box-sizing: border-box;
  padding: calc(var(--lyrics-height) * 0.3) 0 calc(var(--lyrics-height) * 0.6);
  overflow-y: auto;
  overflow-x: hidden;
  overscroll-behavior: contain;
  scrollbar-width: none;
  -webkit-mask-image: linear-gradient(transparent, #000 22%, #000 68%, transparent);
  mask-image: linear-gradient(transparent, #000 22%, #000 68%, transparent);
}
.lyrics-stage {
  width: 100%;
  transform: rotateY(26deg) rotateX(3deg);
  transform-origin: center center;
  will-change: transform;
}
.lyrics-list::-webkit-scrollbar {
  display: none;
}
/* 离当前句越远越淡、越模糊，形成景深；当前句用缩放放大，不改变排版，滚动位置更准。 */
.lyric-line {
  width: fit-content;
  max-width: 66%;
  margin: 0;
  padding: 10px 0;
  color: #f1f5f9;
  cursor: pointer;
  filter: blur(calc(max(0, var(--distance) - 1) * 0.55px));
  font-size: 24px;
  font-weight: 500;
  line-height: 1.65;
  overflow-wrap: anywhere;
  text-shadow:
    0 2px 5px rgba(2, 6, 23, 0.95),
    0 0 24px rgba(2, 6, 23, 0.65);
  opacity: calc(0.86 - var(--distance) * 0.11);
  transform-origin: left center;
  transition:
    transform 0.6s var(--ease-out),
    opacity 0.5s ease,
    filter 0.5s ease;
}
/* 手动浏览歌词时全部清晰显示。 */
.lyrics-list:hover .lyric-line:not(.active) {
  filter: none;
  opacity: 0.78;
}
.lyrics-list .lyric-line:not(.active):hover {
  opacity: 1;
}
.lyric-line.active {
  color: #fff;
  filter: none;
  font-weight: 600;
  opacity: 1;
  transform: scale(1.48);
  text-shadow:
    0 4px 14px rgba(2, 6, 23, 0.92),
    0 0 36px rgba(125, 211, 252, 0.38);
}
.playlist-card {
  display: flex;
  flex-direction: column;
  max-height: 620px;
  padding: 16px 18px;
  overflow: hidden;
  border-radius: 28px;
  color: #22344c;
}
.state {
  margin: 0;
  padding: 12px 2px;
  color: var(--glass-muted);
  font-size: 14px;
  line-height: 1.7;
}
.track-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-height: 0;
  overflow-y: auto;
  padding-right: 4px;
  scrollbar-color: rgba(30, 58, 95, 0.35) transparent;
  scrollbar-width: thin;
}
.track-item {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  padding: 9px 12px;
  border: 1px solid transparent;
  border-radius: 14px;
  background: transparent;
  color: #22344c;
  text-align: left;
  cursor: pointer;
  transition: background 0.18s ease, border-color 0.18s ease, color 0.18s ease;
}
.track-item:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.5);
}
.track-item .track-cover {
  transition: transform 0.4s var(--ease-spring), box-shadow 0.3s ease;
}
.track-item:hover:not(:disabled) .track-cover {
  box-shadow: 0 8px 18px rgba(18, 38, 63, 0.24);
  transform: scale(1.1);
}
.track-item.active {
  border-color: rgba(129, 140, 248, 0.26);
  background: linear-gradient(
    90deg,
    rgba(255, 255, 255, 0.72),
    rgba(255, 255, 255, 0.4)
  );
  color: var(--glass-accent);
}
.track-item.unavailable {
  opacity: 0.7;
  cursor: not-allowed;
}
.track-index {
  display: grid;
  width: 26px;
  flex-shrink: 0;
  place-items: center;
  color: var(--glass-muted);
  font-family: var(--font-mono);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.track-item.active .track-index {
  color: var(--glass-accent);
}
.track-wave {
  display: inline-flex;
  align-items: flex-end;
  justify-content: center;
  gap: 2px;
  width: 16px;
  height: 16px;
}
.track-wave i {
  width: 2px;
  height: 100%;
  border-radius: 2px;
  background: currentColor;
  transform-origin: bottom;
  animation: wave 0.9s ease-in-out infinite;
}
.track-wave i:nth-child(2) {
  animation-delay: 0.15s;
}
.track-wave i:nth-child(3) {
  animation-delay: 0.3s;
}
.track-wave.paused i {
  animation-play-state: paused;
  opacity: 0.7;
}
@media (prefers-reduced-motion: reduce) {
  .track-wave i {
    animation: none;
  }
  .lyric-line,
  .view-tabs::before,
  .track-item .track-cover {
    transition: none;
  }
  .lyrics-view,
  .playlist-card {
    animation: none;
  }
}
@keyframes wave {
  0%,
  100% {
    transform: scaleY(0.35);
  }
  50% {
    transform: scaleY(1);
  }
}
.track-cover {
  position: relative;
  display: grid;
  width: 42px;
  height: 42px;
  flex-shrink: 0;
  place-items: center;
  overflow: hidden;
  border-radius: 10px;
  background: linear-gradient(
    135deg,
    rgba(191, 219, 254, 0.85),
    rgba(251, 207, 232, 0.8)
  );
  color: #6366f1;
  font-size: 18px;
}
.track-cover::before {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  content: '♪';
  color: #6366f1;
  font-size: 18px;
}
.track-cover img {
  position: relative;
  z-index: 1;
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.track-meta {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.track-meta strong,
.track-meta span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.track-meta strong {
  font-size: 14px;
}
.track-meta span {
  color: var(--glass-muted);
  font-size: 12px;
}
.track-item.active .track-meta strong,
.track-item.active .track-meta span {
  color: var(--glass-accent);
}
.track-flag {
  flex-shrink: 0;
  color: var(--glass-danger);
  font-size: 11px;
}
@media (max-width: 900px) {
  .music-page {
    padding: 26px 22px 32px;
  }
  .view-tabs {
    top: 8px;
  }
}
@media (max-width: 700px) {
  .music-page {
    padding: 22px 16px 28px;
  }
  .lyrics-view {
    padding: 6px 2px 40px;
  }
  .lyrics-stage {
    transform: rotateY(14deg) rotateX(2deg);
  }
  .lyric-line {
    max-width: 74%;
    font-size: 21px;
  }
  .lyric-line.active {
    transform: scale(1.32);
  }
  .track-item {
    gap: 10px;
    padding: 8px;
  }
  .track-cover {
    width: 38px;
    height: 38px;
  }
}
</style>
