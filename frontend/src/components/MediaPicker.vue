<template>
  <Teleport to="body">
    <div v-if="open" class="media-picker-backdrop" @click.self="close">
      <section
        class="media-picker-dialog"
        role="dialog"
        aria-modal="true"
        :aria-label="title"
      >
        <header class="picker-header">
          <div>
            <p class="picker-kicker">MEDIA LIBRARY</p>
            <h2>{{ title }}</h2>
          </div>
          <div class="picker-header-actions">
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
              class="upload-button"
              :disabled="uploading"
              @click="triggerUpload"
            >
              {{ uploading ? '上传中…' : '上传图片' }}
            </button>
            <button
              type="button"
              class="close-button"
              aria-label="关闭图库"
              @click="close"
            >
              ×
            </button>
          </div>
        </header>

        <p v-if="uploadError" class="picker-notice picker-notice-error" role="alert">
          {{ uploadError }}
        </p>
        <p v-else-if="uploadMessage" class="picker-notice picker-notice-success">
          {{ uploadMessage }}
        </p>
        <p v-if="error" class="picker-notice picker-notice-error" role="alert">
          {{ error }}
        </p>

        <div v-if="loading" class="picker-state">正在读取媒体库……</div>
        <div v-else-if="!items.length" class="picker-empty">
          <strong>媒体库还没有图片</strong>
          <span>点击右上角“上传图片”后，再选择需要的图片。</span>
        </div>
        <div v-else class="picker-grid">
          <button
            v-for="media in items"
            :key="media.id"
            type="button"
            class="picker-item"
            :class="{ selected: selectedUrl === media.url }"
            :title="media.original_name"
            @click="choose(media)"
          >
            <div class="picker-thumb">
              <img :src="media.url" :alt="media.original_name" loading="lazy" />
              <span v-if="selectedUrl === media.url" class="selected-badge">
                当前
              </span>
            </div>
            <span class="picker-name">{{ media.original_name }}</span>
          </button>
        </div>

        <footer class="picker-footer">
          <span class="picker-count">共 {{ total }} 张</span>
          <button
            v-if="items.length < total"
            type="button"
            class="load-more-button"
            :disabled="loadingMore"
            @click="loadMore"
          >
            {{ loadingMore ? '加载中……' : '加载更多' }}
          </button>
        </footer>
      </section>
    </div>
  </Teleport>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { listMedia, uploadMedia } from '../api/media.js'

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, default: '从图库选择' },
  selectedUrl: { type: String, default: '' }
})

const emit = defineEmits(['select', 'update:open'])

const pageSize = 24
const items = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(false)
const loadingMore = ref(false)
const error = ref('')
const uploading = ref(false)
const uploadError = ref('')
const uploadMessage = ref('')
const fileInput = ref(null)

async function loadPage(targetPage, append = false) {
  if (append) loadingMore.value = true
  else loading.value = true
  error.value = ''
  try {
    const data = await listMedia({ page: targetPage, page_size: pageSize })
    if (append) {
      const existing = new Set(items.value.map((item) => item.id))
      items.value = [
        ...items.value,
        ...data.items.filter((item) => !existing.has(item.id))
      ]
    } else {
      items.value = data.items
    }
    total.value = data.total
    page.value = targetPage
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '媒体库加载失败，请稍后再试'
    }
  } finally {
    if (append) loadingMore.value = false
    else loading.value = false
  }
}

function loadMore() {
  if (loadingMore.value || items.value.length >= total.value) return
  loadPage(page.value + 1, true)
}

function resetAndLoad() {
  items.value = []
  total.value = 0
  page.value = 1
  error.value = ''
  uploadError.value = ''
  uploadMessage.value = ''
  loadPage(1, false)
}

function close() {
  emit('update:open', false)
}

function choose(media) {
  emit('select', media)
  emit('update:open', false)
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
      uploadMessage.value = `正在上传 ${completed}/${files.length} 张图片……`
    }
    uploadMessage.value = `已上传 ${completed} 张图片`
    await loadPage(1, false)
  } catch (exception) {
    if (exception?.status !== 401) {
      uploadError.value = completed
        ? `已上传 ${completed} 张，后续上传失败：${exception?.message || '请稍后再试'}`
        : exception?.message || '图片上传失败，请稍后再试'
    }
    if (completed) await loadPage(1, false)
  } finally {
    uploading.value = false
  }
}

function handleKeydown(event) {
  if (event.key === 'Escape') close()
}

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) {
      window.addEventListener('keydown', handleKeydown)
      resetAndLoad()
    } else {
      window.removeEventListener('keydown', handleKeydown)
    }
  },
  { immediate: true }
)

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<style scoped>
.media-picker-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(4, 16, 36, 0.58);
  -webkit-backdrop-filter: blur(5px);
  backdrop-filter: blur(5px);
}
.media-picker-dialog {
  display: flex;
  flex-direction: column;
  width: min(880px, 100%);
  max-height: min(760px, 88vh);
  overflow: hidden;
  border-radius: 20px;
  background: #fff;
  box-shadow: 0 30px 80px rgba(4, 16, 36, 0.35);
}
.picker-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 22px 24px 16px;
  border-bottom: 1px solid #edf3fa;
}
.picker-kicker {
  margin: 0 0 5px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 3px;
}
.picker-header h2 {
  margin: 0;
  color: #13223b;
  font-size: 21px;
}
.picker-header-actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 10px;
}
.file-input {
  display: none;
}
.upload-button,
.close-button,
.load-more-button {
  font: inherit;
  cursor: pointer;
}
.upload-button {
  padding: 9px 14px;
  border: none;
  border-radius: 9px;
  background: #2563eb;
  color: #fff;
  font-size: 13px;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22);
}
.upload-button:hover:not(:disabled) {
  background: #1d4ed8;
}
.close-button {
  display: grid;
  width: 34px;
  height: 34px;
  place-items: center;
  padding: 0;
  border: 1px solid #dbe5f1;
  border-radius: 50%;
  background: #fff;
  color: #53677e;
  font-size: 22px;
  line-height: 1;
}
.close-button:hover {
  background: #f4f8fd;
}
button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.picker-notice {
  margin: 12px 24px 0;
  padding: 10px 12px;
  border: 1px solid #dbe5f1;
  border-radius: 9px;
  background: #f6f9fd;
  color: #53677e;
  font-size: 12px;
  line-height: 1.6;
}
.picker-notice-error {
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.picker-notice-success {
  border-color: #bbf7d0;
  background: #f0fdf4;
  color: #15803d;
}
.picker-state,
.picker-empty {
  flex: 1;
  min-height: 220px;
  padding: 26px 24px;
  overflow-y: auto;
  color: #6b86a6;
  font-size: 13px;
  line-height: 1.7;
}
.picker-empty {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.picker-empty strong {
  color: #1e3450;
  font-size: 16px;
}
.picker-grid {
  display: grid;
  flex: 1;
  min-height: 0;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 12px;
  padding: 18px 24px;
  overflow-y: auto;
}
.picker-item {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: 0;
  overflow: hidden;
  border: 1px solid #dbe5f1;
  border-radius: 12px;
  background: #fff;
  color: #1e3450;
  font: inherit;
  text-align: left;
  cursor: pointer;
}
.picker-item:hover {
  border-color: #60a5fa;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.12);
}
.picker-item.selected {
  border-color: #2563eb;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.16);
}
.picker-thumb {
  position: relative;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  background: #eaf1f9;
}
.picker-thumb img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.selected-badge {
  position: absolute;
  top: 7px;
  right: 7px;
  padding: 3px 7px;
  border-radius: 999px;
  background: #2563eb;
  color: #fff;
  font-size: 10px;
}
.picker-name {
  display: block;
  padding: 9px 10px 10px;
  overflow: hidden;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.picker-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 24px;
  border-top: 1px solid #edf3fa;
}
.picker-count {
  color: #7a91b2;
  font-size: 12px;
}
.load-more-button {
  padding: 6px 12px;
  border: 1px solid #cbd9e9;
  border-radius: 8px;
  background: #fff;
  color: #1e3450;
  font-size: 12px;
}
.load-more-button:hover:not(:disabled) {
  background: #f4f8fd;
}
@media (max-width: 640px) {
  .media-picker-backdrop {
    padding: 10px;
  }
  .media-picker-dialog {
    max-height: 94vh;
  }
  .picker-header {
    padding: 16px;
  }
  .picker-header-actions {
    gap: 6px;
  }
  .picker-notice {
    margin: 10px 16px 0;
  }
  .picker-grid {
    grid-template-columns: repeat(auto-fill, minmax(125px, 1fr));
    gap: 10px;
    padding: 14px 16px;
  }
  .picker-footer {
    padding: 10px 16px;
  }
}
</style>
