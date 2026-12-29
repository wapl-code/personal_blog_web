<template>
  <div class="photo-wall-page">
    <div class="wall-sky" aria-hidden="true">
      <div class="wall-nebula"></div>
      <div class="wall-stars"></div>
      <div class="wall-stars is-bright"></div>
      <div class="wall-meteor"></div>
    </div>

    <header class="wall-topbar">
      <div class="wall-brand">
        <p class="wall-kicker">WAPL · PHOTO WALL</p>
        <h1>照片墙</h1>
      </div>
      <div class="wall-top-actions">
        <span v-if="!loading && !error" class="wall-count">
          {{ photos.length }} 张照片
        </span>
        <RouterLink to="/photos" class="wall-back">
          <span aria-hidden="true">←</span> 返回照片墙
        </RouterLink>
      </div>
    </header>

    <main class="wall-stage" :aria-busy="loading">
      <div v-if="loading" class="wall-loading" role="status">
        <span class="wall-loading-orbit" aria-hidden="true"></span>
        正在打开展览……
      </div>
      <LoadError v-else-if="error" :message="error" @retry="loadPhotos" />
      <div v-else-if="loaded && !photos.length" class="wall-state-empty">
        <p>照片墙还没有照片。</p>
        <RouterLink v-if="isAdmin" to="/admin/photo-wall">
          去后台挑选照片
        </RouterLink>
      </div>
      <div v-else-if="photos.length" class="wall-ball">
        <div class="wall-halo" aria-hidden="true"></div>
        <div class="wall-orbit" aria-hidden="true"></div>
        <div class="wall-orbit is-second" aria-hidden="true"></div>
        <PhotoBall
          :images="ballImages"
          :paused="selectedIndex >= 0"
          @select="openPhoto"
        />
      </div>
    </main>

    <p
      v-if="!loading && !error && photos.length"
      class="wall-hint"
    >
      拖动旋转 · 点击照片查看大图
    </p>

    <PhotoViewer v-model:index="selectedIndex" :photos="photos" :origin="viewerOrigin" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref, shallowRef } from 'vue'
import { errorMessage } from '../../api/http.js'
import { listPhotoWall } from '../../api/photoWall.js'
import PhotoViewer from '../../components/community/PhotoViewer.vue'
import LoadError from '../../components/LoadError.vue'
import PhotoBall from '../../components/PhotoBall.vue'
import { useAuthStore } from '../../stores/auth.js'
import { mediaUrl } from '../../utils/media.js'

const authStore = useAuthStore()
const isAdmin = computed(() => authStore.isAdmin)

const photos = shallowRef([])
const loading = ref(true)
const loaded = ref(false)
const error = ref('')

const selectedIndex = ref(-1)
const viewerOrigin = shallowRef(null)

const ballImages = computed(() =>
  photos.value.map((photo) => ({ ...photo, url: mediaUrl(photo.url, 512) }))
)

async function loadPhotos() {
  loading.value = true
  error.value = ''
  try {
    photos.value = (await listPhotoWall()).items.map((photo, index) => ({
      id: photo.media_id,
      url: photo.url,
      alt: `第 ${index + 1} 张照片`
    }))
    loaded.value = true
  } catch (exception) {
    error.value = errorMessage(exception, '照片墙加载失败，请稍后再试')
  } finally {
    loading.value = false
  }
}

function openPhoto(item, origin) {
  viewerOrigin.value = origin || null
  selectedIndex.value = photos.value.findIndex((photo) => photo.id === item.id)
}

onMounted(loadPhotos)
</script>

<style scoped>
.photo-wall-page {
  position: relative;
  width: 100%;
  height: 100vh;
  height: 100dvh;
  overflow: hidden;
  background: linear-gradient(180deg, #050b1c 0%, #0b1a3a 46%, #1b1b4b 76%, #35205c 100%);
  color: #fff;
}

/* 夜空：全部是静态图案，只改变透明度和位移，不需要逐帧重绘。 */
.wall-sky,
.wall-nebula,
.wall-stars {
  position: absolute;
  inset: 0;
  pointer-events: none;
}
.wall-sky {
  overflow: hidden;
}
.wall-nebula {
  inset: -12%;
  background:
    radial-gradient(38% 30% at 16% 20%, rgba(56, 189, 248, 0.34), transparent 70%),
    radial-gradient(44% 26% at 78% 14%, rgba(45, 212, 191, 0.26), transparent 70%),
    radial-gradient(40% 40% at 88% 78%, rgba(217, 70, 239, 0.28), transparent 70%),
    radial-gradient(46% 38% at 12% 92%, rgba(251, 146, 120, 0.26), transparent 70%),
    radial-gradient(34% 34% at 50% 48%, rgba(99, 102, 241, 0.3), transparent 72%);
  animation: nebula-drift 38s ease-in-out infinite alternate;
}
@keyframes nebula-drift {
  from {
    transform: translate(-2%, -1.5%) scale(1);
  }
  to {
    transform: translate(2.5%, 2%) scale(1.06);
  }
}
.wall-stars {
  background-image:
    radial-gradient(1px 1px at 24px 38px, #fff, transparent 1.6px),
    radial-gradient(1px 1px at 132px 92px, #cfe6ff, transparent 1.6px),
    radial-gradient(1.3px 1.3px at 210px 214px, #fff, transparent 2px),
    radial-gradient(1px 1px at 70px 176px, #ffe3f3, transparent 1.6px),
    radial-gradient(1px 1px at 268px 54px, #fff, transparent 1.6px),
    radial-gradient(1.2px 1.2px at 172px 288px, #d7e8ff, transparent 1.8px),
    radial-gradient(1px 1px at 44px 264px, #fff, transparent 1.6px);
  background-size: 310px 330px;
  opacity: 0.62;
}
.wall-stars.is-bright {
  background-image:
    radial-gradient(1.8px 1.8px at 90px 120px, #fff, transparent 3px),
    radial-gradient(1.6px 1.6px at 380px 300px, #bfe3ff, transparent 3px),
    radial-gradient(2px 2px at 260px 470px, #ffe9c7, transparent 3.4px),
    radial-gradient(1.6px 1.6px at 510px 70px, #fff, transparent 3px);
  background-size: 570px 540px;
  animation: twinkle 5.5s ease-in-out infinite alternate;
}
@keyframes twinkle {
  from {
    opacity: 0.35;
  }
  to {
    opacity: 1;
  }
}
/* 偶尔划过一颗流星。 */
.wall-meteor {
  position: absolute;
  top: 9%;
  left: 62%;
  width: 190px;
  height: 2px;
  border-radius: 2px;
  background: linear-gradient(90deg, #fff, rgba(186, 230, 253, 0.6) 22%, transparent);
  opacity: 0;
  animation: meteor 13s linear 3s infinite;
}
@keyframes meteor {
  0% {
    opacity: 0;
    transform: rotate(-28deg) translateX(0);
  }
  1.5% {
    opacity: 1;
  }
  8% {
    opacity: 0;
    transform: rotate(-28deg) translateX(-620px);
  }
  100% {
    opacity: 0;
    transform: rotate(-28deg) translateX(-620px);
  }
}
.wall-topbar {
  position: absolute;
  top: 0;
  right: 0;
  left: 0;
  z-index: 10;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
  padding: 30px 42px;
  pointer-events: none;
}
.wall-brand,
.wall-top-actions {
  pointer-events: auto;
}
.wall-kicker {
  margin: 0 0 7px;
  color: rgba(255, 255, 255, 0.66);
  font-size: 11px;
  letter-spacing: 3px;
}
.wall-brand h1 {
  margin: 0;
  font-size: 32px;
  line-height: 1.1;
  text-shadow: 0 0 32px rgba(125, 211, 252, 0.55);
}
.wall-top-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}
.wall-count,
.wall-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  box-sizing: border-box;
  min-height: 40px;
  padding: 0 16px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.09);
  color: rgba(255, 255, 255, 0.88);
  font-size: 13px;
}
.wall-count {
  border-color: transparent;
  background: none;
  font-size: 12px;
}
.wall-back {
  text-decoration: none;
  transition: background 0.25s ease;
}
.wall-back span {
  transition: translate 0.35s var(--ease-spring);
}
.wall-back:hover {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
}
.wall-back:hover span {
  translate: -4px 0;
}
.wall-back:focus-visible {
  outline: 2px solid #7dd3fc;
  outline-offset: 3px;
}
.wall-stage {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  padding: 60px 24px 44px;
}
.wall-ball {
  position: relative;
  display: grid;
  place-items: center;
  animation: ball-in 1.5s var(--ease-out) both;
}
@keyframes ball-in {
  from {
    opacity: 0;
    transform: scale(0.72);
  }
}
/* 球心的光晕和两条轨道，让照片像绕着一颗星球。 */
.wall-halo {
  position: absolute;
  width: 92%;
  aspect-ratio: 1;
  border-radius: 50%;
  background:
    radial-gradient(circle, rgba(165, 210, 255, 0.3) 0%, rgba(99, 102, 241, 0.2) 34%, transparent 68%);
  pointer-events: none;
  animation: halo-breathe 7s ease-in-out infinite alternate;
}
@keyframes halo-breathe {
  to {
    opacity: 0.6;
    transform: scale(1.08);
  }
}
.wall-orbit {
  position: absolute;
  width: 112%;
  aspect-ratio: 1;
  box-sizing: border-box;
  border: 1px solid rgba(165, 210, 255, 0.34);
  border-radius: 50%;
  pointer-events: none;
  transform: rotate(-16deg) scaleY(0.27);
}
.wall-orbit.is-second {
  width: 124%;
  border-color: rgba(240, 171, 252, 0.26);
  transform: rotate(-16deg) scaleY(0.32);
}
.wall-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 22px;
  color: rgba(255, 255, 255, 0.86);
  font-size: 14px;
}
.wall-loading-orbit {
  width: 64px;
  height: 64px;
  box-sizing: border-box;
  border: 1px solid rgba(165, 210, 255, 0.4);
  border-top: 2px solid #fff;
  border-radius: 50%;
  animation: orbit-spin 1.4s linear infinite;
}
@keyframes orbit-spin {
  to {
    transform: rotate(360deg);
  }
}
.wall-state-empty {
  max-width: 460px;
  padding: 22px 26px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.1);
  color: rgba(255, 255, 255, 0.9);
  font-size: 14px;
  line-height: 1.8;
  text-align: center;
}
.wall-state-empty p {
  margin: 0;
}
.wall-state-empty a {
  display: inline-block;
  margin-top: 10px;
  color: #7dd3fc;
  font-size: 13px;
  text-decoration: none;
}
.wall-hint {
  position: absolute;
  bottom: 22px;
  left: 50%;
  z-index: 5;
  margin: 0;
  color: rgba(255, 255, 255, 0.78);
  font-size: 12px;
  letter-spacing: 1px;
  pointer-events: none;
  text-shadow: 0 1px 8px rgba(5, 11, 28, 0.9);
  transform: translateX(-50%);
  white-space: nowrap;
}
@media (max-width: 768px) {
  .wall-topbar {
    padding: 18px;
  }
  .wall-brand h1 {
    font-size: 24px;
  }
  .wall-count {
    display: none;
  }
  .wall-back {
    min-height: 44px;
  }
  .wall-stage {
    padding: 76px 0 64px;
  }
  .wall-state-empty a {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .wall-nebula,
  .wall-stars.is-bright,
  .wall-ball,
  .wall-halo,
  .wall-meteor {
    animation: none;
  }
  .wall-back,
  .wall-back span {
    transition: none;
  }
}
</style>
