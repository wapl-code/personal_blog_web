<template>
  <div class="photo-wall-admin">
    <section class="media-panel">
      <header class="panel-header">
        <div>
          <p class="eyebrow">PHOTO WALL</p>
          <h2>照片墙</h2>
          <p class="panel-hint">
            从媒体库挑选照片并排序，最多 36 张。修改会立即保存，照片球按这里的顺序取图。
          </p>
        </div>
        <div class="header-actions">
          <RouterLink to="/photos" target="_blank" class="secondary-button">
            预览入口页
          </RouterLink>
          <RouterLink to="/admin/media" class="secondary-button">
            管理图库
          </RouterLink>
          <span class="panel-count">{{ selected.length }}/36</span>
        </div>
      </header>

      <p v-if="saveError" class="notice notice-error" role="alert">
        {{ saveError }}
      </p>
      <p v-else-if="saving" class="notice">正在保存照片墙……</p>

      <p v-if="loading" class="notice">正在加载照片墙……</p>
      <div v-else-if="!selected.length" class="empty-state empty-state-compact">
        <strong>照片墙还没有照片</strong>
        <span>从下方媒体库挑选图片，选中的照片会按顺序显示在照片球上。</span>
      </div>
      <div v-else class="order-list">
        <article
          v-for="(item, index) in selected"
          :key="item.media_id"
          class="order-item"
        >
          <span class="order-index">{{ index + 1 }}</span>
          <div class="order-thumb">
            <img :src="item.url" :alt="item.original_name" loading="lazy" />
          </div>
          <div class="order-info">
            <strong :title="item.original_name">{{ item.original_name }}</strong>
            <span>第 {{ index + 1 }} 张</span>
          </div>
          <div class="order-actions">
            <button
              type="button"
              class="mini-button"
              :disabled="busy || index === 0"
              title="上移"
              @click="move(index, -1)"
            >
              ↑
            </button>
            <button
              type="button"
              class="mini-button"
              :disabled="busy || index === selected.length - 1"
              title="下移"
              @click="move(index, 1)"
            >
              ↓
            </button>
            <button
              type="button"
              class="mini-button danger"
              :disabled="busy"
              @click="remove(item)"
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
          <p class="panel-hint">
            页面只显示已经加入照片墙的照片；上传新图片请前往“图库”。
          </p>
        </div>
      </header>

      <p v-if="mediaError" class="notice notice-error" role="alert">
        {{ mediaError }}
      </p>
      <p v-else-if="mediaLoading" class="notice">正在加载媒体库……</p>
      <div v-else-if="!mediaItems.length" class="empty-state">
        <strong>还没有图片</strong>
        <span>先去图库上传图片，再回来挑选照片墙。</span>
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
              <span v-if="selectedIds.has(media.id)" class="selected-tag">
                照片墙中
              </span>
              <button
                v-else
                type="button"
                class="secondary-button"
                :disabled="busy || selected.length >= 36"
                @click="add(media)"
              >
                {{ selected.length >= 36 ? '已满 36 张' : '加入照片墙' }}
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
import { listMedia } from '../../api/media.js'
import {
  listAdminPhotoWall,
  savePhotoWall
} from '../../api/photoWall.js'
import { formatDate } from '../../utils/date.js'

const mediaPageSize = 24
const selected = ref([])
const loading = ref(true)
const saving = ref(false)
const saveError = ref('')
const mediaItems = ref([])
const mediaTotal = ref(0)
const mediaPage = ref(1)
const mediaLoading = ref(true)
const mediaError = ref('')

const selectedIds = computed(
  () => new Set(selected.value.map((item) => item.media_id))
)
const busy = computed(() => saving.value)
const totalPages = computed(() =>
  Math.max(1, Math.ceil(mediaTotal.value / mediaPageSize))
)

function formatBytes(bytes) {
  if (!Number.isFinite(bytes)) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

async function loadSelected() {
  loading.value = true
  saveError.value = ''
  try {
    selected.value = (await listAdminPhotoWall()).items
  } catch (exception) {
    if (exception?.status !== 401) {
      saveError.value = exception?.message || '照片墙加载失败，请稍后再试'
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
    selected.value = (await savePhotoWall(mediaIds)).items
  } catch (exception) {
    if (exception?.status !== 401) {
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

<style scoped>
.photo-wall-admin {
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
.header-actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 8px;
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
  text-decoration: none;
}
.secondary-button {
  border-color: #cbd9e9;
  background: #fff;
  color: #1e3450;
}
.secondary-button:hover:not(:disabled) {
  background: #f4f8fd;
}
.mini-button {
  padding: 6px 10px;
  border-color: #cbd9e9;
  border-radius: 8px;
  background: #fff;
  color: #1e3450;
  font-size: 12px;
}
.mini-button:hover:not(:disabled) {
  background: #f4f8fd;
}
.mini-button.danger {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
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
.order-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.order-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 9px 12px 9px 10px;
  border: 1px solid #e4edf7;
  border-radius: 12px;
  background: #fbfdff;
}
.order-index {
  display: grid;
  width: 22px;
  height: 22px;
  flex: none;
  place-items: center;
  border-radius: 50%;
  background: #eaf3ff;
  color: #2563eb;
  font-size: 11px;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}
.order-thumb {
  width: 54px;
  height: 54px;
  flex: none;
  overflow: hidden;
  border-radius: 10px;
  background: #eef4fb;
}
.order-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.order-info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.order-info strong {
  overflow: hidden;
  color: #1e3450;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.order-info span {
  color: #7a91b2;
  font-size: 12px;
}
.order-actions {
  display: flex;
  flex: none;
  align-items: center;
  gap: 6px;
}
.media-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
  gap: 14px;
}
.media-card {
  overflow: hidden;
  border: 1px solid #e1ebf6;
  border-radius: 14px;
  background: #fbfdff;
}
.media-thumb {
  aspect-ratio: 4 / 3;
  overflow: hidden;
  background: #eaf2fb;
}
.media-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.media-info {
  padding: 10px 12px 0;
}
.media-info h3 {
  margin: 0;
  overflow: hidden;
  color: #1e3450;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.media-info p {
  margin: 4px 0 0;
  color: #7a91b2;
  font-size: 11px;
}
.media-actions {
  padding: 10px 12px 12px;
}
.selected-tag {
  display: inline-flex;
  align-items: center;
  padding: 8px 12px;
  border-radius: 8px;
  background: #eaf3ff;
  color: #2563eb;
  font-size: 12px;
}
.pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  margin-top: 20px;
  color: #6b86a6;
  font-size: 13px;
}
.pager button {
  padding: 8px 14px;
  border: 1px solid #cbd9e9;
  border-radius: 8px;
  background: #fff;
  color: #1e3450;
  cursor: pointer;
}
.pager button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
@media (max-width: 760px) {
  .panel-header {
    flex-direction: column;
  }
  .header-actions {
    flex-wrap: wrap;
  }
}
</style>
