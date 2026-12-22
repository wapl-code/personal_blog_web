<template>
  <div class="media-admin">
    <section class="media-panel">
      <header class="panel-header">
        <div>
          <p class="eyebrow">HOMEPAGE GALLERY</p>
          <h2>首页轮播图</h2>
          <p class="panel-hint">按顺序显示在首页左侧 1/3 区域，图片仅在登录后可访问。</p>
        </div>
        <span class="panel-count">{{ slides.length }} 张</span>
      </header>

      <p v-if="slidesError" class="notice notice-error" role="alert">{{ slidesError }}</p>
      <p v-else-if="slidesLoading" class="notice">正在加载首页轮播……</p>
      <div v-else-if="!slides.length" class="empty-state empty-state-compact">
        <strong>还没有首页轮播图</strong>
        <span>从下方媒体库上传图片，然后点击“设为首页轮播”。</span>
      </div>
      <div v-else class="slide-order-list">
        <article
          v-for="(slide, index) in slides"
          :key="slide.id"
          class="slide-order-item"
        >
          <span class="slide-order-index">{{ index + 1 }}</span>
          <div class="slide-order-thumb">
            <img :src="slide.url" :alt="slide.original_name" loading="lazy" />
          </div>
          <div class="slide-order-info">
            <strong :title="slide.original_name">{{ slide.original_name }}</strong>
            <span>第 {{ index + 1 }} 张</span>
          </div>
          <div class="slide-order-actions">
            <button
              type="button"
              class="mini-button"
              :disabled="slidesBusy || index === 0"
              title="上移"
              @click="moveSlide(index, -1)"
            >
              ↑
            </button>
            <button
              type="button"
              class="mini-button"
              :disabled="slidesBusy || index === slides.length - 1"
              title="下移"
              @click="moveSlide(index, 1)"
            >
              ↓
            </button>
            <button
              type="button"
              class="mini-button danger"
              :disabled="slidesBusy"
              @click="removeSlide(slide)"
            >
              移除
            </button>
          </div>
        </article>
      </div>
    </section>

    <section class="media-panel">
      <header class="panel-header">
        <div>
          <p class="eyebrow">MEDIA LIBRARY</p>
          <h2>媒体库 <span class="panel-count">{{ mediaTotal }} 张</span></h2>
          <p class="panel-hint">支持 JPG、PNG、WebP、GIF，单张不超过 8MB。</p>
        </div>
        <div class="upload-control">
          <input
            ref="fileInput"
            class="file-input"
            type="file"
            accept="image/jpeg,image/png,image/webp,image/gif"
            multiple
            @change="handleFiles"
          />
          <button
            type="button"
            class="primary-button"
            :disabled="uploading"
            @click="triggerUpload"
          >
            {{ uploading ? '上传中…' : '上传图片' }}
          </button>
        </div>
      </header>

      <p v-if="uploadError" class="notice notice-error" role="alert">{{ uploadError }}</p>
      <p v-else-if="uploadMessage" class="notice notice-success">{{ uploadMessage }}</p>
      <p v-if="mediaError" class="notice notice-error" role="alert">{{ mediaError }}</p>
      <p v-else-if="mediaLoading" class="notice">正在加载媒体库……</p>
      <div v-else-if="!mediaItems.length" class="empty-state">
        <strong>还没有图片</strong>
        <span>上传第一张图片，之后就可以用于首页轮播。</span>
      </div>

      <template v-else>
        <div class="media-grid">
          <article v-for="media in mediaItems" :key="media.id" class="media-card">
            <div class="media-thumb">
              <img :src="media.url" :alt="media.original_name" loading="lazy" />
            </div>
            <div class="media-info">
              <h3 :title="media.original_name">{{ media.original_name }}</h3>
              <p>{{ formatBytes(media.size) }} · {{ formatDate(media.created_at) }}</p>
            </div>
            <div class="media-actions">
              <span v-if="slideMediaIds.has(media.id)" class="in-slide-tag">
                首页轮播中
              </span>
              <button
                v-else
                type="button"
                class="secondary-button"
                :disabled="slidesBusy"
                @click="addSlide(media)"
              >
                设为首页轮播
              </button>
              <button
                type="button"
                class="danger-button"
                :disabled="deletingId === media.id || slideMediaIds.has(media.id)"
                :title="
                  slideMediaIds.has(media.id)
                    ? '请先从首页轮播中移除'
                    : '删除图片'
                "
                @click="removeMedia(media)"
              >
                {{ deletingId === media.id ? '删除中…' : '删除' }}
              </button>
            </div>
          </article>
        </div>

        <nav v-if="totalPages > 1" class="pager" aria-label="媒体分页">
          <button
            type="button"
            :disabled="mediaPage <= 1"
            @click="goToPage(mediaPage - 1)"
          >
            上一页
          </button>
          <span>第 {{ mediaPage }} / {{ totalPages }} 页</span>
          <button
            type="button"
            :disabled="mediaPage >= totalPages"
            @click="goToPage(mediaPage + 1)"
          >
            下一页
          </button>
        </nav>
      </template>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  addHomeSlide,
  deleteMedia,
  listAdminHomeSlides,
  listMedia,
  removeHomeSlide,
  reorderHomeSlides,
  uploadMedia
} from '../../api/media.js'
import { formatDate } from '../../utils/date.js'

const mediaPageSize = 24
const mediaItems = ref([])
const mediaTotal = ref(0)
const mediaPage = ref(1)
const mediaLoading = ref(true)
const mediaError = ref('')
const slides = ref([])
const slidesLoading = ref(true)
const slidesError = ref('')
const slidesBusy = ref(false)
const deletingId = ref(null)
const uploading = ref(false)
const uploadError = ref('')
const uploadMessage = ref('')
const fileInput = ref(null)

const slideMediaIds = computed(
  () => new Set(slides.value.map((slide) => slide.media_id))
)
const totalPages = computed(() =>
  Math.max(1, Math.ceil(mediaTotal.value / mediaPageSize))
)

function formatBytes(bytes) {
  if (!Number.isFinite(bytes)) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

async function loadSlides() {
  slidesLoading.value = true
  slidesError.value = ''
  try {
    slides.value = (await listAdminHomeSlides()).items
  } catch (exception) {
    if (exception?.status !== 401) {
      slidesError.value = exception?.message || '首页轮播加载失败，请稍后再试'
    }
  } finally {
    slidesLoading.value = false
  }
}

async function loadMedia() {
  mediaLoading.value = true
  mediaError.value = ''
  try {
    const data = await listMedia({
      page: mediaPage.value,
      page_size: mediaPageSize
    })
    mediaItems.value = data.items
    mediaTotal.value = data.total
  } catch (exception) {
    if (exception?.status !== 401) {
      mediaError.value = exception?.message || '媒体库加载失败，请稍后再试'
    }
  } finally {
    mediaLoading.value = false
  }
}

function triggerUpload() {
  fileInput.value?.click()
}

async function handleFiles(event) {
  const files = Array.from(event.target.files || [])
  event.target.value = ''
  if (!files.length) return
  uploading.value = true
  uploadError.value = ''
  uploadMessage.value = ''
  let completed = 0
  try {
    for (const file of files) {
      await uploadMedia(file)
      completed += 1
      uploadMessage.value = `正在上传 ${completed}/${files.length}张图片……`
    }
    uploadMessage.value = `已上传 ${completed} 张图片`
    mediaPage.value = 1
    await loadMedia()
  } catch (exception) {
    if (exception?.status !== 401) {
      uploadError.value = completed
        ? `已上传 ${completed} 张，后续上传失败：${exception?.message || '请稍后再试'}`
        : exception?.message || '图片上传失败，请稍后再试'
    }
    if (completed) {
      mediaPage.value = 1
      await loadMedia()
    }
  } finally {
    uploading.value = false
  }
}

function goToPage(nextPage) {
  if (nextPage < 1 || nextPage > totalPages.value || mediaLoading.value) return
  mediaPage.value = nextPage
  loadMedia()
}

async function addSlide(media) {
  if (slideMediaIds.value.has(media.id) || slidesBusy.value) return
  slidesBusy.value = true
  slidesError.value = ''
  try {
    await addHomeSlide(media.id)
    await loadSlides()
  } catch (exception) {
    if (exception?.status !== 401) {
      slidesError.value = exception?.message || '加入首页轮播失败，请稍后再试'
    }
  } finally {
    slidesBusy.value = false
  }
}

async function removeSlide(slide) {
  if (!window.confirm(`确定把《${slide.original_name}》移出首页轮播吗？`)) return
  slidesBusy.value = true
  slidesError.value = ''
  try {
    await removeHomeSlide(slide.id)
    await loadSlides()
  } catch (exception) {
    if (exception?.status !== 401) {
      slidesError.value = exception?.message || '移出首页轮播失败，请稍后再试'
    }
  } finally {
    slidesBusy.value = false
  }
}

async function moveSlide(index, direction) {
  const target = index + direction
  if (target < 0 || target >= slides.value.length || slidesBusy.value) return
  const ordered = [...slides.value]
  const [moved] = ordered.splice(index, 1)
  ordered.splice(target, 0, moved)
  slidesBusy.value = true
  slidesError.value = ''
  try {
    slides.value = (await reorderHomeSlides(ordered.map((slide) => slide.id))).items
  } catch (exception) {
    if (exception?.status !== 401) {
      slidesError.value = exception?.message || '轮播图排序失败，请稍后再试'
    }
  } finally {
    slidesBusy.value = false
  }
}

async function removeMedia(media) {
  if (slideMediaIds.value.has(media.id) || deletingId.value !== null) return
  if (!window.confirm(`确定删除图片「${media.original_name}」吗？`)) return
  deletingId.value = media.id
  mediaError.value = ''
  try {
    await deleteMedia(media.id)
    await loadMedia()
    if (mediaPage.value > totalPages.value) {
      mediaPage.value = totalPages.value
      await loadMedia()
    }
  } catch (exception) {
    if (exception?.status !== 401) {
      mediaError.value = exception?.message || '删除图片失败，请稍后再试'
    }
  } finally {
    deletingId.value = null
  }
}

onMounted(() => {
  loadSlides()
  loadMedia()
})
</script>

<style scoped>
.media-admin {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.media-panel {
  padding: 24px;
  border: 1px solid #dbe5f1;
  border-radius: 18px;
  background: #fff;
  box-shadow: 0 10px 30px rgba(30, 58, 95, 0.06);
}
.panel-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}
.eyebrow {
  margin: 0 0 6px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 3px;
}
.panel-header h2 {
  margin: 0 0 6px;
  font-size: 21px;
}
.panel-hint {
  margin: 0;
  color: #6b86a6;
  font-size: 13px;
  line-height: 1.7;
}
.panel-count {
  color: #7a91b2;
  font-size: 12px;
  font-weight: 400;
}
.upload-control {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 10px;
}
.file-input {
  display: none;
}
.primary-button,
.secondary-button,
.danger-button,
.mini-button {
  border: 1px solid transparent;
  font: inherit;
  cursor: pointer;
}
.primary-button,
.secondary-button,
.danger-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 9px 14px;
  border-radius: 9px;
  font-size: 13px;
  white-space: nowrap;
}
.primary-button {
  background: #2563eb;
  color: #fff;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22);
}
.primary-button:hover:not(:disabled) {
  background: #1d4ed8;
}
.secondary-button {
  border-color: #cbd9e9;
  background: #fff;
  color: #1e3450;
}
.secondary-button:hover:not(:disabled) {
  background: #f4f8fd;
}
.danger-button {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.danger-button:hover:not(:disabled) {
  background: #ffe4e6;
}
button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.notice {
  margin: 0 0 14px;
  padding: 12px 14px;
  border: 1px solid #dbe5f1;
  border-radius: 10px;
  background: #f6f9fd;
  color: #53677e;
  font-size: 13px;
  line-height: 1.7;
}
.notice-error {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.notice-success {
  border-color: #bbf7d0;
  background: #f0fdf4;
  color: #15803d;
}
.empty-state {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 25px 22px;
  border: 1px dashed #c7d6e8;
  border-radius: 14px;
  color: #6b86a6;
  font-size: 13px;
  line-height: 1.7;
}
.empty-state strong {
  color: #1e3450;
  font-size: 16px;
}
.empty-state-compact {
  padding: 18px 20px;
}
.slide-order-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.slide-order-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 9px 12px 9px 10px;
  border: 1px solid #e4edf7;
  border-radius: 12px;
  background: #fbfdff;
}
.slide-order-index {
  display: grid;
  width: 22px;
  height: 22px;
  flex: none;
  place-items: center;
  border-radius: 50%;
  background: #eaf3ff;
  color: #2563eb;
  font-size: 11px;
  font-weight: 600;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}
.slide-order-thumb {
  width: 76px;
  aspect-ratio: 4 / 3;
  flex: none;
  overflow: hidden;
  border-radius: 8px;
  background: #eaf1f9;
}
.slide-order-thumb img,
.media-thumb img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.slide-order-info {
  min-width: 0;
  flex: 1;
}
.slide-order-info strong {
  display: block;
  overflow: hidden;
  color: #1e3450;
  font-size: 13px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.slide-order-info span {
  display: block;
  margin-top: 3px;
  color: #8aa0ba;
  font-size: 11px;
}
.slide-order-actions {
  display: flex;
  flex: none;
  gap: 6px;
}
.mini-button {
  padding: 5px 9px;
  border-color: #d3dfec;
  border-radius: 7px;
  background: #fff;
  color: #36536f;
  font-size: 12px;
}
.mini-button:hover:not(:disabled) {
  background: #eef6ff;
}
.mini-button.danger {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.mini-button.danger:hover:not(:disabled) {
  background: #ffe4e6;
}
.media-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 14px;
}
.media-card {
  overflow: hidden;
  border: 1px solid #dbe5f1;
  border-radius: 14px;
  background: #fff;
}
.media-thumb {
  aspect-ratio: 4 / 3;
  overflow: hidden;
  background: #eaf1f9;
}
.media-info {
  padding: 11px 12px 8px;
}
.media-info h3 {
  margin: 0;
  overflow: hidden;
  color: #1e3450;
  font-size: 13px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.media-info p {
  margin: 5px 0 0;
  color: #8aa0ba;
  font-size: 11px;
}
.media-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 0 12px 12px;
}
.media-actions .secondary-button,
.media-actions .danger-button {
  padding: 6px 9px;
  font-size: 12px;
}
.in-slide-tag {
  padding: 4px 8px;
  border-radius: 999px;
  background: #dcfce7;
  color: #15803d;
  font-size: 11px;
}
.pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  padding-top: 18px;
  color: #53677e;
  font-size: 13px;
}
.pager button {
  padding: 7px 12px;
  border: 1px solid #cbd9e9;
  border-radius: 8px;
  background: #fff;
  color: #1e3450;
  font: inherit;
  cursor: pointer;
}
@media (max-width: 760px) {
  .media-panel {
    padding: 18px;
  }
  .panel-header {
    flex-direction: column;
  }
  .upload-control {
    align-self: flex-start;
  }
  .media-grid {
    grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  }
}
</style>
