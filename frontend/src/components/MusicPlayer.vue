<template>
  <section class="player" :class="`is-${variant}`" aria-label="音乐播放器">
    <template v-if="music.currentTrack">
      <div class="now">
        <!-- 外层卡片倾斜时，小封面浮在前面；大封面不动，图片在框里反向移动。 -->
        <span class="frame cover" :class="variant === 'full' ? 'is-zoom' : 'tilt-layer'">
          <img
            :src="coverSrc"
            alt=""
            referrerpolicy="no-referrer"
            decoding="async"
            @error="coverFailed = true"
          />
        </span>
        <div class="now-text">
          <h3 class="clamp-2" :title="music.currentTrack.title">{{ music.currentTrack.title }}</h3>
          <p class="clamp-1" :title="music.currentTrack.artist">{{ music.currentTrack.artist }}</p>
          <p v-if="isPreview || music.currentTrack.video_id" class="full-version">
            <span v-if="isPreview" class="tag">试听片段</span>
            <button
              v-if="music.currentTrack.video_id"
              type="button"
              class="btn btn-secondary btn-sm"
              aria-haspopup="dialog"
              @click="music.openVideo(music.currentTrack)"
            >
              <AppIcon name="video" :size="16" />
              听完整版
            </button>
          </p>
        </div>
      </div>

      <button
        v-if="music.networkError"
        type="button"
        class="btn btn-secondary btn-sm"
        @click="music.retry()"
      >
        <AppIcon name="refresh" :size="16" />
        {{ notice }}
      </button>
      <p v-else-if="notice" class="player-notice" role="status">{{ notice }}</p>

      <LyricsDisplay
        v-if="variant === 'compact'"
        class="lyrics"
        :lines="music.lyricTexts"
        :current="music.currentLyricIndex"
        :loading="music.lyricState === 'loading'"
        :error="music.lyricState === 'error' ? music.lyricError : ''"
      />

      <div class="progress-row">
        <input
          class="progress"
          type="range"
          min="0"
          max="100"
          step="0.1"
          :value="music.progress"
          :style="{ '--progress': `${music.progress}%` }"
          :disabled="!music.duration"
          aria-label="播放进度"
          :aria-valuetext="`${currentTimeText} / ${durationText}`"
          @input="handleSeek"
          @keydown="handleSeekKey"
        />
        <span class="time">{{ currentTimeText }}</span>
        <span class="time">{{ durationText }}</span>
      </div>

      <div class="controls">
        <button
          type="button"
          class="icon-btn"
          :aria-pressed="music.shuffleEnabled"
          :title="music.shuffleEnabled ? '随机播放：开' : '随机播放：关'"
          aria-label="随机播放"
          @click="music.toggleShuffle()"
        >
          <AppIcon name="shuffle" />
        </button>
        <button
          type="button"
          class="icon-btn skip previous"
          title="上一首"
          aria-label="上一首"
          @click="music.playPrevious()"
        >
          <AppIcon name="previous" :size="20" />
        </button>
        <button
          type="button"
          class="play"
          :title="music.isPlaying ? '暂停' : '播放'"
          :aria-label="music.isPlaying ? '暂停' : '播放'"
          @click="music.togglePlay()"
        >
          <AppIcon :name="music.isPlaying ? 'pause' : 'play'" :size="22" />
        </button>
        <button
          type="button"
          class="icon-btn skip"
          title="下一首"
          aria-label="下一首"
          @click="music.playNext()"
        >
          <AppIcon name="next" :size="20" />
        </button>
        <button
          type="button"
          class="icon-btn"
          :aria-pressed="music.autoplayEnabled"
          :title="`打开网站时自动播放：${music.autoplayEnabled ? '开' : '关'}（只对这个浏览器生效）`"
          aria-label="打开网站时自动播放"
          @click="music.setAutoplay(!music.autoplayEnabled)"
        >
          <AppIcon name="autoplay" />
        </button>
      </div>
    </template>

    <div v-else class="now">
      <span class="frame cover"><img :src="FALLBACK_COVER" alt="" decoding="async" /></span>
      <div class="now-text">
        <h3>{{ loading ? '正在加载音乐…' : '音乐暂时不可用' }}</h3>
        <p v-if="!loading">{{ music.error || '暂时没有可播放的歌曲' }}</p>
        <button
          v-if="!loading"
          type="button"
          class="btn btn-secondary btn-sm retry"
          @click="music.reload()"
        >
          重新加载
        </button>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useMusicStore } from '../stores/music.js'
import { formatTime } from '../utils/format.js'
import LyricsDisplay from './LyricsDisplay.vue'
import AppIcon from './ui/AppIcon.vue'

defineProps({
  // compact：首页侧栏里的小播放器，带三行歌词；full：音乐页的大封面。
  variant: { type: String, default: 'compact' }
})

// 没有封面时用听歌的鸭子。
const FALLBACK_COVER = '/cloud-600.webp'

const music = useMusicStore()
const coverFailed = ref(false)

const coverSrc = computed(() => {
  if (coverFailed.value) return FALLBACK_COVER
  return music.currentTrack?.cover_url || FALLBACK_COVER
})

const isPreview = computed(() => music.isPreview(music.currentTrack))

const loading = computed(
  () => music.isLoading || (!music.initialized && !music.error)
)

const currentTimeText = computed(() => formatTime(music.currentTime))
const durationText = computed(() => formatTime(music.duration))

// 出错或被浏览器拦下时才需要说明，其余时候按钮本身已经足够清楚。
const notice = computed(() => {
  if (music.error) return music.error
  return music.autoplayBlocked ? '点击页面空白处开始播放' : ''
})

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
</script>

<style scoped>
.player {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
  min-width: 0;
}
.now {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  min-width: 0;
}
.cover {
  flex: none;
  width: 72px;
  height: 72px;
  box-shadow: 0 10px 24px rgba(6, 10, 26, 0.4);
  --depth: 20;
}
.now-text {
  min-width: 0;
}
.now-text h3 {
  font-size: 16px;
}
.now-text p {
  margin-top: 2px;
  color: var(--text-2);
  font-size: 14px;
}
.now-text .full-version {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-2);
  margin-top: var(--sp-2);
}
.retry {
  margin-top: var(--sp-3);
}
.player-notice {
  color: var(--text-2);
  font-size: var(--fs-sm);
}
.progress-row {
  display: grid;
  grid-template-columns: 1fr auto;
}
.time {
  color: var(--text-2);
  font-size: var(--fs-xs);
  font-variant-numeric: tabular-nums;
}
.progress {
  --track: 3px;
  grid-column: 1 / -1;
  width: 100%;
  height: 20px;
  margin: 0;
  appearance: none;
  background: transparent;
  cursor: pointer;
}
.progress:not(:disabled):is(:hover, :active, :focus-visible) {
  --track: 5px;
}
.progress:disabled {
  cursor: default;
}
.progress::-webkit-slider-runnable-track {
  height: var(--track);
  border-radius: var(--r-full);
  background: linear-gradient(
    90deg,
    var(--accent) var(--progress),
    rgba(255, 255, 255, 0.16) var(--progress)
  );
}
.progress::-moz-range-track {
  height: var(--track);
  border-radius: var(--r-full);
  background: rgba(255, 255, 255, 0.16);
}
.progress::-moz-range-progress {
  height: var(--track);
  border-radius: var(--r-full);
  background: var(--accent);
}
.progress::-webkit-slider-thumb {
  width: 12px;
  height: 12px;
  margin-top: calc((var(--track) - 12px) / 2);
  appearance: none;
  border-radius: 50%;
  background: var(--text-1);
  transition: scale var(--dur-1) var(--ease), box-shadow var(--dur-1) ease;
}
.progress::-moz-range-thumb {
  width: 12px;
  height: 12px;
  border: none;
  border-radius: 50%;
  background: var(--text-1);
  transition: scale var(--dur-1) var(--ease), box-shadow var(--dur-1) ease;
}
.progress:not(:disabled):hover::-webkit-slider-thumb {
  scale: 1.25;
}
.progress:not(:disabled):hover::-moz-range-thumb {
  scale: 1.25;
}
/* 拖动时外圈变宽，手指或指针挡住滑块时也看得到。 */
.progress:not(:disabled):active::-webkit-slider-thumb {
  box-shadow: 0 0 0 6px rgba(255, 255, 255, 0.24);
}
.progress:not(:disabled):active::-moz-range-thumb {
  box-shadow: 0 0 0 6px rgba(255, 255, 255, 0.24);
}
.controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  /* 让两端图标与进度条左右对齐。 */
  margin: calc(-1 * var(--sp-2)) -11px 0;
}
.skip {
  color: var(--text-1);
}
.play {
  display: grid;
  width: 48px;
  height: 48px;
  padding: 0;
  place-items: center;
  border: none;
  border-radius: 50%;
  background: var(--text-1);
  color: var(--text-invert);
  box-shadow: 0 6px 18px rgba(6, 10, 26, 0.36);
  transition:
    background var(--dur-1) ease,
    box-shadow var(--dur-2) ease,
    transform var(--dur-2) var(--ease);
}
.play:hover {
  background: #fff;
  box-shadow: 0 10px 26px rgba(6, 10, 26, 0.48);
  transform: scale(1.07);
}
.play:active {
  transform: scale(0.94);
}
.controls .icon-btn {
  transition:
    background var(--dur-1) ease,
    color var(--dur-1) ease,
    transform var(--dur-1) var(--ease);
}
.controls .icon-btn:active {
  transform: scale(0.9);
}

.is-full .now {
  align-items: flex-start;
  flex-direction: column;
  gap: var(--sp-5);
}
.is-full .cover {
  width: 100%;
  height: auto;
  aspect-ratio: 1;
  border-radius: var(--r-lg);
}
.is-full .now-text h3 {
  font-size: var(--fs-lg);
}
.is-full .now-text p {
  font-size: var(--fs-base);
}
.is-full .play {
  width: 56px;
  height: 56px;
}
@media (max-width: 900px) {
  .is-full .now {
    align-items: center;
    flex-direction: row;
    gap: var(--sp-4);
  }
  .is-full .cover {
    width: 112px;
  }
}
/* 手机首页只留一行，歌词和进度在音乐页看。 */
@media (max-width: 600px) {
  .is-compact {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: var(--sp-2) var(--sp-3);
    align-items: center;
  }
  .is-compact > * {
    grid-column: 1 / -1;
  }
  .is-compact > .now:not(:only-child) {
    grid-column: 1;
  }
  .is-compact > .controls {
    grid-row: 1;
    grid-column: 2;
    gap: var(--sp-1);
    margin: 0;
  }
  .is-compact
    :is(.lyrics, .progress-row, .full-version, .previous, .controls .icon-btn:not(.skip)) {
    display: none;
  }
  .is-compact .now {
    gap: var(--sp-3);
  }
  .is-compact .cover {
    width: 48px;
    height: 48px;
  }
  .is-compact .play {
    width: 44px;
    height: 44px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .play,
  .controls .icon-btn,
  .progress::-webkit-slider-thumb {
    transition: none;
  }
  .progress::-moz-range-thumb {
    transition: none;
  }
  .play:hover,
  .play:active,
  .controls .icon-btn:active {
    transform: none;
  }
}
</style>
