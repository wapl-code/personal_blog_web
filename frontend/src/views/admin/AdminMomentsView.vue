<template>
  <div class="admin-page">
    <div class="admin-toolbar">
      <p class="admin-count">{{ total ? `共 ${total} 条动态` : '' }}</p>
      <RouterLink class="btn btn-primary" :to="{ name: 'admin-moment-new' }">
        <AppIcon name="plus" :size="16" />
        新建动态
      </RouterLink>
    </div>

    <ActionError :message="actionError" @dismiss="actionError = ''" />

    <LoadError v-if="error" :message="error" :busy="loading" @retry="loadMoments" />
    <div v-else-if="loading" class="admin-list" role="status">
      <span class="visually-hidden">正在加载动态……</span>
      <div v-for="n in 6" :key="n" class="admin-row">
        <div class="admin-row-main">
          <span class="skeleton sk-line" :style="{ maxWidth: `${460 - (n % 3) * 80}px` }"></span>
          <span class="skeleton sk-line" :style="{ maxWidth: '140px' }"></span>
        </div>
      </div>
    </div>
    <EmptyState
      v-else-if="!moments.length"
      title="还没有动态"
      text="从新建动态开始，记录第一条生活片段。"
    />

    <div v-else class="admin-list">
      <article v-for="moment in moments" :key="moment.id" class="admin-row">
        <div class="admin-row-main">
          <p class="moment-text clamp-2" :class="{ 'is-empty': !moment.content }">
            {{ moment.content || '仅图片动态' }}
          </p>
          <div class="meta">
            <time :datetime="moment.published_at">
              {{ formatDateTime(moment.published_at) }}
            </time>
            <span v-if="moment.images.length">{{ moment.images.length }} 张图片</span>
          </div>
        </div>
        <div class="moment-thumbs">
          <span v-for="image in moment.images.slice(0, 4)" :key="image.id" class="frame">
            <img
              :src="mediaUrl(image.url, 160)"
              :alt="image.original_name"
              loading="lazy"
              decoding="async"
            />
          </span>
          <span v-if="moment.images.length > 4" class="admin-count">
            +{{ moment.images.length - 4 }}
          </span>
        </div>
        <div class="admin-row-actions">
          <RouterLink
            class="btn btn-ghost btn-sm"
            :to="{ name: 'admin-moment-edit', params: { id: moment.id } }"
          >
            <AppIcon name="edit" :size="16" />
            编辑
          </RouterLink>
          <button
            type="button"
            class="btn btn-sm is-quiet-danger"
            :disabled="deletingId === moment.id"
            @click="removeMoment(moment)"
          >
            {{ deletingId === moment.id ? '删除中…' : '删除' }}
          </button>
        </div>
      </article>
    </div>

    <ListPager
      v-if="!loading && !error"
      :page="page"
      :total-pages="totalPages"
      label="动态分页"
      @change="goToPage"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  deleteMoment,
  listAdminMoments
} from '../../api/moments.js'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import { formatDateTime } from '../../utils/date.js'
import { mediaUrl } from '../../utils/media.js'
import ActionError from './ActionError.vue'

const pageSize = 10
const moments = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(true)
const error = ref('')
// 删除失败时列表仍然有效，提示和加载错误分开显示。
const actionError = ref('')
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
  actionError.value = ''
  try {
    await deleteMoment(moment.id)
    await loadMoments()
    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await loadMoments()
    }
  } catch (exception) {
    if (exception?.status !== 401) {
      actionError.value = exception?.message || '删除失败，请稍后再试'
    }
  } finally {
    deletingId.value = null
  }
}

onMounted(loadMoments)
</script>

<style scoped>
.moment-text {
  line-height: 1.6;
}
.moment-text.is-empty {
  color: var(--text-3);
}
.moment-thumbs {
  display: flex;
  align-items: center;
  gap: var(--sp-1);
}
.moment-thumbs .frame {
  width: 44px;
  height: 44px;
  border-radius: var(--r-sm);
}
</style>
