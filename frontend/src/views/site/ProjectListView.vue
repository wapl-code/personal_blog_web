<template>
  <section class="projects-page">
    <div class="projects-inner">
      <header class="projects-header">
        <p class="projects-kicker">WAPL · PROJECTS</p>
        <h1>项目</h1>
        <p class="projects-lead">一些做过、正在做、想继续完善的项目。</p>
      </header>

      <p
        v-if="error"
        v-tilt="12"
        class="projects-state projects-state-error liquid-glass liquid-glass-error"
        role="alert"
      >
        {{ error }}
      </p>
      <p v-else-if="loading" v-tilt="12" class="projects-state liquid-glass">
        正在读取项目……
      </p>
      <div
        v-else-if="!projects.length"
        v-tilt="12"
        class="projects-state projects-empty liquid-glass"
      >
        <h2>还没有公开项目</h2>
        <p>后台发布第一个项目之后，这里就会出现内容。</p>
      </div>

      <div v-else class="project-grid">
        <RouterLink
          v-for="(project, index) in projects"
          :key="project.id"
          class="project-card"
          :to="{ name: 'project-detail', params: { slug: project.slug } }"
        >
          <div class="project-cover" :class="`project-tone-${index % 4}`">
            <img
              v-if="project.cover_url"
              :src="mediaUrl(project.cover_url, 800)"
              alt=""
              loading="lazy"
              decoding="async"
              @error="onCoverError(project)"
            />
            <span v-else class="project-cover-mark" aria-hidden="true">
              {{ project.title.slice(0, 1) }}
            </span>
          </div>
          <div class="project-card-body">
            <h2>{{ project.title }}</h2>
            <p>{{ project.summary || '这个项目还没有摘要。' }}</p>
            <span class="project-more">查看项目 →</span>
          </div>
        </RouterLink>
      </div>

      <nav
        v-if="!loading && !error && totalPages > 1"
        class="projects-pager"
        aria-label="项目分页"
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
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { listProjects } from '../../api/projects.js'
import { mediaUrl } from '../../utils/media.js'

const pageSize = 9
const projects = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(true)
const error = ref('')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

function onCoverError(project) {
  project.cover_url = null
}

async function loadProjects() {
  loading.value = true
  error.value = ''
  try {
    const data = await listProjects({ page: page.value, page_size: pageSize })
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

onMounted(loadProjects)
</script>

<style scoped>
.projects-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.projects-inner {
  max-width: 1180px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}
.projects-header {
  color: #fff;
}
.projects-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.68);
  font-size: 11px;
  letter-spacing: 3px;
}
.projects-header h1 {
  margin: 0 0 10px;
  font-size: 34px;
}
.projects-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.8);
  font-size: 14px;
  line-height: 1.7;
}
.projects-state {
  margin: 0;
  padding: 24px 26px;
  border-radius: 20px;
  color: #22344c;
  font-size: 14px;
  line-height: 1.7;
}
.projects-state-error {
  color: #991b1b;
}
.projects-empty h2 {
  margin: 0 0 8px;
  font-size: 20px;
}
.projects-empty p {
  margin: 0;
  color: #53677e;
}
.project-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 18px;
}
.project-card {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.65);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.6);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
  box-shadow: 0 16px 40px rgba(18, 38, 63, 0.13);
  color: #12263f;
  text-decoration: none;
  transition: transform 0.2s ease, background 0.2s ease;
}
.project-card:hover {
  transform: translateY(-3px);
  background: rgba(255, 255, 255, 0.75);
}
.project-cover {
  position: relative;
  display: grid;
  place-items: center;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  background: linear-gradient(135deg, rgba(56, 189, 248, 0.9), rgba(37, 99, 235, 0.7));
}
.project-tone-1 {
  background: linear-gradient(135deg, rgba(147, 51, 234, 0.75), rgba(56, 189, 248, 0.75));
}
.project-tone-2 {
  background: linear-gradient(135deg, rgba(225, 29, 72, 0.55), rgba(250, 204, 21, 0.65));
}
.project-tone-3 {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.7), rgba(56, 189, 248, 0.75));
}
.project-cover img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.project-cover-mark {
  color: rgba(255, 255, 255, 0.86);
  font-size: 48px;
  font-weight: 600;
  text-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
}
.project-card-body {
  padding: 20px 22px 22px;
}
.project-card-body h2 {
  margin: 0 0 8px;
  font-size: 20px;
  line-height: 1.4;
}
.project-card-body p {
  margin: 0 0 16px;
  color: var(--text-body);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
}
.project-more {
  color: #2563eb;
  font-size: 13px;
}
.projects-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  padding-bottom: 12px;
  color: rgba(255, 255, 255, 0.85);
  font-size: 13px;
}
.projects-pager button {
  padding: 8px 14px;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.18);
  color: #fff;
  font: inherit;
  cursor: pointer;
}
.projects-pager button:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.3);
}
.projects-pager button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
@media (max-width: 900px) {
  .projects-page {
    padding: 20px;
  }
  .projects-header h1 {
    font-size: 32px;
  }
}
</style>
