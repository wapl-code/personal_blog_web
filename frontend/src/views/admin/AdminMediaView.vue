<template>
  <div class="admin-page">
    <ActionError :message="actionError" @dismiss="actionError = ''" />
    <div class="library">
      <section class="library-side">
        <header class="section-head">
          <h2>首页轮播 <span v-if="slides.length" class="admin-count">{{ slides.length }} 张</span></h2>
        </header>
        <p class="field-hint section-hint">
          按这里的顺序显示在首页，图片仅在登录后可访问。
        </p>

        <LoadError
          v-if="slidesError"
          :message="slidesError"
          :busy="slidesLoading"
          @retry="loadSlides"
        />
        <div v-else-if="slidesLoading && !slides.length" class="order-list" role="status">
          <span class="visually-hidden">正在加载首页轮播……</span>
          <div v-for="n in 5" :key="n" class="order-row">
            <span class="skeleton order-thumb"></span>
            <span class="skeleton sk-line"></span>
          </div>
        </div>
        <EmptyState
          v-else-if="!slides.length"
          compact
          title="还没有首页轮播图"
          text="上传图片，然后点击“设为首页轮播”。"
        />
        <div v-else class="order-list">
          <article v-for="(slide, index) in slides" :key="slide.id" class="order-row">
            <span class="order-index">{{ index + 1 }}</span>
            <span class="frame order-thumb">
              <img
                :src="mediaUrl(slide.url, 160)"
                :alt="slide.original_name"
                loading="lazy"
                decoding="async"
              />
            </span>
            <strong class="order-name" :title="slide.original_name">{{ slide.original_name }}</strong>
            <div class="order-actions">
              <button
                type="button"
                class="icon-btn is-sm"
                :disabled="slidesBusy || index === 0"
                title="上移"
                :aria-label="`上移第 ${index + 1} 张`"
                @click="moveSlide(index, -1)"
              >
                <AppIcon name="chevron-up" :size="16" />
              </button>
              <button
                type="button"
                class="icon-btn is-sm"
                :disabled="slidesBusy || index === slides.length - 1"
                title="下移"
                :aria-label="`下移第 ${index + 1} 张`"
                @click="moveSlide(index, 1)"
              >
                <AppIcon name="chevron-down" :size="16" />
              </button>
              <button
                type="button"
                class="icon-btn is-sm is-quiet-danger"
                :disabled="slidesBusy"
                title="移除"
                :aria-label="`移除第 ${index + 1} 张`"
                @click="removeSlide(slide)"
              >
                <AppIcon name="close" :size="16" />
              </button>
            </div>
          </article>
        </div>
      </section>

      <section class="library-main">
        <header class="section-head">
          <h2>媒体库 <span v-if="mediaTotal" class="admin-count">{{ mediaTotal }} 张</span></h2>
          <input
            ref="fileInput"
            type="file"
            accept="image/jpeg,image/png,image/webp,image/gif"
            multiple
            hidden
            @change="handleFiles"
          />
          <button
            type="button"
            class="btn btn-primary"
            :disabled="uploading"
            @click="triggerUpload"
          >
            <AppIcon name="upload" :size="16" />
            {{ uploading ? '上传中…' : '上传图片' }}
          </button>
        </header>
        <p class="field-hint section-hint">支持 JPG、PNG、WebP、GIF，单张不超过 8MB。</p>

        <UploadStatus
          class="upload-status"
          :message="uploadMessage"
          :failures="uploadFailures"
          :uploading="uploading"
        />

        <LoadError
          v-if="mediaError"
          :message="mediaError"
          :busy="mediaLoading"
          @retry="loadMedia"
        />
        <div v-else-if="mediaLoading" class="media-grid" role="status">
          <span class="visually-hidden">正在加载媒体库……</span>
          <div v-for="n in 12" :key="n">
            <span class="skeleton media-thumb"></span>
            <span class="skeleton sk-line"></span>
          </div>
        </div>
        <EmptyState
          v-else-if="!mediaItems.length"
          title="还没有图片"
          text="上传第一张图片，之后就可以用于首页轮播。"
        />
        <div v-else class="media-grid">
          <article v-for="media in mediaItems" :key="media.id">
            <div class="frame media-thumb">
              <img
                :src="mediaUrl(media.url, 480)"
                :alt="media.original_name"
                loading="lazy"
                decoding="async"
              />
            </div>
            <h3 class="media-name" :title="media.original_name">{{ media.original_name }}</h3>
            <p class="media-meta">
              {{ formatBytes(media.size) }} · {{ formatDate(media.created_at) }}
            </p>
            <div class="media-actions">
              <span v-if="slideMediaIds.has(media.id)" class="badge is-accent">首页轮播中</span>
              <button
                v-else
                type="button"
                class="btn btn-ghost btn-sm"
                :disabled="slidesBusy"
                @click="addSlide(media)"
              >
                设为首页轮播
              </button>
              <button
                type="button"
                class="icon-btn is-sm is-quiet-danger"
                :disabled="deletingId === media.id || slideMediaIds.has(media.id)"
                :title="slideMediaIds.has(media.id) ? '请先从首页轮播中移除' : '删除图片'"
                :aria-label="deletingId === media.id ? '删除中…' : `删除图片 ${media.original_name}`"
                @click="removeMedia(media)"
              >
                <AppIcon name="trash" :size="16" />
              </button>
            </div>
          </article>
        </div>

        <ListPager
          v-if="!mediaLoading && !mediaError"
          :page="mediaPage"
          :total-pages="totalPages"
          label="媒体分页"
          @change="goToPage"
        />
      </section>
    </div>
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
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import { formatDate } from '../../utils/date.js'
import { formatBytes } from '../../utils/format.js'
import { mediaUrl } from '../../utils/media.js'
import ActionError from './ActionError.vue'
import UploadStatus from './UploadStatus.vue'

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
// 单次操作失败时两个列表仍然有效，提示和加载错误分开显示。
const actionError = ref('')
const deletingId = ref(null)
const uploading = ref(false)
const uploadMessage = ref('')
const uploadFailures = ref([])
const fileInput = ref(null)

const slideMediaIds = computed(
  () => new Set(slides.value.map((slide) => slide.media_id))
)
const totalPages = computed(() =>
  Math.max(1, Math.ceil(mediaTotal.value / mediaPageSize))
)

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
  uploadFailures.value = []
  uploadMessage.value = ''
  let completed = 0
  try {
    for (const file of files) {
      uploadMessage.value = `正在上传第 ${completed + 1} / ${files.length} 张……`
      await uploadMedia(file)
      completed += 1
    }
    uploadMessage.value = `已上传 ${completed} 张图片`
    mediaPage.value = 1
    await loadMedia()
  } catch (exception) {
    uploadMessage.value = completed ? `已上传 ${completed} 张图片` : ''
    if (exception?.status !== 401) {
      uploadFailures.value = files.slice(completed).map((file, index) => ({
        name: file.name,
        reason: index
          ? '前面的图片失败后没有继续上传'
          : exception?.message || '图片上传失败，请稍后再试'
      }))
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
  actionError.value = ''
  try {
    await addHomeSlide(media.id)
    await loadSlides()
  } catch (exception) {
    if (exception?.status !== 401) {
      actionError.value = exception?.message || '加入首页轮播失败，请稍后再试'
    }
  } finally {
    slidesBusy.value = false
  }
}

async function removeSlide(slide) {
  if (!window.confirm(`确定把《${slide.original_name}》移出首页轮播吗？`)) return
  slidesBusy.value = true
  actionError.value = ''
  try {
    await removeHomeSlide(slide.id)
    await loadSlides()
  } catch (exception) {
    if (exception?.status !== 401) {
      actionError.value = exception?.message || '移出首页轮播失败，请稍后再试'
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
  actionError.value = ''
  try {
    slides.value = (await reorderHomeSlides(ordered.map((slide) => slide.id))).items
  } catch (exception) {
    if (exception?.status !== 401) {
      actionError.value = exception?.message || '轮播图排序失败，请稍后再试'
    }
  } finally {
    slidesBusy.value = false
  }
}

async function removeMedia(media) {
  if (slideMediaIds.value.has(media.id) || deletingId.value !== null) return
  if (!window.confirm(`确定删除图片「${media.original_name}」吗？`)) return
  deletingId.value = media.id
  actionError.value = ''
  try {
    await deleteMedia(media.id)
    await loadMedia()
    if (mediaPage.value > totalPages.value) {
      mediaPage.value = totalPages.value
      await loadMedia()
    }
  } catch (exception) {
    if (exception?.status !== 401) {
      actionError.value = exception?.message || '删除图片失败，请稍后再试'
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
.upload-status {
  margin-bottom: var(--sp-4);
}
</style>
