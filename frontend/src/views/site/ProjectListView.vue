<template>
  <section ref="scroller" class="projects-page">
    <div class="projects-inner">
      <header class="projects-header">
        <p class="projects-kicker">WAPL · PROJECTS</p>
        <h1>项目</h1>
        <p class="projects-lead">一些做过、正在做、想继续完善的项目。</p>
      </header>

      <LoadError v-if="error" :message="error" @retry="reload()" />
      <div v-else-if="loading && !loaded" class="card-grid">
        <p class="visually-hidden" role="status">正在读取项目……</p>
        <div
          v-for="(span, index) in cardSpans(3)"
          :key="index"
          class="project-skeleton shimmer"
          :class="span"
          aria-hidden="true"
        ></div>
      </div>
      <div
        v-else-if="loaded && !projects.length"
        v-tilt="12"
        class="projects-empty liquid-glass"
      >
        <h2>还没有公开项目</h2>
        <p>后台发布第一个项目之后，这里就会出现内容。</p>
      </div>

      <div
        v-else-if="loaded"
        class="card-grid"
        :class="{ 'is-refreshing': loading }"
        :aria-busy="loading"
      >
        <RouterLink
          v-for="(project, index) in projects"
          :key="project.id"
          v-tilt="10"
          v-reveal="index < 4 ? index : index % 3"
          class="project-card liquid-glass"
          :class="spans[index]"
          :to="{ name: 'project-detail', params: { slug: project.slug } }"
          @click="openProject($event, project)"
        >
          <div class="project-cover" :class="`project-tone-${index % 4}`">
            <img
              v-if="project.cover_url && !brokenCovers.has(project.id)"
              :src="mediaUrl(project.cover_url, 1000)"
              alt=""
              :loading="index < 4 ? 'eager' : 'lazy'"
              decoding="async"
              @error="brokenCovers.add(project.id)"
            />
            <span v-else class="project-cover-mark" aria-hidden="true">
              {{ project.title.slice(0, 1) }}
            </span>
          </div>
          <div class="project-card-body">
            <h2>{{ project.title }}</h2>
            <p v-if="project.role || project.period" class="project-facts">
              <span v-if="project.role">{{ project.role }}</span>
              <span v-if="project.period">{{ project.period }}</span>
            </p>
            <p class="project-card-summary">{{ project.summary || '这个项目还没有摘要。' }}</p>
            <ul v-if="project.tech_stack?.length" class="project-tech" aria-label="技术栈">
              <li v-for="tech in project.tech_stack.slice(0, VISIBLE_TECH)" :key="tech">
                {{ tech }}
              </li>
              <li v-if="project.tech_stack.length > VISIBLE_TECH">
                +{{ project.tech_stack.length - VISIBLE_TECH }}
              </li>
            </ul>
            <div class="project-card-foot">
              <span class="project-more">
                查看项目 <span class="project-arrow" aria-hidden="true">→</span>
              </span>
              <span v-if="project.demo_url" class="project-mark">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <circle cx="12" cy="12" r="8.5" />
                  <path d="M3.5 12h17M12 3.5c5 5.5 5 11.5 0 17-5-5.5-5-11.5 0-17Z" />
                </svg>
                在线访问
              </span>
              <span v-if="project.repo_url" class="project-mark">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="m8.5 7-5 5 5 5m7-10 5 5-5 5" />
                </svg>
                代码
              </span>
            </div>
          </div>
        </RouterLink>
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
import { usePagedList } from '../../composables/usePagedList.js'
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { morphCover } from '../../router/viewTransition.js'
import { cardSpans } from '../../utils/cardGrid.js'
import { mediaUrl } from '../../utils/media.js'
import { isPlainClick, rememberPreview } from '../../utils/preview.js'
import '../../styles/card-grid.css'

const VISIBLE_TECH = 5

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
const spans = computed(() => cardSpans(projects.value.length))

function openProject(event, project) {
  if (!isPlainClick(event)) return
  rememberPreview('project', project)
  morphCover(event.currentTarget.querySelector('.project-cover img'))
}

watch(loading, (busy) => {
  if (!busy && !error.value) restore()
})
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
  text-shadow: 0 2px 18px rgba(4, 12, 32, 0.45);
}
.projects-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.78);
  font-size: 11px;
  letter-spacing: 3px;
}
.projects-header h1 {
  margin: 0 0 10px;
  font-size: 38px;
  line-height: 1.25;
}
.projects-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.88);
  font-size: 14px;
  line-height: 1.7;
}
.projects-empty {
  padding: 40px 36px;
  border-radius: 24px;
  color: var(--glass-text);
  font-size: 14px;
  line-height: 1.7;
}
.projects-empty h2 {
  margin: 0 0 8px;
  font-size: 24px;
}
.projects-empty p {
  margin: 0;
  color: var(--glass-muted);
}
.project-card {
  display: flex;
  flex-direction: column;
  border-radius: 24px;
  color: var(--glass-text);
  text-decoration: none;
}
.project-card.liquid-glass.liquid-tiltable {
  transition:
    transform 0.4s var(--ease-out),
    translate 0.45s var(--ease-out),
    --glare-o 0.4s ease,
    box-shadow 0.4s ease;
}
.project-card:is(:hover, :focus-visible) {
  --liquid-shadow:
    0 34px 70px rgba(4, 12, 28, 0.42),
    0 0 44px rgba(129, 140, 248, 0.24),
    inset 0 2px 1px rgba(255, 255, 255, 0.72);
  translate: 0 -6px;
}
.project-card:focus-visible {
  outline: 3px solid #7dd3fc;
  outline-offset: 3px;
}
.project-skeleton {
  min-height: 380px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 24px;
  background: rgba(160, 184, 220, 0.2);
}
.project-cover {
  display: grid;
  place-items: center;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  background: linear-gradient(135deg, rgba(56, 189, 248, 0.9), rgba(37, 99, 235, 0.7));
}
.span-half > .project-cover {
  aspect-ratio: 2 / 1;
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
  min-height: 0;
  object-fit: cover;
  transition: transform 0.9s var(--ease-out);
}
.project-card:is(:hover, :focus-visible) .project-cover img {
  transform: scale(1.06);
}
.project-cover-mark {
  color: rgba(255, 255, 255, 0.86);
  font-size: 48px;
  font-weight: 600;
  text-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
}
.project-card-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  padding: 22px 24px 20px;
}
.project-card-body h2 {
  margin: 0 0 6px;
  font-size: 21px;
  line-height: 1.4;
  overflow-wrap: anywhere;
}
.project-facts {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 14px;
  margin: 0 0 10px;
  color: var(--glass-muted);
  font-size: 12px;
}
.project-card-summary {
  margin: 0 0 16px;
  color: var(--glass-text);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
}
.project-tech {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0 0 18px;
  padding: 0;
  list-style: none;
}
.project-tech li {
  padding: 3px 11px;
  border: 1px solid rgba(255, 255, 255, 0.6);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.5);
  color: #1e3a7a;
  font-size: 12px;
  overflow-wrap: anywhere;
}
.project-card-foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 16px;
  margin-top: auto;
  padding-top: 14px;
  border-top: 1px solid rgba(18, 38, 63, 0.13);
}
.project-more {
  margin-right: auto;
  color: var(--glass-link);
  font-size: 13px;
  font-weight: var(--font-weight-ui);
}
.project-arrow {
  display: inline-block;
  transition: transform 0.45s var(--ease-spring);
}
.project-card:is(:hover, :focus-visible) .project-arrow {
  transform: translateX(6px);
}
.project-mark {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--glass-muted);
  font-size: 12px;
}
.project-mark svg {
  width: 14px;
  height: 14px;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.8;
}
/* 只有一个项目时横向排开，左图右文。 */
@media (min-width: 901px) {
  .project-card.span-full {
    flex-direction: row;
  }
  .project-card.span-full .project-cover {
    flex: 0 0 54%;
  }
  .project-card.span-full .project-card-body {
    padding: 32px;
  }
  .project-card.span-full h2 {
    font-size: 26px;
  }
}
@media (max-width: 900px) {
  .projects-page {
    padding: 20px;
  }
  .projects-header h1 {
    font-size: 34px;
  }
  .project-card-body {
    padding: 18px 20px 16px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .project-card.liquid-glass.liquid-tiltable,
  .project-cover img,
  .project-arrow {
    transition: none;
  }
  .project-card:is(:hover, :focus-visible) {
    translate: none;
  }
  .project-card:is(:hover, :focus-visible) :is(.project-cover img, .project-arrow) {
    transform: none;
  }
}
</style>
