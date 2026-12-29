<template>
  <div class="reading-shell">
    <section ref="scroller" class="reading-page" tabindex="-1">
      <div class="reading-inner" :class="{ 'has-toc': toc.length || loading }">
        <RouterLink v-slot="{ href, navigate }" :to="{ name: 'projects' }" custom>
          <a
            class="text-link is-back reading-back"
            :href="href"
            @click="backToList($event, navigate)"
          >
            <AppIcon name="arrow-left" :size="16" />
            全部项目
          </a>
        </RouterLink>

        <EmptyState
          v-if="notFound"
          heading="h1"
          title="项目不存在"
          text="它可能还没有发布，或者地址写错了。"
        >
          <RouterLink class="btn btn-secondary" :to="{ name: 'projects' }">回到项目列表</RouterLink>
        </EmptyState>
        <LoadError v-else-if="error" :message="error" @retry="loadProject" />

        <div v-else class="reading-layout" :aria-busy="loading">
          <TableOfContents
            v-if="toc.length"
            class="reading-toc"
            :items="toc"
            :scroller="scroller"
            @select="articleBody?.goToHeading($event)"
          />
          <div
            v-else-if="loading"
            class="skeleton reading-toc reading-toc-placeholder"
            aria-hidden="true"
          ></div>

          <article class="reading-main">
            <p v-if="loading" class="visually-hidden" role="status">正在读取项目……</p>
            <template v-if="shown">
              <header>
                <h1 class="reading-title">{{ shown.title }}</h1>
                <p v-if="shown.summary" class="reading-lead">{{ shown.summary }}</p>
                <div v-if="demoUrl || repoUrl" class="project-actions">
                  <a
                    v-if="demoUrl"
                    class="btn btn-primary"
                    :href="demoUrl"
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    在线访问
                    <AppIcon name="external" :size="16" />
                  </a>
                  <a
                    v-if="repoUrl"
                    class="btn btn-secondary"
                    :href="repoUrl"
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <AppIcon name="code" :size="16" />
                    代码仓库
                  </a>
                </div>
              </header>

              <img
                v-if="shown.cover_url && !coverFailed"
                class="reading-cover"
                :style="coverStyle"
                :src="mediaUrl(shown.cover_url, 1600)"
                alt=""
                decoding="async"
                @error="coverFailed = true"
              />

              <dl
                v-if="shown.role || shown.period || shown.tech_stack?.length"
                class="project-facts"
              >
                <div v-if="shown.role">
                  <dt>角色</dt>
                  <dd>{{ shown.role }}</dd>
                </div>
                <div v-if="shown.period">
                  <dt>时间</dt>
                  <dd>{{ shown.period }}</dd>
                </div>
                <div v-if="shown.tech_stack?.length">
                  <dt>技术栈</dt>
                  <dd class="project-tech">
                    <span v-for="tech in shown.tech_stack" :key="tech" class="tag">{{ tech }}</span>
                  </dd>
                </div>
              </dl>
            </template>

            <ArticleBody
              v-if="project?.description_md"
              ref="articleBody"
              class="reading-body"
              :html="article.html"
              :scroller="scroller"
            />
            <p v-else-if="project" class="project-empty">这个项目还没有详细说明。</p>
            <ArticleSkeleton v-else :header="!shown" :class="{ 'reading-body': shown }" />
          </article>
        </div>
      </div>
    </section>
    <ReadingProgress :scroller="scroller" />
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { errorMessage } from '../../api/http.js'
import { getProject } from '../../api/projects.js'
import ArticleBody from '../../components/ArticleBody.vue'
import ArticleSkeleton from '../../components/ArticleSkeleton.vue'
import LoadError from '../../components/LoadError.vue'
import ReadingProgress from '../../components/ReadingProgress.vue'
import TableOfContents from '../../components/TableOfContents.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { useSiteStore } from '../../stores/site.js'
import { safeHref } from '../../utils/links.js'
import { renderMarkdownWithToc } from '../../utils/markdown.js'
import { mediaUrl } from '../../utils/media.js'
import { readPreview } from '../../utils/preview.js'
import '../../styles/reading.css'

const MIN_TOC_ITEMS = 3

const route = useRoute()
const router = useRouter()
const siteStore = useSiteStore()
const ownRouteName = route.name
const scroller = ref(null)
const articleBody = ref(null)
const project = ref(null)
const loading = ref(true)
const notFound = ref(false)
const error = ref('')
const coverFailed = ref(false)
// 从列表点进来时先显示列表里已有的标题和封面，正文加载完再接上。
const preview = ref(null)
const shown = computed(() => project.value || (loading.value ? preview.value : null))
// 列表里的小图已经在缓存中，大图到达前先垫在下面。
const coverStyle = computed(() =>
  preview.value?.cover_url
    ? { backgroundImage: `url(${JSON.stringify(mediaUrl(preview.value.cover_url, 1000))})` }
    : null
)
let requestId = 0

const { restore } = useScrollMemory(scroller)

const demoUrl = computed(() => safeHref(shown.value?.demo_url))
const repoUrl = computed(() => safeHref(shown.value?.repo_url))
const article = computed(() => renderMarkdownWithToc(project.value?.description_md))
const toc = computed(() =>
  article.value.toc.length >= MIN_TOC_ITEMS ? article.value.toc : []
)

/** 从列表进来的读者回到原来的页码和位置，其他情况打开列表首页。 */
function backToList(event, navigate) {
  const modified = event.button || event.metaKey || event.ctrlKey || event.shiftKey
  const previous = window.history.state?.back
  if (modified || !previous || router.resolve(previous).name !== 'projects') {
    navigate(event)
    return
  }
  event.preventDefault()
  router.back()
}

async function loadProject() {
  requestId += 1
  const current = requestId
  loading.value = true
  notFound.value = false
  error.value = ''
  coverFailed.value = false
  project.value = null
  preview.value = readPreview('project', String(route.params.slug))
  if (scroller.value) scroller.value.scrollTop = 0
  try {
    const data = await getProject(String(route.params.slug))
    if (current !== requestId) return
    project.value = data
  } catch (exception) {
    if (current !== requestId) return
    if (exception?.status === 404) notFound.value = true
    else error.value = errorMessage(exception, '项目加载失败，请稍后再试')
  }
  loading.value = false
  if (!project.value) return
  await restore()
  await nextTick()
  if (current === requestId && route.hash && !scroller.value?.scrollTop) {
    articleBody.value?.goToHeading(route.hash.slice(1), {
      smooth: false,
      updateUrl: false
    })
  }
}

watch(
  () => route.params.slug,
  () => {
    if (route.name === ownRouteName) loadProject()
  },
  { immediate: true }
)

// 路由切换会重设标题，因此地址变化后也要重新写入；离开本页后不再改动。
watch(
  [project, () => route.fullPath, () => siteStore.settings.title],
  () => {
    if (!project.value || route.name !== ownRouteName) return
    document.title = `${project.value.title} · ${siteStore.settings.title || 'wapl 的小站'}`
  }
)

onBeforeUnmount(() => {
  requestId += 1
})
</script>

<style scoped>
.project-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin-top: var(--sp-5);
}
.project-facts {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-4) var(--sp-7);
  margin: var(--sp-5) 0 0;
  padding-bottom: var(--sp-5);
  border-bottom: 1px solid var(--line);
  font-size: 14px;
  line-height: var(--lh-ui);
}
.project-facts dt {
  margin-bottom: var(--sp-1);
  color: var(--text-3);
  font-size: var(--fs-sm);
}
.project-facts dd {
  margin: 0;
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
}
.project-tech {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.project-empty {
  margin-top: var(--sp-5);
  color: var(--text-3);
}
@media (max-width: 900px) {
  .reading-back {
    min-height: 44px;
    margin-bottom: var(--sp-2);
  }
}
@media (max-width: 600px) {
  .project-facts {
    column-gap: var(--sp-6);
  }
}
</style>
