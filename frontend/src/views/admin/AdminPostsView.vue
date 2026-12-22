<template>
  <div class="admin-posts">
    <div class="admin-toolbar">
      <div>
        <p class="eyebrow">ARTICLES</p>
        <p class="toolbar-meta">共 {{ total }} 篇文章</p>
      </div>
      <RouterLink class="primary-button" :to="{ name: 'admin-post-new' }">
        新建文章
      </RouterLink>
    </div>

    <p v-if="error" class="admin-message admin-message-error" role="alert">{{ error }}</p>
    <p v-else-if="loading" class="admin-message">正在加载文章……</p>
    <div v-else-if="!posts.length" class="admin-empty">
      <h2>还没有文章</h2>
      <p>从新建文章开始，写下第一篇内容。</p>
    </div>

    <div v-else class="admin-post-list">
      <article v-for="post in posts" :key="post.id" class="admin-post-item">
        <div class="admin-post-main">
          <div class="admin-post-heading">
            <h2>{{ post.title }}</h2>
            <span class="status-badge" :class="`status-${post.status}`">
              {{ statusLabel(post.status) }}
            </span>
          </div>
          <p class="admin-post-slug">/posts/{{ post.slug }}</p>
          <p class="admin-post-summary">{{ post.summary || '暂无摘要' }}</p>
          <div class="admin-post-meta">
            <span>更新于 {{ formatDate(post.updated_at) }}</span>
            <span v-if="post.published_at">发布于 {{ formatDate(post.published_at) }}</span>
            <span v-if="post.tags.length" class="admin-tags">
              <span v-for="tag in post.tags" :key="tag" class="admin-tag">{{ tag }}</span>
            </span>
          </div>
        </div>
        <div class="admin-post-actions">
          <RouterLink
            class="ghost-button"
            :to="{ name: 'admin-post-edit', params: { id: post.id } }"
          >
            编辑
          </RouterLink>
          <button
            type="button"
            class="danger-button"
            :disabled="deletingId === post.id"
            @click="removePost(post)"
          >
            {{ deletingId === post.id ? '删除中…' : '删除' }}
          </button>
        </div>
      </article>
    </div>

    <nav
      v-if="!loading && !error && totalPages > 1"
      class="admin-pager"
      aria-label="文章分页"
    >
      <button type="button" :disabled="page <= 1" @click="goToPage(page - 1)">
        上一页
      </button>
      <span>第 {{ page }} / {{ totalPages }} 页</span>
      <button type="button" :disabled="page >= totalPages" @click="goToPage(page + 1)">
        下一页
      </button>
    </nav>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { deletePost, listAdminPosts } from '../../api/posts.js'
import { formatDate } from '../../utils/date.js'

const pageSize = 10
const posts = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(true)
const error = ref('')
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
  error.value = ''
  try {
    await deletePost(post.id)
    await loadPosts()
    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await loadPosts()
    }
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '删除失败，请稍后再试'
    }
  } finally {
    deletingId.value = null
  }
}

onMounted(loadPosts)
</script>

<style scoped>
.admin-posts {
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
.admin-post-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.admin-post-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 22px 24px;
  border: 1px solid #dbe5f1;
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 8px 24px rgba(30, 58, 95, 0.06);
}
.admin-post-main {
  min-width: 0;
}
.admin-post-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.admin-post-heading h2 {
  margin: 0;
  font-size: 19px;
}
.status-badge {
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11px;
}
.status-published {
  background: #dcfce7;
  color: #15803d;
}
.status-draft {
  background: #eef3fa;
  color: #5b7a9e;
}
.admin-post-slug {
  margin: 7px 0 0;
  color: #7a91b2;
  font-size: 12px;
  overflow-wrap: anywhere;
}
.admin-post-summary {
  margin: 8px 0 0;
  color: #53677e;
  font-size: 13px;
  line-height: 1.7;
}
.admin-post-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-top: 10px;
  color: #7a91b2;
  font-size: 12px;
}
.admin-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.admin-tag {
  padding: 2px 8px;
  border-radius: 999px;
  background: #eef5ff;
  color: #2563eb;
}
.admin-post-actions {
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
  .admin-post-item {
    flex-direction: column;
    align-items: stretch;
  }
  .admin-post-actions {
    justify-content: flex-end;
  }
}
</style>
