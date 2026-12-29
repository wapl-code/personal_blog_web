<template>
  <section aria-labelledby="home-projects-title">
    <header class="section-head">
      <h2 id="home-projects-title">精选项目</h2>
      <RouterLink class="text-link" :to="{ name: 'projects' }">
        全部项目
        <AppIcon name="arrow-right" :size="16" />
      </RouterLink>
    </header>

    <ul class="projects" :class="`count-${projects.length}`">
      <li v-for="project in projects" :key="project.id">
        <RouterLink
          v-tilt
          class="project zoom-parent"
          :to="{ name: 'project-detail', params: { slug: project.slug } }"
          @click="flyCover"
        >
          <span class="frame is-zoom project-cover">
            <img
              v-if="project.cover_url && !broken.has(project.id)"
              :src="mediaUrl(project.cover_url, 600)"
              alt=""
              loading="lazy"
              decoding="async"
              @error="broken.add(project.id)"
            />
            <span v-else class="frame-fallback" aria-hidden="true">{{ initial(project.title) }}</span>
          </span>
          <span class="project-text tilt-layer">
            <strong class="clamp-1">{{ project.title }}</strong>
            <span v-if="project.summary" class="project-summary clamp-2">{{ project.summary }}</span>
            <span v-if="meta(project)" class="meta">{{ meta(project) }}</span>
            <span v-if="tags(project).length" class="project-tags">
              <span v-for="tag in tags(project)" :key="tag" class="tag">{{ tag }}</span>
            </span>
          </span>
        </RouterLink>
      </li>
    </ul>
  </section>
</template>

<script setup>
import { reactive } from 'vue'
import { morphCover } from '../router/viewTransition.js'
import { mediaUrl } from '../utils/media.js'
import { isPlainClick } from '../utils/preview.js'
import AppIcon from './ui/AppIcon.vue'

const MAX_TAGS = 3

defineProps({
  projects: { type: Array, required: true }
})

const broken = reactive(new Set())

function flyCover(event) {
  if (isPlainClick(event)) morphCover(event.currentTarget.querySelector('.frame img'))
}

function initial(title) {
  return [...String(title || '').trim()][0]?.toUpperCase() || '·'
}

function meta(project) {
  return [project.role, project.period].filter(Boolean).join(' · ')
}

function tags(project) {
  return (project.tech_stack || []).slice(0, MAX_TAGS)
}

</script>

<style scoped>
.section-head {
  margin-bottom: var(--sp-5);
}
.projects {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--sp-5);
  margin: 0;
  padding: 0;
  list-style: none;
}
.projects.count-2 {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.projects.count-1 {
  grid-template-columns: minmax(0, 1fr);
}
/* 悬停时才出现的底面向外扩一圈，静止时内容仍与标题对齐。 */
.project {
  --bleed: 12px;
  position: relative;
  display: flex;
  flex-direction: column;
  height: calc(100% + var(--bleed) * 2);
  margin: calc(-1 * var(--bleed));
  padding: var(--bleed);
  border-radius: var(--r-lg);
  color: inherit;
  text-decoration: none;
  transition: background var(--dur-2) ease;
}
.project:hover {
  background: rgba(255, 255, 255, 0.05);
}
/* 光斑会照亮底色，元信息跟着提亮才看得清。 */
.project:hover .meta {
  color: var(--text-2);
}
.project-cover {
  display: block;
  flex: none;
  aspect-ratio: 16 / 10;
}
.count-1 .project {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: var(--sp-5);
  align-items: center;
}
.project-text {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--sp-1);
  margin-top: var(--sp-3);
}
.project-text strong {
  font-size: 16px;
}
.project-summary {
  color: var(--text-2);
  font-size: 14px;
  line-height: 1.65;
}
.project-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  /* 简介行数不同时，标签仍在同一条线上。 */
  margin-top: auto;
  padding-top: var(--sp-1);
}
@media (max-width: 760px) {
  .projects,
  .projects.count-2 {
    grid-template-columns: minmax(0, 1fr);
  }
  .project,
  .count-1 .project {
    display: grid;
    --bleed: 8px;
    grid-template-columns: 120px minmax(0, 1fr);
    gap: var(--sp-4);
    align-items: start;
  }
  .project-cover {
    aspect-ratio: 1;
  }
  .project-text {
    margin-top: 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  .project {
    transition: none;
  }
}
</style>
