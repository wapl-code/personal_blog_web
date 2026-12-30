<template>
  <section class="page">
    <div class="page-inner">
      <PageHeader title="照片墙" :lead="photos.length ? `共 ${photos.length} 张照片` : ''">
        <RouterLink v-if="photos.length" to="/photos/wall" class="btn btn-primary">
          进入照片球
          <AppIcon name="arrow-right" :size="16" />
        </RouterLink>
      </PageHeader>

      <LoadError v-if="error" :message="error" @retry="loadPhotos" />
      <div v-else-if="loading" class="collage" role="status">
        <span class="visually-hidden">正在打开照片墙…</span>
        <span
          v-for="tile in SKELETON_TILES"
          :key="tile.index"
          class="tile skeleton"
          :class="tile.shape"
        ></span>
      </div>
      <EmptyState v-else-if="loaded && !photos.length" title="照片墙还没有照片">
        <RouterLink v-if="isAdmin" to="/admin/photo-wall" class="btn btn-secondary">
          去后台挑选照片
        </RouterLink>
      </EmptyState>

      <template v-else-if="photos.length">
        <div class="collage" role="group" aria-label="照片预览">
          <button
            v-for="tile in tiles"
            :key="photos[tile.index].id"
            v-reveal="tile.index"
            v-tilt
            type="button"
            class="tile zoom-parent"
            :class="tile.shape"
            :aria-label="`查看${photos[tile.index].alt}`"
            @click="openPhoto($event, tile.index)"
          >
            <span class="frame is-zoom">
              <img
                v-if="!broken.has(photos[tile.index].id)"
                alt=""
                :loading="tile.index < 5 ? 'eager' : 'lazy'"
                decoding="async"
                v-bind="mediaImage(photos[tile.index].url, TILE_SIZE[tile.shape[0]])"
                @error="broken.add(photos[tile.index].id)"
              />
              <span v-else class="tile-broken"><AppIcon name="photo" :size="24" /></span>
            </span>
          </button>
        </div>
        <RouterLink v-if="photos.length > tiles.length" to="/photos/wall" class="text-link more">
          还有 {{ photos.length - tiles.length }} 张，在照片球里看
          <AppIcon name="arrow-right" :size="16" />
        </RouterLink>
      </template>
    </div>

    <PhotoViewer v-model:index="viewerIndex" :photos="photos" :origin="viewerOrigin" />
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref, shallowRef } from 'vue'
import { errorMessage } from '../../api/http.js'
import { listPhotoWall } from '../../api/photoWall.js'
import PhotoViewer from '../../components/community/PhotoViewer.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import PageHeader from '../../components/ui/PageHeader.vue'
import { useAuthStore } from '../../stores/auth.js'
import { mediaImage } from '../../utils/media.js'

const MAX_TILES = 18
// 横图放进方格会裁掉两侧，所以比格子本身宽一些。
const TILE_SIZE = {
  wide: { desktop: 1120, phone: 100 },
  big: { desktop: 760, phone: 100 },
  tall: { desktop: 400, phone: 50 },
  small: { desktop: 400, phone: 50 }
}
// 每一块占满 4 列 2 行（窄屏 2 列 4 行），任意张数拼出来都是完整的矩形。
const BLOCKS = {
  1: ['wide'],
  2: ['big', 'big'],
  3: ['big', 'tall', 'tall'],
  4: ['big', 'tall', 'small', 'small'],
  5: ['big', 'small', 'small', 'small', 'small']
}
// 大图依次靠左、靠右、居中。
const SIDES = ['at-left', 'at-right', 'at-center']
const SKELETON_TILES = collageTiles(9)

const authStore = useAuthStore()
const photos = shallowRef([])
const loading = ref(true)
const loaded = ref(false)
const error = ref('')
const broken = reactive(new Set())
const viewerIndex = ref(-1)
const viewerOrigin = shallowRef(null)

const isAdmin = computed(() => authStore.isAdmin)
const tiles = computed(() => collageTiles(Math.min(photos.value.length, MAX_TILES)))

/** 5 张一块和 4 张一块交替；不让最后一块只剩一张。 */
function collageTiles(count) {
  const result = []
  for (let block = 0; result.length < count; block += 1) {
    const left = count - result.length
    const want = block % 2 ? 4 : 5
    const size = left <= 5 ? left : left - want === 1 ? want - 1 : want
    for (const shape of BLOCKS[size]) {
      const side = shape === 'big' && size > 2 ? SIDES[block % SIDES.length] : ''
      result.push({ index: result.length, shape: [shape, side] })
    }
  }
  return result
}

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

function openPhoto(event, index) {
  viewerOrigin.value = event.currentTarget.getBoundingClientRect()
  viewerIndex.value = index
}

onMounted(loadPhotos)
</script>

<style scoped>
.page-inner {
  container-type: inline-size;
}
.collage {
  display: grid;
  grid-auto-flow: dense;
  grid-auto-rows: 17cqw;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--sp-2);
}
.tile {
  position: relative;
  padding: 0;
  border: none;
  border-radius: var(--r-md);
  background: none;
  cursor: zoom-in;
}
/* 倾斜时像从墙上抬起来。 */
.tile[data-tilt] {
  box-shadow: 0 22px 44px rgba(4, 7, 20, calc(var(--tilt-light) * 0.7));
  scale: calc(1 + var(--tilt-light) * 0.02);
}
.tile.skeleton {
  background: var(--surface-2);
}
.tile .frame {
  display: block;
  height: 100%;
}
.big {
  grid-row: span 2;
  grid-column: span 2;
}
.big.at-right {
  grid-column: 3 / span 2;
}
.big.at-center {
  grid-column: 2 / span 2;
}
.wide {
  grid-row: span 2;
  grid-column: span 4;
}
.tall {
  grid-row: span 2;
}
.tile-broken {
  display: grid;
  height: 100%;
  place-items: center;
  color: var(--text-3);
}
.more {
  min-height: 44px;
  margin-top: var(--sp-4);
  text-shadow: var(--sky-shadow);
}
@media (max-width: 600px) {
  .collage {
    grid-auto-rows: 36cqw;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .big,
  .big.at-right,
  .big.at-center,
  .wide {
    grid-column: span 2;
  }
}
</style>
