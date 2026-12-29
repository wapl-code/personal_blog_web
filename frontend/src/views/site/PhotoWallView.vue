<template>
  <div class="wall">
    <header class="wall-bar">
      <RouterLink v-liquid to="/photos" class="btn liquid wall-back">
        <AppIcon name="arrow-left" />
        返回
      </RouterLink>
      <h1 class="visually-hidden">照片球</h1>
      <span v-if="!loading && !error && photos.length" class="wall-count">
        {{ photos.length }} 张照片
      </span>
    </header>

    <main class="wall-stage" :aria-busy="loading">
      <p v-if="loading" class="wall-loading" role="status">正在打开照片墙…</p>
      <LoadError v-else-if="error" :message="error" @retry="loadPhotos" />
      <EmptyState v-else-if="loaded && !photos.length" title="照片墙还没有照片">
        <RouterLink v-if="isAdmin" to="/admin/photo-wall" class="btn btn-secondary">
          去后台挑选照片
        </RouterLink>
      </EmptyState>
      <PhotoBall
        v-else-if="photos.length"
        class="wall-ball"
        :images="ballImages"
        :paused="selectedIndex >= 0"
        @select="openPhoto"
      />
    </main>

    <p v-if="!loading && !error && photos.length" class="wall-hint">
      拖动旋转，点击照片看大图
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
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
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
.wall {
  position: relative;
  display: flex;
  flex-direction: column;
  height: 100vh;
  height: 100dvh;
  overflow: hidden;
  /* 几颗静态星点，不铺满，也不闪烁。 */
  background:
    radial-gradient(1px 1px at 9% 18%, rgba(255, 255, 255, 0.5) 60%, transparent),
    radial-gradient(1px 1px at 17% 72%, rgba(255, 255, 255, 0.3) 60%, transparent),
    radial-gradient(1.5px 1.5px at 26% 38%, rgba(255, 255, 255, 0.34) 60%, transparent),
    radial-gradient(1px 1px at 38% 90%, rgba(255, 255, 255, 0.4) 60%, transparent),
    radial-gradient(1px 1px at 52% 8%, rgba(255, 255, 255, 0.4) 60%, transparent),
    radial-gradient(1.5px 1.5px at 71% 24%, rgba(255, 255, 255, 0.42) 60%, transparent),
    radial-gradient(1px 1px at 78% 83%, rgba(255, 255, 255, 0.34) 60%, transparent),
    radial-gradient(1px 1px at 86% 52%, rgba(255, 255, 255, 0.3) 60%, transparent),
    radial-gradient(1.5px 1.5px at 94% 12%, rgba(255, 255, 255, 0.5) 60%, transparent),
    radial-gradient(75vmin 65vmin at 50% 48%, rgba(74, 98, 160, 0.26), transparent),
    var(--canvas);
}
/* 工具条浮在球的上方，球可以用满整个高度。 */
.wall-bar {
  position: absolute;
  inset: 0 0 auto;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-4);
  padding: var(--sp-4) var(--sp-5) 0;
  pointer-events: none;
}
.wall-bar > * {
  pointer-events: auto;
}
.wall-back {
  border-radius: var(--r-full);
}
.wall-count,
.wall-hint {
  color: var(--text-2);
  font-size: var(--fs-sm);
  font-variant-numeric: tabular-nums;
}
.wall-stage {
  display: grid;
  flex: 1;
  min-height: 0;
  padding: 0 var(--sp-4);
  place-items: center;
}
.wall-loading {
  color: var(--text-2);
}
.wall-ball {
  animation: ball-in var(--dur-3) var(--ease) both;
}
@keyframes ball-in {
  from {
    opacity: 0;
    scale: 0.96;
  }
}
.wall-hint {
  position: absolute;
  right: 0;
  bottom: var(--sp-4);
  left: 0;
  text-align: center;
  pointer-events: none;
}
@media (max-width: 768px) {
  .wall-bar {
    padding: var(--sp-3) var(--sp-4) 0;
  }
  .wall-stage {
    padding: 0;
  }
  .wall-hint {
    bottom: var(--sp-5);
  }
}
@media (prefers-reduced-motion: reduce) {
  .wall-ball {
    animation: none;
  }
}
</style>
