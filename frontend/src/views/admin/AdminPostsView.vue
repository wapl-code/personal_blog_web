<template>
  <div class="admin-page">
    <div class="admin-toolbar">
      <p class="admin-count">{{ total ? `共 ${total} 篇文章` : '' }}</p>
      <RouterLink class="btn btn-primary" :to="{ name: 'admin-post-new' }">
        <AppIcon name="plus" :size="16" />
        新建文章
      </RouterLink>
    </div>

    <ActionError :message="actionError" @dismiss="actionError = ''" />

    <LoadError v-if="error" :message="error" :busy="loading" @retry="loadPosts" />
    <div v-else-if="loading" class="admin-list" role="status">
      <span class="visually-hidden">正在加载文章……</span>
      <div v-for="n in 6" :key="n" class="admin-row">
        <div class="admin-row-main">
          <span class="skeleton sk-line" :style="{ maxWidth: `${200 + (n % 3) * 70}px` }"></span>
          <span class="skeleton sk-line" :style="{ maxWidth: `${420 - (n % 3) * 60}px` }"></span>
        </div>
      </div>
    </div>
    <EmptyState v-else-if="!posts.length" title="还没有文章" text="从新建文章开始，写下第一篇内容。" />

    <div v-else class="admin-list">
      <article v-for="post in posts" :key="post.id" class="admin-row">
        <div class="admin-row-main">
          <div class="admin-row-head">
            <h2 class="clamp-2">{{ post.title }}</h2>
            <span class="badge" :class="{ 'is-success': post.status === 'published' }">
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
          <span v-if="post.published_at">发布于 {{ formatDate(post.published_at) }}</span>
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
      v-if="!loading && !error"
      :page="page"
      :total-pages="totalPages"
      label="文章分页"
      @change="goToPage"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { deletePost, listAdminPosts } from '../../api/posts.js'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import { formatDate } from '../../utils/date.js'
import ActionError from './ActionError.vue'

const pageSize = 10
const posts = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(true)
const error = ref('')
// 删除失败时列表仍然有效，提示和加载错误分开显示。
const actionError = ref('')
const deletingId = ref(null)

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

function statusLabel(status) {
  return status === 'published' ? '已发布' : '草稿'
}

async function loadPosts() {
  loading.value = true
  error.value = ''
  try {
    const data = await listAdminPosts({ page: page.value, page_size: pageSize })
    posts.value = data.items
    total.value = data.total
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '文章加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

function goToPage(nextPage) {
  if (nextPage < 1 || nextPage > totalPages.value || loading.value) return
  page.value = nextPage
  loadPosts()
}

async function removePost(post) {
  if (!window.confirm(`确定删除《${post.title}》吗？`)) return
  deletingId.value = post.id
  actionError.value = ''
  try {
    await deletePost(post.id)
    await loadPosts()
    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await loadPosts()
    }
  } catch (exception) {
    if (exception?.status !== 401) {
      actionError.value = exception?.message || '删除失败，请稍后再试'
    }
  } finally {
    deletingId.value = null
  }
}

onMounted(loadPosts)
</script>
