<template>
  <div class="admin-page">
    <ActionError :message="saveError" @dismiss="saveError = ''" />
    <div class="library">
      <section class="library-side" :aria-busy="saving">
        <header class="section-head">
          <h2>
            照片墙
            <span v-if="!loading && !loadError" class="admin-count">{{ selected.length }}/36</span>
          </h2>
          <RouterLink to="/photos" target="_blank" class="text-link">
            预览入口页
            <AppIcon name="external" :size="16" />
          </RouterLink>
        </header>
        <p class="field-hint section-hint" role="status">
          {{ saving ? '正在保存照片墙……' : '最多 36 张，修改立即保存，照片球按这里的顺序取图。' }}
        </p>

        <LoadError v-if="loadError" :message="loadError" :busy="loading" @retry="loadSelected" />
        <div v-else-if="loading" class="order-list" role="status">
          <span class="visually-hidden">正在加载照片墙……</span>
          <div v-for="n in 5" :key="n" class="order-row">
            <span class="skeleton order-thumb"></span>
            <span class="skeleton sk-line"></span>
          </div>
        </div>
        <EmptyState
          v-else-if="!selected.length"
          compact
          title="照片墙还没有照片"
          text="从媒体库挑选图片，选中的照片会按顺序显示在照片球上。"
        />
        <div v-else class="order-list">
          <article v-for="(item, index) in selected" :key="item.media_id" class="order-row">
            <span class="order-index">{{ index + 1 }}</span>
            <span class="frame order-thumb">
              <img
                :src="mediaUrl(item.url, 160)"
                :alt="item.original_name"
                loading="lazy"
                decoding="async"
              />
            </span>
            <strong class="order-name" :title="item.original_name">{{ item.original_name }}</strong>
            <div class="order-actions">
              <button
                type="button"
                class="icon-btn is-sm"
                :disabled="busy || index === 0"
                title="上移"
                :aria-label="`上移第 ${index + 1} 张`"
                @click="move(index, -1)"
              >
                <AppIcon name="chevron-up" :size="16" />
              </button>
              <button
                type="button"
                class="icon-btn is-sm"
                :disabled="busy || index === selected.length - 1"
                title="下移"
                :aria-label="`下移第 ${index + 1} 张`"
                @click="move(index, 1)"
              >
                <AppIcon name="chevron-down" :size="16" />
              </button>
              <button
                type="button"
                class="icon-btn is-sm is-quiet-danger"
                :disabled="busy"
                title="移除"
                :aria-label="`移除第 ${index + 1} 张`"
                @click="remove(item)"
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
          <RouterLink to="/admin/media" class="text-link">
            管理图库
            <AppIcon name="arrow-right" :size="16" />
          </RouterLink>
        </header>
        <p class="field-hint section-hint">站点只显示已经加入照片墙的照片；上传新图片请前往“图库”。</p>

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
          text="先去图库上传图片，再回来挑选照片墙。"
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
              <span v-if="selectedIds.has(media.id)" class="badge is-accent">照片墙中</span>
              <button
                v-else
                type="button"
                class="btn btn-ghost btn-sm"
                :disabled="busy || selected.length >= 36"
                @click="add(media)"
              >
                {{ selected.length >= 36 ? '已满 36 张' : '加入照片墙' }}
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
import { listMedia } from '../../api/media.js'
import {
  listAdminPhotoWall,
  savePhotoWall
} from '../../api/photoWall.js'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import { formatDate } from '../../utils/date.js'
import { formatBytes } from '../../utils/format.js'
import { mediaUrl } from '../../utils/media.js'
import ActionError from './ActionError.vue'

const mediaPageSize = 24
const selected = ref([])
const loading = ref(true)
const saving = ref(false)
const loadError = ref('')
const saveError = ref('')
const mediaItems = ref([])
const mediaTotal = ref(0)
const mediaPage = ref(1)
const mediaLoading = ref(true)
const mediaError = ref('')

const selectedIds = computed(
  () => new Set(selected.value.map((item) => item.media_id))
)
// 当前照片没有读到时不能修改：保存提交的是整份列表，会覆盖服务器上已有的照片。
const busy = computed(() => saving.value || loading.value || Boolean(loadError.value))
const totalPages = computed(() =>
  Math.max(1, Math.ceil(mediaTotal.value / mediaPageSize))
)

async function loadSelected() {
  loading.value = true
  loadError.value = ''
  try {
    selected.value = (await listAdminPhotoWall()).items
  } catch (exception) {
    if (exception?.status !== 401) {
      loadError.value = exception?.message || '照片墙加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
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

async function persist(mediaIds) {
  if (saving.value) return
  saving.value = true
  saveError.value = ''
  try {
    const seen = selected.value.map((item) => item.media_id)
    selected.value = (await savePhotoWall(mediaIds, seen)).items
  } catch (exception) {
    if (exception?.status !== 401) {
      // 409 表示别处改过：先读取最新的列表，再提示重新操作。
      if (exception?.status === 409) await loadSelected()
      saveError.value = exception?.message || '照片墙保存失败，请稍后再试'
    }
  } finally {
    saving.value = false
  }
}

function add(media) {
  if (selectedIds.value.has(media.id) || selected.value.length >= 36) return
  persist([...selected.value.map((item) => item.media_id), media.id])
}

function remove(item) {
  persist(
    selected.value
      .filter((selectedItem) => selectedItem.media_id !== item.media_id)
      .map((selectedItem) => selectedItem.media_id)
  )
}

function move(index, direction) {
  const target = index + direction
  if (target < 0 || target >= selected.value.length) return
  const ordered = [...selected.value]
  const [moved] = ordered.splice(index, 1)
  ordered.splice(target, 0, moved)
  persist(ordered.map((item) => item.media_id))
}

function goToPage(nextPage) {
  if (nextPage < 1 || nextPage > totalPages.value || mediaLoading.value) return
  mediaPage.value = nextPage
  loadMedia()
}

onMounted(() => {
  loadSelected()
  loadMedia()
})
</script>
