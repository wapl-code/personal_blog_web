<template>
  <section class="photos-entry">
    <div class="photos-entry-inner">
      <header class="photos-entry-header">
        <p class="photos-kicker">WAPL · PHOTO WALL</p>
        <h1>照片墙</h1>
        <p class="photos-lead">把一些喜欢的瞬间放在这里，转动照片球，慢慢看。</p>
      </header>

      <p
        v-if="error"
        v-tilt="12"
        class="photos-state photos-state-error liquid-glass liquid-glass-error"
        role="alert"
      >
        {{ error }}
        <button type="button" class="photos-retry" @click="loadPhotos">
          重新加载
        </button>
      </p>
      <p v-else-if="loading" v-tilt="12" class="photos-state liquid-glass">
        正在打开照片墙……
      </p>
      <div
        v-else-if="!photos.length"
        v-tilt="12"
        class="photos-state photos-empty liquid-glass"
      >
        <strong>照片墙还没有照片</strong>
        <span>在后台挑选照片之后，这里就可以进入了。</span>
        <RouterLink
          v-if="isAdmin"
          to="/admin/photo-wall"
          class="photos-admin-link"
        >
          去后台挑选照片
        </RouterLink>
      </div>

      <article v-else v-tilt="14" class="photos-entry-card liquid-glass">
        <div class="photos-collage" :class="`photos-collage--${previewPhotos.length}`">
          <div
            v-for="(photo, index) in previewPhotos"
            :key="photo.media_id"
            class="photos-collage-tile"
          >
            <img
              :src="mediaUrl(photo.url, 600)"
              :alt="photo.original_name"
              loading="lazy"
              decoding="async"
            />
          </div>
          <div v-if="photos.length > 3" class="photos-more-count">
            +{{ photos.length - 3 }}
          </div>
        </div>

        <div class="photos-entry-copy">
          <p class="photos-entry-kicker">OPEN GALLERY</p>
          <h2>{{ photos.length }} 张照片，等你转动</h2>
          <p>
            拖动照片球旋转，点击照片查看大图。进入照片墙后会打开单独的全屏页面。
          </p>
          <RouterLink to="/photos/wall" class="photos-enter-button">
            进入照片墙
            <span aria-hidden="true">→</span>
          </RouterLink>
        </div>
      </article>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { listPhotoWall } from '../../api/photoWall.js'
import { useAuthStore } from '../../stores/auth.js'
import { mediaUrl } from '../../utils/media.js'

const authStore = useAuthStore()
const photos = ref([])
const loading = ref(true)
const error = ref('')

const previewPhotos = computed(() => photos.value.slice(0, 3))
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

onMounted(loadPhotos)
</script>

<style scoped>
.photos-entry {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.photos-entry-inner {
  display: flex;
  flex-direction: column;
  gap: 28px;
  width: 100%;
  max-width: 1180px;
  margin: 0 auto;
}
.photos-entry-header {
  color: #fff;
}
.photos-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.68);
  font-size: 11px;
  letter-spacing: 3px;
}
.photos-entry-header h1 {
  margin: 0 0 10px;
  font-size: 34px;
}
.photos-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.82);
  font-size: 14px;
  line-height: 1.7;
}
.photos-state {
  margin: 0;
  padding: 24px 26px;
  border-radius: 20px;
  color: #22344c;
  font-size: 14px;
  line-height: 1.7;
}
.photos-state-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  color: #991b1b;
}
.photos-retry {
  flex-shrink: 0;
  padding: 7px 12px;
  border: 1px solid rgba(153, 27, 27, 0.25);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.45);
  color: inherit;
  cursor: pointer;
}
.photos-empty {
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.photos-empty strong {
  color: #12263f;
  font-size: 20px;
}
.photos-entry-card {
  display: grid;
  grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.05fr);
  gap: clamp(24px, 4vw, 54px);
  align-items: center;
  padding: clamp(22px, 3vw, 36px);
  border-radius: 30px;
  color: #12263f;
}
.photos-collage {
  position: relative;
  display: grid;
  grid-template-columns: 1.25fr 1fr;
  grid-template-rows: 1fr 1fr;
  gap: 10px;
  aspect-ratio: 1;
  overflow: hidden;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.28);
}
.photos-collage-tile {
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  border-radius: 14px;
  background: rgba(18, 38, 63, 0.1);
}
.photos-collage-tile:first-child {
  grid-row: span 2;
}
.photos-collage--1 {
  grid-template-columns: 1fr;
  grid-template-rows: 1fr;
}
.photos-collage--1 .photos-collage-tile:first-child {
  grid-row: auto;
}
.photos-collage--2 {
  grid-template-columns: 1fr 1fr;
  grid-template-rows: 1fr;
}
.photos-collage--2 .photos-collage-tile:first-child {
  grid-row: auto;
}
.photos-collage-tile img {
  width: 100%;
  height: 100%;
  display: block;
  object-fit: cover;
}
.photos-more-count {
  position: absolute;
  right: 14px;
  bottom: 14px;
  display: grid;
  min-width: 44px;
  height: 44px;
  padding: 0 10px;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: 999px;
  background: rgba(18, 38, 63, 0.6);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  backdrop-filter: blur(8px);
}
.photos-entry-copy {
  padding: 0 8px 0 0;
}
.photos-entry-kicker {
  margin: 0 0 10px;
  color: #4f6f94;
  font-size: 11px;
  letter-spacing: 3px;
}
.photos-entry-copy h2 {
  margin: 0 0 12px;
  font-size: 20px;
  line-height: 1.25;
}
.photos-entry-copy p {
  max-width: 430px;
  margin: 0;
  color: var(--text-body);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
}
.photos-enter-button {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  margin-top: 24px;
  padding: 12px 20px;
  border-radius: 999px;
  background: #12263f;
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
  box-shadow: 0 12px 25px rgba(18, 38, 63, 0.24);
  transition: transform 0.2s ease, background 0.2s ease;
}
.photos-enter-button:hover {
  background: #1f3f68;
  transform: translateY(-2px);
}
.photos-admin-link {
  align-self: flex-start;
  margin-top: 8px;
  color: #2563eb;
  font-size: 13px;
  text-decoration: none;
}
.photos-admin-link:hover {
  text-decoration: underline;
}
@media (max-width: 900px) {
  .photos-entry {
    padding: 24px 20px;
  }
  .photos-entry-card {
    grid-template-columns: 1fr;
  }
  .photos-entry-copy {
    padding-right: 0;
  }
  .photos-collage {
    max-width: 520px;
  }
}
</style>
