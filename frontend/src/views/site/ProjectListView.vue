<template>
  <section ref="scroller" class="page">
    <div class="page-inner">
      <PageHeader title="项目" lead="做过的，和还在做的。" />

      <LoadError v-if="error" :message="error" @retry="reload()" />
      <div v-else-if="loading && !loaded">
        <p class="visually-hidden" role="status">正在读取项目……</p>
        <div class="projects" aria-hidden="true">
          <div v-for="n in 4" :key="n" class="card project">
            <i class="skeleton project-cover"></i>
            <div class="project-text">
              <i class="skeleton" style="width: 46%; height: 24px"></i>
              <i class="skeleton" style="width: 88%; height: 15px"></i>
              <i class="skeleton" style="width: 34%; height: 13px"></i>
            </div>
          </div>
        </div>
      </div>
      <EmptyState
        v-else-if="loaded && !projects.length"
        title="还没有公开的项目"
        text="第一个项目发布后会出现在这里。"
      />

      <div
        v-else-if="loaded"
        class="projects"
        :class="{ 'is-refreshing': loading, 'is-text': !hasCovers }"
        :aria-busy="loading"
      >
        <article
          v-for="(project, index) in projects"
          :key="project.id"
          v-reveal="index < 4 ? index : index % 2"
          v-tilt
          class="card is-link project zoom-parent"
        >
          <div v-if="hasCovers" class="frame is-zoom project-cover">
            <img
              v-if="showsCover(project)"
              alt=""
              :loading="index < 4 ? 'eager' : 'lazy'"
              decoding="async"
              v-bind="mediaImage(project.cover_url, { desktop: 560, phone: 92 })"
              @error="brokenCovers.add(project.id)"
            />
            <span v-else class="frame-fallback" aria-hidden="true">
              {{ initial(project.title) }}
            </span>
          </div>
          <div class="project-text">
            <h2>
              <RouterLink
                class="project-link"
                :to="{ name: 'project-detail', params: { slug: project.slug } }"
                @click="openProject($event, project)"
              >
                <span class="tilt-layer">{{ project.title }}</span>
              </RouterLink>
            </h2>
            <p v-if="project.summary" class="project-summary clamp-3 tilt-layer">{{ project.summary }}</p>
            <p v-if="project.role || project.period" class="meta tilt-layer">
              <span v-if="project.role">{{ project.role }}</span>
              <span v-if="project.period">{{ project.period }}</span>
            </p>
            <div class="project-foot">
              <ul v-if="project.tech_stack?.length" class="project-tech tilt-layer" aria-label="技术栈">
                <li
                  v-for="tech in project.tech_stack.slice(0, VISIBLE_TECH)"
                  :key="tech"
                  class="tag"
                >
                  {{ tech }}
                </li>
                <li v-if="project.tech_stack.length > VISIBLE_TECH" class="tag">
                  +{{ project.tech_stack.length - VISIBLE_TECH }}
                </li>
              </ul>
              <p v-if="linksOf(project).length" class="project-links tilt-layer">
                <a
                  v-for="link in linksOf(project)"
                  :key="link.label"
                  class="text-link"
                  :href="link.href"
                  target="_blank"
                  rel="noopener noreferrer"
                  :aria-label="`${link.label}：${project.title}`"
                >
                  <AppIcon :name="link.icon" :size="16" />
                  {{ link.label }}
                </a>
              </p>
            </div>
          </div>
        </article>
      </div>

      <ListPager
        v-if="loaded && !error"
        :page="page"
        :total-pages="totalPages"
        :disabled="loading"
        label="项目分页"
        @change="goToPage"
      />
    </div>
  </section>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { listProjects } from '../../api/projects.js'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import PageHeader from '../../components/ui/PageHeader.vue'
import { usePagedList } from '../../composables/usePagedList.js'
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { morphCover } from '../../router/viewTransition.js'
import { safeHref } from '../../utils/links.js'
import { mediaImage } from '../../utils/media.js'
import { isPlainClick, rememberPreview } from '../../utils/preview.js'

const VISIBLE_TECH = 4

const scroller = ref(null)
const brokenCovers = reactive(new Set())

const {
  items: projects,
  page,
  totalPages,
  loading,
  loaded,
  error,
  reload,
  goToPage
} = usePagedList(listProjects, {
  pageSize: 9,
  fallbackError: '项目加载失败，请稍后再试'
})
const { restore } = useScrollMemory(scroller)
// 一张封面都没有时改用纯文字排版，不摆一排空图框。
const hasCovers = computed(() => projects.value.some(showsCover))

function showsCover(project) {
  return Boolean(project.cover_url) && !brokenCovers.has(project.id)
}

function initial(title) {
  return [...String(title || '').trim()][0]?.toUpperCase() || '·'
}

function linksOf(project) {
  return [
    { label: '在线访问', icon: 'external', href: safeHref(project.demo_url) },
    { label: '代码', icon: 'code', href: safeHref(project.repo_url) }
  ].filter((link) => link.href)
}

function openProject(event, project) {
  if (!isPlainClick(event)) return
  const cover = event.currentTarget.closest('.project').querySelector('.project-cover img')
  rememberPreview('project', project, cover)
  morphCover(cover)
}

watch(loading, (busy) => {
  if (!busy && !error.value) restore()
})
</script>

<style scoped>
.projects {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  transition: opacity var(--dur-2) ease;
}
.projects.is-refreshing {
  opacity: 0.55;
}
.project {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: var(--sp-3);
}
.project-cover {
  display: block;
  aspect-ratio: 16 / 10;
}
.project-text {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--sp-2);
  min-width: 0;
  padding: var(--sp-4) var(--sp-2) var(--sp-2);
}
.project h2 {
  font-size: var(--fs-lg);
  overflow-wrap: anywhere;
}
/* 整张卡片都能点开详情；外部链接叠在上层，单独可点。
   倾斜时前景层会成为定位参照，所以加在每段文字上，不能加在包着链接的 .project-text 上。 */
.project-link {
  color: inherit;
  text-decoration: none;
}
.project-link > span {
  display: inline-block;
}
.project-link::after {
  position: absolute;
  inset: 0;
  z-index: 1;
  border-radius: var(--r-lg);
  content: '';
}
.project-link:focus-visible {
  outline: none;
}
.project-link:focus-visible::after {
  outline: 2px solid var(--accent);
  outline-offset: 4px;
}
.project-summary {
  color: var(--text-2);
}
.project-foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-2) var(--sp-4);
  margin-top: auto;
  padding-top: var(--sp-1);
}
.project-tech {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  min-width: 0;
  margin: 0;
  padding: 0;
  list-style: none;
}
.project-links {
  position: relative;
  z-index: 2;
  display: flex;
  gap: var(--sp-4);
}
/* 卡片倾斜时链接会移动几像素，扩大可点范围，避免点到下面的卡片。 */
.project-links .text-link {
  position: relative;
}
.project-links .text-link::after {
  position: absolute;
  inset: -10px -8px;
  content: '';
}
/* 总数为单数时第一个项目横向占满一行，后面的两两成行，不会剩下半行空位。 */
@media (min-width: 701px) {
  .projects:not(.is-text) > .project:first-child:nth-last-child(odd) {
    display: grid;
    grid-column: 1 / -1;
    grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
    gap: var(--sp-6);
    align-items: center;
  }
  .projects:not(.is-text) > .project:first-child:nth-last-child(odd) .project-text {
    gap: var(--sp-3);
    padding: 0 var(--sp-4) 0 0;
  }
  .projects:not(.is-text) > .project:first-child:nth-last-child(odd) h2 {
    font-size: var(--fs-xl);
  }
}
.projects.is-text {
  grid-template-columns: minmax(0, 1fr);
  max-width: 820px;
}
.is-text .project {
  padding: var(--sp-5);
}
.is-text .project-text {
  padding: 0;
}
@media (max-width: 900px) {
  .project-foot {
    row-gap: 0;
  }
  .project-links .text-link {
    min-height: 44px;
  }
}
@media (max-width: 700px) {
  .projects {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (prefers-reduced-motion: reduce) {
  .projects {
    transition: none;
  }
}
</style>
