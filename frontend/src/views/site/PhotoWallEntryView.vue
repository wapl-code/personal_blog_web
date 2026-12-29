<template>
  <section class="photos-entry">
    <div class="photos-entry-inner">
      <header class="photos-entry-header">
        <p class="photos-kicker">WAPL · PHOTO WALL</p>
        <h1>照片墙</h1>
        <p class="photos-lead">把一些喜欢的瞬间放在这里，转动照片球，慢慢看。</p>
      </header>

      <LoadError v-if="error" :message="error" @retry="loadPhotos" />
      <div v-else-if="loading" class="photos-skeleton shimmer">
        <p class="photos-loading" role="status">正在打开照片墙……</p>
      </div>
      <div
        v-else-if="loaded && !photos.length"
        v-tilt="12"
        class="photos-empty liquid-glass"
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

      <template v-else-if="photos.length">
        <article v-reveal v-tilt="8" class="photos-entry-card liquid-glass">
          <!-- 与右侧按钮去同一个地方，读屏和键盘只需要按钮。 -->
          <RouterLink
            to="/photos/wall"
            class="photos-fan"
            tabindex="-1"
            aria-hidden="true"
          >
            <span
              v-for="photo in fan"
              :key="photo.id"
              class="fan-photo"
              :style="{ '--offset': photo.offset, '--depth': Math.abs(photo.offset) }"
            >
              <img :src="mediaUrl(photo.url, 600)" alt="" decoding="async" />
            </span>
          </RouterLink>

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

        <div v-if="film.length" v-reveal="2" class="film" role="group" aria-label="照片预览">
          <div v-for="(row, rowIndex) in film" :key="rowIndex" class="film-row">
            <div
              class="film-track"
              :class="{ 'is-reverse': rowIndex % 2 }"
              :style="{ animationDuration: `${row.length * 7}s` }"
            >
              <!-- 同样的照片排两遍，滚到一半时接回开头。 -->
              <div v-for="copy in 2" :key="copy" class="film-half" :aria-hidden="copy === 2">
                <button
                  v-for="photo in row"
                  :key="photo.id"
                  type="button"
                  class="film-photo"
                  :tabindex="copy === 2 ? -1 : 0"
                  :aria-label="`查看${photo.alt}`"
                  @click="openPhoto($event, photo)"
                >
                  <img
                    :src="mediaUrl(photo.url, 400)"
                    alt=""
                    loading="lazy"
                    decoding="async"
                  />
                </button>
              </div>
            </div>
          </div>
        </div>
      </template>
    </div>

    <PhotoViewer v-model:index="viewerIndex" :photos="photos" :origin="viewerOrigin" />
  </section>
</template>

<script setup>
import { computed, onMounted, ref, shallowRef } from 'vue'
import { errorMessage } from '../../api/http.js'
import { listPhotoWall } from '../../api/photoWall.js'
import PhotoViewer from '../../components/community/PhotoViewer.vue'
import LoadError from '../../components/LoadError.vue'
import { useAuthStore } from '../../stores/auth.js'
import { mediaUrl } from '../../utils/media.js'

const FAN_SIZE = 5
// 照片太少时循环滚动会露出重复，只显示扇形预览。
const FILM_MIN = 8
const FILM_TWO_ROWS = 16

const authStore = useAuthStore()
const photos = shallowRef([])
const loading = ref(true)
const loaded = ref(false)
const error = ref('')
const viewerIndex = ref(-1)
const viewerOrigin = shallowRef(null)

const isAdmin = computed(() => authStore.isAdmin)
// 第一张放在最中间，其余依次向两边展开。
const fan = computed(() => {
  const picked = photos.value.slice(0, FAN_SIZE)
  return picked.map((photo, index) => {
    const step = Math.ceil(index / 2)
    return { ...photo, offset: index % 2 ? -step : step }
  })
})
const film = computed(() => {
  const all = photos.value
  if (all.length < FILM_MIN) return []
  if (all.length < FILM_TWO_ROWS) return [all]
  const middle = Math.ceil(all.length / 2)
  return [all.slice(0, middle), all.slice(middle)]
})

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

function openPhoto(event, photo) {
  viewerOrigin.value = event.currentTarget.getBoundingClientRect()
  viewerIndex.value = photos.value.indexOf(photo)
}

onMounted(loadPhotos)
</script>

<style scoped>
.photos-entry {
  height: 100%;
  overflow-x: hidden;
  overflow-y: auto;
  padding: 36px 48px;
}
.photos-entry-inner {
  display: flex;
  flex-direction: column;
  gap: 26px;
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
.photos-skeleton {
  height: 400px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  border-radius: 30px;
  background: rgba(255, 255, 255, 0.16);
}
.photos-loading {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: 0;
  overflow: hidden;
  clip-path: inset(50%);
}
.photos-empty {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 24px 26px;
  border-radius: 20px;
  color: var(--glass-text);
  font-size: 14px;
  line-height: 1.7;
}
.photos-empty strong {
  color: #12263f;
  font-size: 20px;
}
.photos-entry-card {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
  gap: clamp(20px, 3vw, 44px);
  align-items: center;
  padding: clamp(20px, 2.6vw, 34px);
  border-radius: 30px;
  color: #12263f;
}

/* 一叠照片，鼠标移上来时像扇子一样展开。 */
.photos-fan {
  position: relative;
  display: block;
  height: clamp(280px, 27vw, 350px);
  container-type: size;
}
.fan-photo {
  position: absolute;
  top: 50%;
  left: 50%;
  z-index: calc(5 - var(--depth));
  height: 78cqh;
  aspect-ratio: 3 / 4;
  box-sizing: border-box;
  overflow: hidden;
  border: 6px solid #fff;
  border-radius: 16px;
  background: #dbe4f0;
  box-shadow: 0 18px 40px rgba(4, 12, 28, 0.32);
  transform: translate(-50%, -50%) translateX(calc(var(--offset) * 9cqw))
    translateY(calc(var(--depth) * 2.4cqh)) rotate(calc(var(--offset) * 5deg))
    scale(calc(1 - var(--depth) * 0.06));
  transition:
    transform 0.8s var(--ease-out),
    box-shadow 0.4s ease;
}
.photos-entry-card:hover .fan-photo,
.photos-entry-card:focus-within .fan-photo {
  transform: translate(-50%, -50%) translateX(calc(var(--offset) * 15cqw))
    translateY(calc(var(--depth) * var(--depth) * 2.6cqh)) rotate(calc(var(--offset) * 9deg))
    scale(calc(1 - var(--depth) * 0.06));
}
.fan-photo img {
  display: block;
  width: 100%;
  height: 100%;
  border-radius: 10px;
  object-fit: cover;
}
.photos-entry-kicker {
  margin: 0 0 10px;
  color: var(--glass-accent);
  font-size: 11px;
  letter-spacing: 3px;
}
.photos-entry-copy h2 {
  margin: 0 0 12px;
  font-size: 26px;
  line-height: 1.3;
}
.photos-entry-copy > p:not(.photos-entry-kicker) {
  max-width: 430px;
  margin: 0;
  color: var(--glass-text);
  font-size: 15px;
  line-height: 1.8;
}
.photos-enter-button {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 48px;
  margin-top: 24px;
  padding: 0 26px;
  border-radius: 999px;
  background: linear-gradient(120deg, #1d4ed8, #6d28d9);
  box-shadow:
    0 14px 30px rgba(67, 56, 202, 0.36),
    inset 0 1px 0 rgba(255, 255, 255, 0.35);
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  text-decoration: none;
  transition:
    translate 0.3s var(--ease-out),
    box-shadow 0.3s ease;
}
.photos-enter-button span {
  transition: translate 0.4s var(--ease-spring);
}
.photos-enter-button:hover {
  box-shadow:
    0 18px 38px rgba(67, 56, 202, 0.5),
    inset 0 1px 0 rgba(255, 255, 255, 0.35);
  translate: 0 -2px;
}
.photos-enter-button:hover span {
  translate: 6px 0;
}
.photos-enter-button:focus-visible,
.photos-admin-link:focus-visible {
  outline: 2px solid #1d4ed8;
  outline-offset: 3px;
}
.photos-admin-link {
  align-self: flex-start;
  margin-top: 8px;
  color: var(--glass-link);
  font-size: 13px;
  text-decoration: none;
}
.photos-admin-link:hover {
  text-decoration: underline;
}

/* 胶片：两行照片缓慢地向相反方向滑动，鼠标移上来或聚焦时停下。 */
.film {
  display: flex;
  flex-direction: column;
  gap: 12px;
  overflow: hidden;
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 7%, #000 93%, transparent);
  mask-image: linear-gradient(90deg, transparent, #000 7%, #000 93%, transparent);
}
.film-row {
  padding: 6px 0;
}
.film-track {
  display: flex;
  width: max-content;
  animation: film-slide 100s linear infinite;
}
.film-track.is-reverse {
  animation-direction: reverse;
}
.film:hover .film-track,
.film:focus-within .film-track {
  animation-play-state: paused;
}
@keyframes film-slide {
  to {
    transform: translateX(-50%);
  }
}
.film-half {
  display: flex;
  gap: 12px;
  padding-right: 12px;
}
.film-photo {
  position: relative;
  width: 168px;
  height: 112px;
  flex: none;
  padding: 0;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.16);
  box-shadow: 0 10px 24px rgba(4, 12, 28, 0.28);
  cursor: zoom-in;
  transition:
    scale 0.4s var(--ease-out),
    border-color 0.3s ease;
}
.film-photo img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.film-photo:hover {
  z-index: 1;
  border-color: #fff;
  scale: 1.07;
}
.film-photo:focus-visible {
  outline: 3px solid #7dd3fc;
  outline-offset: -3px;
}
@media (max-width: 900px) {
  .photos-entry {
    padding: 24px 20px;
  }
  .photos-entry-card {
    grid-template-columns: minmax(0, 1fr);
    padding: 22px 20px 26px;
  }
  .photos-fan {
    height: 250px;
  }
  .photos-entry-copy h2 {
    font-size: 22px;
  }
  .photos-admin-link {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
  }
  .film-photo {
    width: 132px;
    height: 92px;
  }
}
/* 触屏没有悬停，直接展开一些。 */
@media (hover: none) {
  .fan-photo {
    transform: translate(-50%, -50%) translateX(calc(var(--offset) * 14cqw))
      translateY(calc(var(--depth) * var(--depth) * 2.2cqh)) rotate(calc(var(--offset) * 7deg))
      scale(calc(1 - var(--depth) * 0.06));
  }
}
@media (prefers-reduced-motion: reduce) {
  .fan-photo,
  .film-photo,
  .photos-enter-button,
  .photos-enter-button span {
    transition: none;
  }
  .film-row {
    padding-bottom: 10px;
    overflow-x: auto;
    scrollbar-color: rgba(255, 255, 255, 0.45) transparent;
    scrollbar-width: thin;
  }
  .film-track {
    animation: none;
  }
  .film-half[aria-hidden='true'] {
    display: none;
  }
}
</style>
