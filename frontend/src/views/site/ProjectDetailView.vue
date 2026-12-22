<template>
  <section class="project-detail-page">
    <div class="project-detail-inner">
      <RouterLink class="back-link" :to="{ name: 'projects' }">← 返回项目列表</RouterLink>

      <p v-if="loading" class="project-state">正在读取项目……</p>
      <div v-else-if="notFound" class="project-state project-state-empty">
        <h1>项目不存在</h1>
        <p>它可能还没有发布，或者地址写错了。</p>
        <RouterLink :to="{ name: 'projects' }">回到项目列表</RouterLink>
      </div>
      <p v-else-if="error" class="project-state project-state-error" role="alert">
        {{ error }}
      </p>

      <article v-else-if="project" class="project-article">
        <header class="project-header">
          <p class="project-kicker">WAPL · PROJECT</p>
          <h1>{{ project.title }}</h1>
          <p v-if="project.summary" class="project-summary">{{ project.summary }}</p>
          <div v-if="project.demo_url || project.repo_url" class="project-links">
            <a
              v-if="project.demo_url"
              :href="project.demo_url"
              target="_blank"
              rel="noopener noreferrer"
            >
              在线访问 ↗
            </a>
            <a
              v-if="project.repo_url"
              :href="project.repo_url"
              target="_blank"
              rel="noopener noreferrer"
            >
              代码仓库 ↗
            </a>
          </div>
        </header>

        <img
          v-if="project.cover_url && !coverFailed"
          class="project-cover"
          :src="mediaUrl(project.cover_url, 1600)"
          alt=""
          decoding="async"
          @error="coverFailed = true"
        />

        <div
          v-if="project.description_md"
          class="markdown-body"
          v-html="renderedDescription"
        ></div>
        <p v-else class="project-empty">这个项目还没有详细说明。</p>
      </article>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { getProject } from '../../api/projects.js'
import { useSiteStore } from '../../stores/site.js'
import { renderMarkdown } from '../../utils/markdown.js'
import { mediaUrl } from '../../utils/media.js'

const route = useRoute()
const siteStore = useSiteStore()
const project = ref(null)
const loading = ref(true)
const notFound = ref(false)
const error = ref('')
const coverFailed = ref(false)

const renderedDescription = computed(() =>
  renderMarkdown(project.value?.description_md || '')
)

async function loadProject() {
  loading.value = true
  notFound.value = false
  error.value = ''
  coverFailed.value = false
  project.value = null
  try {
    const data = await getProject(String(route.params.slug))
    project.value = data
    document.title = `${data.title} · ${siteStore.settings.title || 'wapl 的小站'}`
  } catch (exception) {
    if (exception?.status === 404) {
      notFound.value = true
    } else if (exception?.status !== 401) {
      error.value = exception?.message || '项目加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

onMounted(loadProject)
watch(
  () => route.params.slug,
  (nextSlug, previousSlug) => {
    if (nextSlug && nextSlug !== previousSlug) loadProject()
  }
)
</script>

<style scoped>
.project-detail-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.project-detail-inner {
  max-width: 960px;
  margin: 0 auto;
}
.back-link {
  display: inline-block;
  margin-bottom: 18px;
  color: rgba(255, 255, 255, 0.82);
  font-size: 13px;
  text-decoration: none;
}
.back-link:hover {
  color: #fff;
  text-decoration: underline;
}
.project-state {
  margin: 0;
  padding: 28px;
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.78);
  color: #22344c;
  font-size: 14px;
  line-height: 1.8;
}
.project-state-error {
  border-color: rgba(248, 113, 113, 0.55);
  background: rgba(254, 226, 226, 0.85);
  color: #991b1b;
}
.project-state-empty h1 {
  margin: 0 0 8px;
}
.project-state-empty p {
  margin: 0 0 16px;
}
.project-state-empty a {
  color: #2563eb;
}
.project-article {
  padding: 48px;
  border: 1px solid rgba(255, 255, 255, 0.8);
  border-radius: 28px;
  background: rgba(255, 255, 255, 0.92);
  -webkit-backdrop-filter: blur(16px);
  backdrop-filter: blur(16px);
  box-shadow: 0 22px 60px rgba(4, 15, 35, 0.25);
  color: #15233a;
}
.project-kicker {
  margin: 0 0 12px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 3px;
}
.project-header h1 {
  margin: 0 0 14px;
  font-size: 34px;
  line-height: 1.3;
}
.project-summary {
  margin: 0;
  padding: 16px 18px;
  border-left: 3px solid #38bdf8;
  border-radius: 0 12px 12px 0;
  background: #f4f8fd;
  color: var(--text-body);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
}
.project-links {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 18px;
}
.project-links a {
  padding: 8px 14px;
  border: 1px solid #bfd4ea;
  border-radius: 9px;
  color: #1d4ed8;
  font-size: 13px;
  text-decoration: none;
}
.project-links a:hover {
  background: #eff6ff;
}
.project-cover {
  display: block;
  width: 100%;
  max-height: 420px;
  margin: 26px 0 0;
  border-radius: 18px;
  object-fit: cover;
}
.project-article .markdown-body {
  margin-top: 30px;
}
.project-empty {
  margin: 30px 0 0;
  color: #6b86a6;
  font-size: 14px;
}
@media (max-width: 900px) {
  .project-detail-page {
    padding: 20px;
  }
  .project-article {
    padding: 26px 22px;
  }
  .project-header h1 {
    font-size: 30px;
  }
}
</style>
