<template>
  <Teleport to="body">
    <div v-if="open" class="dialog-scrim" @click.self="close">
      <section
        ref="panel"
        class="dialog picker"
        role="dialog"
        aria-modal="true"
        tabindex="-1"
        :aria-label="title"
      >
        <header class="picker-head">
          <h2>{{ title }}</h2>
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
            class="btn btn-secondary"
            :disabled="uploading"
            @click="triggerUpload"
          >
            <AppIcon name="upload" :size="16" />
            {{ uploading ? '上传中…' : '上传图片' }}
          </button>
          <button type="button" class="icon-btn" aria-label="关闭图库" @click="close">
            <AppIcon name="close" />
          </button>
        </header>

        <UploadStatus
          class="picker-status"
          :message="uploadMessage"
          :failures="uploadFailures"
          :uploading="uploading"
        />
        <LoadError
          v-if="error"
          class="picker-status"
          :message="error"
          :busy="loading || loadingMore"
          @retry="retry"
        />

        <div v-if="loading" class="picker-grid" role="status">
          <span class="visually-hidden">正在读取媒体库……</span>
          <span v-for="n in 12" :key="n" class="skeleton picker-thumb"></span>
        </div>
        <div v-else-if="items.length" class="picker-grid">
          <button
            v-for="media in items"
            :key="media.id"
            type="button"
            class="picker-item zoom-parent"
            :class="{ selected: selectedUrl === media.url }"
            :title="media.original_name"
            @click="choose(media)"
          >
            <span class="frame is-zoom picker-thumb">
              <img
                :src="mediaUrl(media.url, 480)"
                :alt="media.original_name"
                loading="lazy"
                decoding="async"
              />
            </span>
            <span class="picker-name">{{ media.original_name }}</span>
            <span v-if="selectedUrl === media.url" class="badge is-accent">当前使用</span>
          </button>
        </div>
        <div v-else-if="!error" class="picker-empty">
          <EmptyState
            compact
            title="媒体库还没有图片"
            text="点击“上传图片”后，再选择需要的图片。"
          />
        </div>

        <footer class="picker-foot">
          <span>共 {{ total }} 张</span>
          <button
            v-if="items.length < total"
            type="button"
            class="btn btn-ghost btn-sm"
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
import { ref, watch } from 'vue'
import { listMedia, uploadMedia } from '../api/media.js'
import { useDialogFocus } from '../composables/useDialogFocus.js'
import { mediaUrl } from '../utils/media.js'
import UploadStatus from '../views/admin/UploadStatus.vue'
import LoadError from './LoadError.vue'
import AppIcon from './ui/AppIcon.vue'
import EmptyState from './ui/EmptyState.vue'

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
const uploadMessage = ref('')
const uploadFailures = ref([])
const fileInput = ref(null)
const panel = ref(null)

useDialogFocus(() => props.open, panel, { onClose: close })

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

// 已有图片时失败的是“加载更多”，否则是第一页。
function retry() {
  if (items.value.length) loadMore()
  else loadPage(1, false)
}

function resetAndLoad() {
  items.value = []
  total.value = 0
  page.value = 1
  error.value = ''
  uploadFailures.value = []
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
    await loadPage(1, false)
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
    if (completed) await loadPage(1, false)
  } finally {
    uploading.value = false
  }
}

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) resetAndLoad()
  },
  { immediate: true }
)
</script>

<style scoped>
.picker {
  display: flex;
  flex-direction: column;
  width: min(100%, 920px);
  max-height: min(760px, calc(100dvh - 2 * var(--sp-4)));
  padding: 0;
  overflow: hidden;
}
.picker-head {
  display: flex;
  flex: none;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-4) var(--sp-4) var(--sp-4) var(--sp-5);
  border-bottom: 1px solid var(--line);
}
.picker-head h2 {
  flex: 1;
  min-width: 0;
  font-size: var(--fs-md);
}
.picker-status {
  flex: none;
  margin: var(--sp-4) var(--sp-5) 0;
}
.picker-grid {
  display: grid;
  flex: 1;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: var(--sp-4);
  align-content: start;
  min-height: 220px;
  padding: var(--sp-5);
  overflow-y: auto;
}
.picker-item {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 0;
  padding: 0;
  border: none;
  border-radius: var(--r-md);
  background: none;
  text-align: left;
}
.picker-thumb {
  display: block;
  width: 100%;
  aspect-ratio: 4 / 3;
  border-radius: var(--r-md);
}
.selected .picker-thumb {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.picker-name {
  width: 100%;
  margin-top: var(--sp-2);
  overflow: hidden;
  color: var(--text-2);
  font-size: var(--fs-xs);
  line-height: 1.6;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.picker-item:hover .picker-name {
  color: var(--text-1);
}
.picker-empty {
  flex: 1;
  padding: var(--sp-5);
}
.picker-foot {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: space-between;
  min-height: 52px;
  padding: var(--sp-1) var(--sp-3) var(--sp-1) var(--sp-5);
  border-top: 1px solid var(--line);
  color: var(--text-3);
  font-size: var(--fs-sm);
  font-variant-numeric: tabular-nums;
}
@media (max-width: 600px) {
  .picker-head {
    padding: var(--sp-3) var(--sp-2) var(--sp-3) var(--sp-4);
  }
  .picker-status {
    margin: var(--sp-3) var(--sp-4) 0;
  }
  .picker-grid {
    grid-template-columns: repeat(auto-fill, minmax(124px, 1fr));
    gap: var(--sp-3);
    padding: var(--sp-4);
  }
}
</style>
