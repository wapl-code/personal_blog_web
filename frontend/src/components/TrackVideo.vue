<template>
  <Teleport to="body">
    <div class="dialog-scrim" @click.self="music.closeVideo()">
      <section
        ref="panel"
        class="dialog track-video-dialog"
        role="dialog"
        aria-modal="true"
        tabindex="-1"
        aria-labelledby="track-video-title"
      >
        <header>
          <div class="heading">
            <h2 id="track-video-title" class="clamp-1">{{ track.title }}</h2>
            <p class="clamp-1">{{ track.artist }}</p>
          </div>
          <button type="button" class="icon-btn" aria-label="关闭视频" @click="music.closeVideo()">
            <AppIcon name="close" />
          </button>
        </header>
        <iframe
          class="video"
          :src="playerUrl"
          :title="`${track.title} 的视频`"
          allow="autoplay; fullscreen; encrypted-media; picture-in-picture"
          allowfullscreen
          referrerpolicy="no-referrer"
        ></iframe>
        <footer>
          <span>视频由 B 站网友上传，用 B 站官方播放器播放</span>
          <a :href="pageUrl" target="_blank" rel="noopener noreferrer">
            去 B 站看
            <AppIcon name="external" :size="14" />
          </a>
        </footer>
      </section>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useDialogFocus } from '../composables/useDialogFocus.js'
import { useMusicStore } from '../stores/music.js'
import AppIcon from './ui/AppIcon.vue'

const music = useMusicStore()
const panel = ref(null)
// 打开期间歌曲不会变，关闭时父组件会直接移除弹窗。
const track = music.videoTrack

const videoId = encodeURIComponent(track.video_id)
const playerUrl = `https://player.bilibili.com/player.html?bvid=${videoId}&autoplay=0&danmaku=0`
const pageUrl = `https://www.bilibili.com/video/${videoId}/`

useDialogFocus(
  computed(() => Boolean(music.videoTrack)),
  panel,
  { onClose: () => music.closeVideo() }
)
</script>

<style scoped>
/* 矮屏时按高度收窄，标题和链接始终留在屏幕里。 */
.track-video-dialog {
  width: min(100%, 880px, calc((100dvh - 200px) * 16 / 9));
  min-width: min(100%, 300px);
}
header,
footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-4);
}
.heading {
  min-width: 0;
}
.heading h2 {
  font-size: var(--fs-lg);
}
.heading p {
  color: var(--text-2);
  font-size: var(--fs-sm);
}
.video {
  display: block;
  width: 100%;
  margin: var(--sp-4) 0;
  aspect-ratio: 16 / 9;
  border: none;
  border-radius: var(--r-md);
  background: #000;
}
footer {
  flex-wrap: wrap;
  gap: var(--sp-2) var(--sp-4);
  color: var(--text-2);
  font-size: var(--fs-sm);
}
footer a {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-1);
  color: var(--accent);
}
</style>
