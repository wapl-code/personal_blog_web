<template>
  <div class="admin-page">
    <div class="admin-toolbar">
      <p class="admin-count">{{ total ? `共 ${total} 个项目` : '' }}</p>
      <RouterLink class="btn btn-primary" :to="{ name: 'admin-project-new' }">
        <AppIcon name="plus" :size="16" />
        新建项目
      </RouterLink>
    </div>

    <ActionError :message="actionError" @dismiss="actionError = ''" />

    <LoadError v-if="error" :message="error" :busy="loading" @retry="loadProjects" />
    <div v-else-if="loading" class="admin-list" role="status">
      <span class="visually-hidden">正在加载项目……</span>
      <div v-for="n in 6" :key="n" class="admin-row">
        <div class="admin-row-main">
          <span class="skeleton sk-line" :style="{ maxWidth: `${200 + (n % 3) * 70}px` }"></span>
          <span class="skeleton sk-line" :style="{ maxWidth: `${420 - (n % 3) * 60}px` }"></span>
        </div>
      </div>
    </div>
    <EmptyState v-else-if="!projects.length" title="还没有项目" text="从新建项目开始，记录做过的作品。" />

    <div v-else class="admin-list">
      <article v-for="project in projects" :key="project.id" class="admin-row">
        <div class="admin-row-main">
          <div class="admin-row-head">
            <h2 class="clamp-2">{{ project.title }}</h2>
            <span class="badge" :class="{ 'is-success': project.status === 'published' }">
              {{ statusLabel(project.status) }}
            </span>
            <span v-if="project.demo_url || project.repo_url" class="admin-tags">
              <span v-if="project.demo_url" class="tag">Demo</span>
              <span v-if="project.repo_url" class="tag">仓库</span>
            </span>
          </div>
          <p class="admin-row-text clamp-1">
            <span class="admin-row-path">/projects/{{ project.slug }}</span>
            {{ project.summary || '暂无摘要' }}
          </p>
        </div>
        <div class="admin-row-dates">
          <span>更新于 {{ formatDate(project.updated_at) }}</span>
          <span>排序 {{ project.sort_order }}</span>
        </div>
        <div class="admin-row-actions">
          <RouterLink
            class="btn btn-ghost btn-sm"
            :to="{ name: 'admin-project-edit', params: { id: project.id } }"
          >
            <AppIcon name="edit" :size="16" />
            编辑
          </RouterLink>
          <button
            type="button"
            class="btn btn-sm is-quiet-danger"
            :disabled="deletingId === project.id"
            @click="removeProject(project)"
          >
            {{ deletingId === project.id ? '删除中…' : '删除' }}
          </button>
        </div>
      </article>
    </div>

    <ListPager
      v-if="!loading && !error"
      :page="page"
      :total-pages="totalPages"
      label="项目分页"
      @change="goToPage"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { deleteProject, listAdminProjects } from '../../api/projects.js'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import { formatDate } from '../../utils/date.js'
import ActionError from './ActionError.vue'
import { confirmDelete } from './helpers.js'

const pageSize = 10
const projects = ref([])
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

async function loadProjects() {
  loading.value = true
  error.value = ''
  try {
    const data = await listAdminProjects({ page: page.value, page_size: pageSize })
    projects.value = data.items
    total.value = data.total
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '项目加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

function goToPage(nextPage) {
  if (nextPage < 1 || nextPage > totalPages.value || loading.value) return
  page.value = nextPage
  loadProjects()
}

async function removeProject(project) {
  if (!confirmDelete(`《${project.title}》`, project.status === 'published' ? `/projects/${project.slug}` : '')) return
  deletingId.value = project.id
  actionError.value = ''
  try {
    await deleteProject(project.id)
    await loadProjects()
    if (page.value > totalPages.value) {
      page.value = totalPages.value
      await loadProjects()
    }
  } catch (exception) {
    if (exception?.status !== 401) {
      actionError.value = exception?.message || '删除失败，请稍后再试'
    }
  } finally {
    deletingId.value = null
  }
}

onMounted(loadProjects)
</script>
