<template>
  <div class="photo-wall-page">
    <div class="wall-glow wall-glow-one" aria-hidden="true"></div>
    <div class="wall-glow wall-glow-two" aria-hidden="true"></div>

    <header class="wall-topbar">
      <div class="wall-brand">
        <p class="wall-kicker">WAPL · PHOTO WALL</p>
        <h1>照片墙</h1>
      </div>
      <div class="wall-top-actions">
        <span v-if="!loading && !error" class="wall-count">
          {{ photos.length }} 张照片
        </span>
        <RouterLink to="/photos" class="wall-back">← 返回照片墙</RouterLink>
      </div>
    </header>

    <main class="wall-stage" :aria-busy="loading">
      <p v-if="loading" class="wall-state">正在打开展览……</p>
      <div v-else-if="error" class="wall-state wall-state-error" role="alert">
        <p>{{ error }}</p>
        <button type="button" class="wall-retry" @click="loadPhotos">
          重新加载
        </button>
      </div>
      <div v-else-if="!photos.length" class="wall-state wall-state-empty">
        <p>照片墙还没有照片。</p>
        <RouterLink v-if="isAdmin" to="/admin/photo-wall">
          去后台挑选照片
        </RouterLink>
      </div>
      <PhotoBall v-else :images="ballImages" @select="selectPhoto" />
    </main>

    <p
      v-if="!loading && !error && photos.length"
      class="wall-hint"
    >
      拖动旋转 · 点击照片查看大图
    </p>

    <div
      v-if="selectedPhoto"
      class="photo-modal"
      role="dialog"
      aria-modal="true"
      :aria-label="selectedPhoto.alt || '照片大图'"
      @click.self="closeModal"
    >
      <button
        type="button"
        class="photo-modal-close"
        aria-label="关闭大图"
        @click="closeModal"
      >
        ×
      </button>
      <figure class="photo-modal-figure">
        <img :src="selectedPhoto.url" :alt="selectedPhoto.alt" />
      </figure>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import PhotoBall from '../../components/PhotoBall.vue'
import { listPhotoWall } from '../../api/photoWall.js'
import { useAuthStore } from '../../stores/auth.js'
import { mediaUrl } from '../../utils/media.js'

const authStore = useAuthStore()
const photos = ref([])
const loading = ref(true)
const error = ref('')
const selectedPhoto = ref(null)

const ballImages = computed(() =>
  photos.value.map((photo) => ({
    id: photo.media_id,
    url: mediaUrl(photo.url, 512),
    alt: photo.original_name
  }))
)
const isAdmin = computed(() => authStore.isAdmin)

async function loadPhotos() {
  loading.value = true
  error.value = ''
  try {
    photos.value = (await listPhotoWall()).items
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '照片墙加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

function selectPhoto(photo) {
  const original = photos.value.find((item) => item.media_id === photo.id)
  selectedPhoto.value = original
    ? { id: original.media_id, url: original.url, alt: original.original_name }
    : photo
}

function closeModal() {
  selectedPhoto.value = null
}

function handleKeydown(event) {
  if (event.key === 'Escape' && selectedPhoto.value) {
    closeModal()
  }
}

onMounted(() => {
  loadPhotos()
  window.addEventListener('keydown', handleKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<style scoped>
.photo-wall-page {
  position: relative;
  width: 100%;
  height: 100vh;
  height: 100dvh;
  overflow: hidden;
  background:
    radial-gradient(circle at 50% 44%, #1e3a5f 0%, #070e19 56%, #03060c 100%);
  color: #fff;
}
.wall-glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(90px);
  opacity: 0.28;
  pointer-events: none;
}
.wall-glow-one {
  top: -18vmax;
  left: -14vmax;
  width: 48vmax;
  height: 48vmax;
  background: #1d4ed8;
}
.wall-glow-two {
  right: -16vmax;
  bottom: -22vmax;
  width: 44vmax;
  height: 44vmax;
  background: #0e7490;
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
  color: rgba(255, 255, 255, 0.55);
  font-size: 11px;
  letter-spacing: 3px;
}
.wall-brand h1 {
  margin: 0;
  font-size: 32px;
  line-height: 1.1;
}
.wall-top-actions {
  display: flex;
  align-items: center;
  gap: 14px;
}
.wall-count {
  padding: 6px 12px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.07);
  color: rgba(255, 255, 255, 0.72);
  font-size: 12px;
  backdrop-filter: blur(8px);
}
.wall-back {
  color: rgba(255, 255, 255, 0.8);
  font-size: 13px;
  text-decoration: none;
}
.wall-back:hover {
  color: #fff;
}
.wall-stage {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  padding: 86px 24px 64px;
}
.wall-state {
  max-width: 460px;
  margin: 0;
  padding: 22px 26px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.08);
  color: rgba(255, 255, 255, 0.82);
  font-size: 14px;
  line-height: 1.8;
  text-align: center;
  backdrop-filter: blur(14px);
}
.wall-state p {
  margin: 0;
}
.wall-state-error {
  color: #fecaca;
}
.wall-state-empty a {
  display: inline-block;
  margin-top: 10px;
  color: #7dd3fc;
  font-size: 13px;
  text-decoration: none;
}
.wall-retry {
  margin-top: 12px;
  padding: 8px 14px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  border-radius: 9px;
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
  cursor: pointer;
}
.wall-hint {
  position: absolute;
  bottom: 26px;
  left: 50%;
  z-index: 5;
  margin: 0;
  color: rgba(255, 255, 255, 0.46);
  font-size: 12px;
  letter-spacing: 1px;
  pointer-events: none;
  transform: translateX(-50%);
}
.photo-modal {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 46px;
  background: rgba(0, 0, 0, 0.88);
  backdrop-filter: blur(12px);
  animation: modal-fade 0.25s ease;
}
.photo-modal-close {
  position: absolute;
  top: 26px;
  right: 30px;
  display: grid;
  width: 48px;
  height: 48px;
  padding: 0;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.08);
  color: #fff;
  font-size: 30px;
  line-height: 1;
  cursor: pointer;
}
.photo-modal-close:hover {
  background: rgba(255, 255, 255, 0.17);
}
.photo-modal-figure {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
  max-width: 92vw;
  max-height: 90vh;
  margin: 0;
}
.photo-modal-figure img {
  display: block;
  max-width: 90vw;
  max-height: 80vh;
  object-fit: contain;
  border-radius: 14px;
  box-shadow: 0 24px 80px rgba(0, 0, 0, 0.6);
  animation: modal-zoom 0.3s ease;
}
@keyframes modal-fade {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}
@keyframes modal-zoom {
  from {
    opacity: 0;
    transform: scale(0.92);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}
@media (max-width: 768px) {
  .wall-topbar {
    padding: 18px 18px;
  }
  .wall-brand h1 {
    font-size: 24px;
  }
  .wall-count {
    display: none;
  }
  .wall-top-actions {
    gap: 10px;
  }
  .wall-stage {
    padding: 76px 10px 64px;
  }
  .wall-hint {
    bottom: 18px;
    font-size: 11px;
  }
  .photo-modal {
    padding: 18px;
  }
  .photo-modal-close {
    top: 14px;
    right: 14px;
    width: 42px;
    height: 42px;
    font-size: 26px;
  }
}
</style>
