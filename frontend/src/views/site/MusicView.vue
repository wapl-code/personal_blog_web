<template>
  <section class="page music-page">
    <div class="page-inner music-inner">
      <PageHeader class="music-title" title="音乐" />

      <div v-reveal v-tilt="5" class="card music-player">
        <MusicPlayer variant="full" />
      </div>

      <div v-liquid class="segmented liquid music-tabs" role="tablist" aria-label="音乐内容">
        <button
          id="lyrics-tab"
          type="button"
          role="tab"
          :aria-selected="activeTab === 'lyrics'"
          aria-controls="music-lyrics"
          @click="activeTab = 'lyrics'"
        >
          歌词
        </button>
        <button
          id="playlist-tab"
          type="button"
          role="tab"
          :aria-selected="activeTab === 'playlist'"
          aria-controls="music-playlist"
          @click="activeTab = 'playlist'"
        >
          播放列表
        </button>
      </div>

      <section
        v-if="activeTab === 'lyrics'"
        id="music-lyrics"
        v-tilt="0"
        class="card music-panel lyrics-view"
        role="tabpanel"
        aria-labelledby="lyrics-tab"
      >
        <div
          v-if="music.lyricState === 'loading' || (loading && !music.currentTrack)"
          class="lyrics-skeleton"
          role="status"
        >
          <span class="visually-hidden">
            {{ music.currentTrack ? '正在读取歌词…' : '正在加载音乐…' }}
          </span>
          <span
            v-for="width in [62, 48, 74, 40, 56]"
            :key="width"
            class="skeleton"
            :style="{ width: `${width}%` }"
          ></span>
        </div>
        <p v-else-if="!music.currentTrack" class="panel-state">
          {{ music.error || '播放歌曲后这里会显示歌词' }}
        </p>
        <p v-else-if="music.lyricState === 'error'" class="panel-state is-error" role="alert">
          {{ music.lyricError || '歌词加载失败' }}
        </p>
        <p v-else-if="!music.lyricLines.length" class="panel-state">这首歌暂时没有歌词</p>
        <div v-else ref="lyricsContainer" class="lyrics-list">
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
      </section>

      <section
        v-else
        id="music-playlist"
        v-tilt="0"
        class="card music-panel"
        role="tabpanel"
        aria-labelledby="playlist-tab"
      >
        <div v-if="loading && !music.tracks.length" class="track-list" role="status">
          <span class="visually-hidden">正在读取歌单…</span>
          <span v-for="n in 6" :key="n" class="track-item">
            <span class="track-index"></span>
            <span class="skeleton track-cover"></span>
            <span class="track-meta">
              <span class="skeleton track-line"></span>
              <span class="skeleton track-line is-short"></span>
            </span>
          </span>
        </div>
        <p v-else-if="!music.tracks.length" class="panel-state">
          {{ music.error || '歌单里暂时没有歌曲' }}
        </p>
        <div v-else ref="trackList" v-fluid="'.track-item'" class="track-list has-fluid">
          <div v-for="(track, index) in music.tracks" :key="track.id" class="track-row">
            <button
              type="button"
              class="track-item"
              :class="{ active: track.id === music.currentTrackId }"
              :disabled="!track.audio_url"
              :aria-current="track.id === music.currentTrackId ? 'true' : undefined"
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
                <template v-else>{{ index + 1 }}</template>
              </span>
              <span class="frame track-cover">
                <img
                  v-if="track.cover_url && !brokenCovers.has(track.id)"
                  :src="track.cover_url"
                  alt=""
                  loading="lazy"
                  decoding="async"
                  referrerpolicy="no-referrer"
                  @error="markCoverBroken(track.id)"
                />
                <AppIcon v-else name="music" />
              </span>
              <span class="track-meta">
                <strong :title="track.title">{{ track.title }}</strong>
                <span>{{ track.artist }}</span>
              </span>
              <span v-if="!music.isTrackAvailable(track)" class="track-flag">
                {{ track.audio_url ? '播放失败，点击重试' : '无音源' }}
              </span>
              <span v-else-if="music.isPreview(track)" class="track-flag">试听片段</span>
            </button>
            <button
              v-if="track.video_id"
              type="button"
              class="icon-btn track-video"
              title="听完整版（B 站视频）"
              :aria-label="`听完整版：${track.title}`"
              aria-haspopup="dialog"
              @click="music.openVideo(track)"
            >
              <AppIcon name="video" />
            </button>
          </div>
        </div>
      </section>
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'
import MusicPlayer from '../../components/MusicPlayer.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import PageHeader from '../../components/ui/PageHeader.vue'
import { prefersReducedMotion } from '../../utils/motion.js'
import { useMusicStore } from '../../stores/music.js'

const music = useMusicStore()
const activeTab = ref('lyrics')
const brokenCovers = reactive(new Set())
const lyricsContainer = ref(null)
const trackList = ref(null)
const lyricElements = []
// 超过这个距离的歌词不再继续变淡。
const MAX_DISTANCE = 5
// 当前句停在歌词区域偏上的位置，下面留给还没唱到的内容。
const FOCUS_RATIO = 0.3

const loading = computed(
  () => music.isLoading || (!music.initialized && !music.error)
)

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
  padding-bottom: var(--sp-5);
}
/* 整页占满一屏：播放器停在左侧，只有右侧的歌词和歌单滚动。矮屏时封面跟着缩小。 */
.music-inner {
  --player: clamp(272px, calc(100dvh - 430px), 380px);
  display: grid;
  grid-template-areas:
    'title tabs'
    'player panel';
  grid-template-columns: var(--player) minmax(0, 1fr);
  grid-template-rows: auto minmax(0, 1fr);
  column-gap: 20px;
  height: 100%;
  min-height: 600px;
}
.music-title {
  grid-area: title;
}
.music-player {
  grid-area: player;
  align-self: start;
  padding: var(--sp-5);
}
.music-tabs {
  grid-area: tabs;
  align-self: start;
  justify-self: start;
  margin-top: 3px;
}
.music-panel {
  grid-area: panel;
  min-width: 0;
  min-height: 0;
  padding: var(--sp-4) var(--sp-5);
  overflow: hidden;
}
.panel-state {
  color: var(--text-2);
}
.panel-state.is-error {
  color: var(--danger);
}

/* 歌词面板侧过来：左边近、右边远，鼠标移动时角度跟着变一点。 */
.lyrics-view {
  --turn: 16deg;
  container-type: size;
  transform: perspective(1100px) rotateY(calc(var(--turn) - var(--tilt-x, 0) * 9deg))
    rotateX(calc(var(--tilt-y, 0) * -5deg));
  transform-origin: left center;
  /* 近处一侧露出玻璃的厚度。 */
  box-shadow:
    var(--highlight),
    -1px 0 0 rgba(255, 255, 255, 0.5),
    -3px 1px 0 rgba(196, 212, 244, 0.3),
    -6px 2px 0 rgba(150, 172, 220, 0.18),
    -22px 26px 60px rgba(6, 10, 26, 0.42);
  animation: swing-in 700ms var(--ease);
}
@keyframes swing-in {
  from {
    opacity: 0;
    transform: perspective(1100px) rotateY(0deg);
  }
}
.lyrics-skeleton {
  display: grid;
  gap: var(--sp-5);
}
.lyrics-skeleton .skeleton {
  height: 28px;
}
.lyrics-list {
  position: relative;
  height: 100%;
  /* 底部留白让最后一句也能停在焦点位置。 */
  padding: var(--sp-2) 0 65cqh;
  overflow: hidden auto;
  overscroll-behavior: contain;
  scrollbar-width: none;
  mask-image: linear-gradient(transparent, #000 var(--sp-5), #000 68%, transparent);
}
.lyrics-list::-webkit-scrollbar {
  display: none;
}
/* 离当前句越远越淡、越小、越靠后；只用变换，换句时不会重新排版。 */
.lyric-line {
  width: fit-content;
  max-width: 90%;
  padding: var(--sp-3) 0;
  color: var(--text-2);
  cursor: pointer;
  font-size: var(--fs-xl);
  font-weight: 600;
  line-height: 1.45;
  opacity: calc(0.86 - var(--distance) * 0.05);
  overflow-wrap: anywhere;
  transform: translateX(calc(var(--distance) * 7px)) scale(calc(1 - var(--distance) * 0.045));
  transform-origin: left center;
  transition:
    color var(--dur-3) ease,
    opacity var(--dur-3) ease,
    transform 480ms var(--ease);
}
/* 手动浏览歌词时不再变淡。 */
.lyrics-list:hover .lyric-line:not(.active) {
  opacity: 0.8;
}
.lyrics-list .lyric-line:not(.active):hover {
  color: var(--text-1);
  opacity: 1;
}
.lyric-line.active {
  color: var(--accent);
  opacity: 1;
  text-shadow: 0 10px 22px rgba(6, 10, 26, 0.55);
  transform: scale(1.1);
}

.track-list {
  position: relative;
  height: 100%;
  overflow-y: auto;
  overscroll-behavior: contain;
}
.track-row {
  display: flex;
  align-items: center;
  border-bottom: 1px solid var(--line);
}
.track-video {
  flex: none;
  color: var(--text-2);
}
.track-item {
  display: flex;
  flex: 1;
  align-items: center;
  gap: var(--sp-4);
  width: 100%;
  min-width: 0;
  min-height: 64px;
  padding: var(--sp-2) var(--sp-3) var(--sp-2) 0;
  border: none;
  background: transparent;
  color: var(--text-1);
  text-align: left;
  transition: background var(--dur-1) ease;
}
.track-item:focus-visible {
  outline-offset: -2px;
}
.track-item:disabled :is(.track-cover, strong) {
  opacity: 0.5;
}
.track-index {
  display: grid;
  flex: none;
  width: 32px;
  place-items: center;
  color: var(--text-3);
  font-size: var(--fs-sm);
  font-variant-numeric: tabular-nums;
}
.track-cover {
  display: grid;
  flex: none;
  width: 44px;
  height: 44px;
  place-items: center;
  border-radius: var(--r-sm);
  color: var(--text-3);
}
.track-meta {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}
.track-meta > :not(.skeleton) {
  overflow: hidden;
  line-height: var(--lh-ui);
  text-overflow: ellipsis;
  white-space: nowrap;
}
.track-meta strong {
  font-weight: 500;
}
.track-meta span {
  color: var(--text-3);
  font-size: var(--fs-sm);
}
.track-line {
  width: 40%;
  height: 14px;
}
.track-line.is-short {
  width: 22%;
  height: 12px;
  margin-top: var(--sp-2);
}
.track-item.active :is(strong, .track-index) {
  color: var(--accent);
}
.track-flag {
  flex: none;
  color: var(--text-3);
  font-size: var(--fs-xs);
}
.track-wave {
  display: flex;
  align-items: flex-end;
  gap: 2px;
  height: 14px;
}
.track-wave i {
  width: 2px;
  height: 100%;
  background: currentColor;
  transform-origin: bottom;
  animation: wave 0.9s ease-in-out infinite;
}
.track-wave i:nth-child(2) {
  animation-delay: -0.6s;
}
.track-wave i:nth-child(3) {
  animation-delay: -0.3s;
}
.track-wave.paused i {
  animation-play-state: paused;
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

@media (max-width: 1200px) {
  .music-inner {
    --player: clamp(272px, calc(100dvh - 430px), 320px);
  }
}
@media (max-width: 900px) {
  .lyrics-view {
    --turn: 10deg;
  }
  .music-inner {
    grid-template-areas:
      'title'
      'player'
      'tabs'
      'panel';
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto auto auto minmax(0, 1fr);
  }
  .music-player,
  .music-panel {
    padding: var(--sp-4);
  }
  .music-title {
    margin-bottom: var(--sp-5);
  }
  .music-tabs {
    margin: var(--sp-5) 0 var(--sp-3);
  }
}
@media (max-width: 600px) {
  .music-page {
    padding-bottom: var(--page-x);
  }
  .music-title {
    margin-bottom: var(--sp-4);
  }
  .lyric-line {
    padding: var(--sp-2) 0;
    font-size: var(--fs-lg);
  }
  .track-item {
    gap: var(--sp-3);
    padding-right: 0;
  }
  .track-index {
    width: 24px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .track-wave i {
    animation: none;
  }
  .track-wave i:nth-child(odd) {
    transform: scaleY(0.6);
  }
  .lyric-line,
  .track-item {
    transition: none;
  }
  .lyrics-view {
    animation: none;
  }
}
</style>
