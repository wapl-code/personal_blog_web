<template>
  <div class="admin-page">
    <div class="admin-toolbar">
      <div class="post-tools">
        <div class="post-search">
          <AppIcon name="search" />
          <input
            v-model="keyword"
            class="input"
            type="search"
            maxlength="100"
            placeholder="搜索标题、摘要和正文"
            aria-label="搜索文章"
          />
        </div>
        <div class="segmented" role="group" aria-label="文章状态筛选">
          <button
            v-for="option in STATUS_OPTIONS"
            :key="option.value"
            type="button"
            :aria-pressed="filters.status === option.value"
            @click="setFilters({ status: option.value })"
          >
            {{ option.label }}
          </button>
        </div>
        <p class="admin-count" role="status">{{ loaded && !error ? `共 ${total} 篇` : '' }}</p>
      </div>
      <RouterLink class="btn btn-primary" :to="{ name: 'admin-post-new' }">
        <AppIcon name="plus" :size="16" />
        新建文章
      </RouterLink>
    </div>

    <ActionError :message="actionError" @dismiss="actionError = ''" />

    <LoadError v-if="error" :message="error" :busy="loading" @retry="reload()" />
    <div v-else-if="loading && !loaded" class="admin-list" role="status">
      <span class="visually-hidden">正在加载文章……</span>
      <div v-for="n in 6" :key="n" class="admin-row">
        <div class="admin-row-main">
          <span class="skeleton sk-line" :style="{ maxWidth: `${200 + (n % 3) * 70}px` }"></span>
          <span class="skeleton sk-line" :style="{ maxWidth: `${420 - (n % 3) * 60}px` }"></span>
        </div>
      </div>
    </div>
    <EmptyState
      v-else-if="!posts.length && filtered"
      title="没有符合条件的文章"
      text="换个关键词，或者看看全部文章。"
    >
      <button type="button" class="btn btn-secondary" @click="clearFilters">清除筛选</button>
    </EmptyState>
    <EmptyState v-else-if="!posts.length" title="还没有文章" text="从新建文章开始，写下第一篇内容。" />

    <div v-else class="admin-list" :aria-busy="loading">
      <article v-for="post in posts" :key="post.id" class="admin-row">
        <div class="admin-row-main">
          <div class="admin-row-head">
            <h2 class="clamp-2">{{ post.title }}</h2>
            <span v-if="isScheduled(post)" class="badge is-accent">定时发布</span>
            <span v-else class="badge" :class="{ 'is-success': post.status === 'published' }">
              {{ statusLabel(post.status) }}
            </span>
            <span v-if="post.tags.length" class="admin-tags">
              <span v-for="tag in post.tags" :key="tag" class="tag">{{ tag }}</span>
            </span>
          </div>
          <p class="admin-row-text clamp-1">
            <span class="admin-row-path">/posts/{{ post.slug }}</span>
            {{ post.summary || '暂无摘要' }}
          </p>
        </div>
        <div class="admin-row-dates">
          <span>更新于 {{ formatDate(post.updated_at) }}</span>
          <span v-if="post.published_at">{{
            isScheduled(post)
              ? `${formatDateTime(post.published_at)} 发布`
              : `发布于 ${formatDate(post.published_at)}`
          }}</span>
        </div>
        <div class="admin-row-actions">
          <RouterLink
            class="btn btn-ghost btn-sm"
            :to="{ name: 'admin-post-edit', params: { id: post.id } }"
          >
            <AppIcon name="edit" :size="16" />
            编辑
          </RouterLink>
          <button
            type="button"
            class="btn btn-sm is-quiet-danger"
            :disabled="deletingId === post.id"
            @click="removePost(post)"
          >
            {{ deletingId === post.id ? '删除中…' : '删除' }}
          </button>
        </div>
      </article>
    </div>

    <ListPager
      v-if="loaded && !error"
      :page="page"
      :total-pages="totalPages"
      :disabled="loading"
      label="文章分页"
      @change="goToPage"
    />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { errorMessage } from '../../api/http.js'
import { deletePost, listAdminPosts } from '../../api/posts.js'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import { usePagedList } from '../../composables/usePagedList.js'
import { formatDate, formatDateTime } from '../../utils/date.js'
import ActionError from './ActionError.vue'
import { confirmDelete, isScheduled } from './helpers.js'

const STATUS_OPTIONS = [
  { label: '全部', value: '' },
  { label: '已发布', value: 'published' },
  { label: '草稿', value: 'draft' }
]
const SEARCH_DELAY = 300

const {
  items: posts,
  total,
  page,
  totalPages,
  filters,
  loading,
  loaded,
  error,
  reload,
  goToPage,
  setFilters
} = usePagedList(
  ({ q, status, ...paging }) =>
    listAdminPosts({
      ...paging,
      q: q.slice(0, 100),
      status: ['published', 'draft'].includes(status) ? status : ''
    }),
  { fallbackError: '文章加载失败，请稍后再试', filterKeys: ['q', 'status'] }
)

// 删除失败时列表仍然有效，提示和加载错误分开显示。
const actionError = ref('')
const deletingId = ref(null)
const keyword = ref(filters.value.q)
const filtered = computed(() => Boolean(filters.value.q || filters.value.status))
let searchTimer = null

watch(keyword, (value) => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    if (value.trim() !== filters.value.q) setFilters({ q: value.trim() }, { replace: true })
  }, SEARCH_DELAY)
})
// 浏览器前进后退时让输入框跟随地址；正在输入的空格不处理。
watch(
  () => filters.value.q,
  (q) => {
    if (q !== keyword.value.trim()) keyword.value = q
  }
)
onBeforeUnmount(() => clearTimeout(searchTimer))

function clearFilters() {
  clearTimeout(searchTimer)
  keyword.value = ''
  setFilters({ q: '', status: '' })
}

function statusLabel(status) {
  return status === 'published' ? '已发布' : '草稿'
}

async function removePost(post) {
  const publicPath = post.status === 'published' && !isScheduled(post) ? `/posts/${post.slug}` : ''
  if (!confirmDelete(`《${post.title}》`, publicPath)) return
  deletingId.value = post.id
  actionError.value = ''
  try {
    await deletePost(post.id)
    await reload({ silent: true })
  } catch (exception) {
    actionError.value = errorMessage(exception, '删除失败，请稍后再试')
  } finally {
    deletingId.value = null
  }
}
</script>

<style scoped>
.post-tools {
  display: flex;
  flex: 1;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-3) var(--sp-4);
}
.post-search {
  position: relative;
  flex: 0 1 280px;
  min-width: 0;
}
.post-search .app-icon {
  position: absolute;
  top: 13px;
  left: 14px;
  color: var(--text-3);
  pointer-events: none;
}
.post-search .input {
  padding-left: 42px;
}
@media (max-width: 700px) {
  /* 新建按钮在上，筛选占满下面的整行。 */
  .post-tools {
    flex: 1 0 100%;
    order: 1;
  }
  .post-search {
    flex: 1 0 100%;
  }
}
</style>
