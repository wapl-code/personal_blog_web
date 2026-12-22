<template>
  <div class="admin-moments">
    <div class="admin-toolbar">
      <div>
        <p class="eyebrow">MOMENTS</p>
        <p class="toolbar-meta">共 {{ total }} 条动态</p>
      </div>
      <RouterLink class="primary-button" :to="{ name: 'admin-moment-new' }">
        新建动态
      </RouterLink>
    </div>

    <p v-if="error" class="admin-message admin-message-error" role="alert">
      {{ error }}
    </p>
    <p v-else-if="loading" class="admin-message">正在加载动态……</p>
    <div v-else-if="!moments.length" class="admin-empty">
      <h2>还没有动态</h2>
      <p>从新建动态开始，记录第一条生活片段。</p>
    </div>

    <div v-else class="admin-moment-list">
      <article
        v-for="moment in moments"
        :key="moment.id"
        class="admin-moment-item"
      >
        <div class="admin-moment-main">
          <div class="admin-moment-heading">
            <time :datetime="moment.published_at">
              {{ formatDateTime(moment.published_at) }}
            </time>
            <span v-if="moment.images.length" class="moment-image-badge">
              {{ moment.images.length }} 张图片
            </span>
          </div>
          <p
            class="admin-moment-content"
            :class="{ 'is-empty': !moment.content }"
          >
            {{ moment.content || '仅图片动态' }}
          </p>
          <div v-if="moment.images.length" class="admin-moment-thumbs">
            <img
              v-for="image in moment.images.slice(0, 4)"
              :key="image.id"
              :src="image.url"
              :alt="image.original_name"
              loading="lazy"
            />
            <span v-if="moment.images.length > 4" class="thumb-more">
              +{{ moment.images.length - 4 }}
            </span>
          </div>
        </div>
        <div class="admin-moment-actions">
          <RouterLink
            class="ghost-button"
            :to="{ name: 'admin-moment-edit', params: { id: moment.id } }"
          >
            编辑
          </RouterLink>
          <button
            type="button"
            class="danger-button"
            :disabled="deletingId === moment.id"
            @click="removeMoment(moment)"
          >
            {{ deletingId === moment.id ? '删除中…' : '删除' }}
          </button>
        </div>
      </article>
    </div>

    <nav
      v-if="!loading && !error && totalPages > 1"
      class="admin-pager"
      aria-label="动态分页"
    >
      <button type="button" :disabled="page <= 1" @click="goToPage(page - 1)">
        上一页
      </button>
      <span>第 {{ page }} / {{ totalPages }} 页</span>
      <button
        type="button"
        :disabled="page >= totalPages"
        @click="goToPage(page + 1)"
      >
        下一页
      </button>
    </nav>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  deleteMoment,
  listAdminMoments
} from '../../api/moments.js'
import { formatDateTime } from '../../utils/date.js'

const pageSize = 10
const moments = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(true)
const error = ref('')
const deletingId = ref(null)

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

async function loadMoments() {
  loading.value = true
  error.value = ''
  try {
    const data = await listAdminMoments({ page: page.value, page_size: pageSize })
    moments.value = data.items
    total.value = data.total
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '动态加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

function goToPage(nextPage) {
  if (nextPage < 1 || nextPage > totalPages.value || loading.value) return
  page.value = nextPage
  loadMoments()
}

async function removeMoment(moment) {
  const summary = moment.content
    ? moment.content.slice(0, 30)
    : '这条图片动态'
  if (!window.confirm(`确定删除“${summary}”吗？`)) return
  deletingId.value = moment.id
  error.value = ''
  try {
    await deleteMoment(moment.id)
    await loadMoments()
    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await loadMoments()
    }
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '删除失败，请稍后再试'
    }
  } finally {
    deletingId.value = null
  }
}

onMounted(loadMoments)
</script>

<style scoped>
.admin-moments {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.admin-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.eyebrow {
  margin: 0 0 6px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 3px;
}
.toolbar-meta {
  margin: 0;
  color: #53677e;
  font-size: 13px;
}
.primary-button,
.ghost-button,
.danger-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  padding: 9px 14px;
  border: 1px solid transparent;
  border-radius: 9px;
  font: inherit;
  font-size: 13px;
  text-decoration: none;
  cursor: pointer;
}
.primary-button {
  background: #2563eb;
  color: #fff;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22);
}
.primary-button:hover {
  background: #1d4ed8;
}
.ghost-button {
  border-color: #cbd9e9;
  background: #fff;
  color: #1e3450;
}
.ghost-button:hover {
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
.danger-button:disabled {
  opacity: 0.55;
  cursor: wait;
}
.admin-message,
.admin-empty {
  margin: 0;
  padding: 22px 24px;
  border: 1px dashed #c7d6e8;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.78);
  color: #53677e;
  font-size: 14px;
  line-height: 1.8;
}
.admin-message-error {
  border-color: #fecaca;
  border-style: solid;
  background: #fff1f2;
  color: #b91c1c;
}
.admin-empty h2 {
  margin: 0 0 8px;
  color: #1e3450;
  font-size: 20px;
}
.admin-empty p {
  margin: 0;
}
.admin-moment-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.admin-moment-item {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  padding: 22px 24px;
  border: 1px solid #dbe5f1;
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 8px 24px rgba(30, 58, 95, 0.06);
}
.admin-moment-main {
  min-width: 0;
}
.admin-moment-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.admin-moment-heading time {
  color: #53677e;
  font-size: 13px;
  font-weight: 600;
}
.moment-image-badge {
  padding: 3px 9px;
  border-radius: 999px;
  background: #eef3ff;
  color: #4f46e5;
  font-size: 11px;
}
.admin-moment-content {
  display: -webkit-box;
  margin: 9px 0 0;
  overflow: hidden;
  color: #2d4058;
  font-size: 14px;
  line-height: 1.75;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}
.admin-moment-content.is-empty {
  color: #7a91b2;
}
.admin-moment-thumbs {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
}
.admin-moment-thumbs img {
  width: 54px;
  height: 54px;
  border-radius: 10px;
  object-fit: cover;
  background: #eef3fa;
}
.thumb-more {
  color: #7a91b2;
  font-size: 12px;
}
.admin-moment-actions {
  display: flex;
  flex-shrink: 0;
  gap: 8px;
}
.admin-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  padding: 8px 0;
  color: #53677e;
  font-size: 13px;
}
.admin-pager button {
  padding: 7px 12px;
  border: 1px solid #cbd9e9;
  border-radius: 8px;
  background: #fff;
  color: #1e3450;
  font: inherit;
  cursor: pointer;
}
.admin-pager button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
@media (max-width: 700px) {
  .admin-moment-item {
    flex-direction: column;
    align-items: stretch;
  }
  .admin-moment-actions {
    justify-content: flex-end;
  }
}
</style>
