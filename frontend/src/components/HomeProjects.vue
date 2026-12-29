<template>
  <section class="home-projects liquid-glass" aria-labelledby="home-projects-title">
    <header class="projects-head">
      <h2 id="home-projects-title">精选项目</h2>
      <RouterLink class="projects-more" :to="{ name: 'projects' }">
        全部项目
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
      </RouterLink>
    </header>

    <ul class="projects-row">
      <li v-for="(project, index) in projects" :key="project.id" v-reveal="index">
        <RouterLink
          v-tilt="10"
          class="project-item"
          :to="{ name: 'project-detail', params: { slug: project.slug } }"
          @click="flyCover"
        >
          <span class="project-cover" aria-hidden="true">
            <img
              v-if="project.cover_url && !broken.has(project.id)"
              :src="mediaUrl(project.cover_url, 320)"
              alt=""
              loading="lazy"
              decoding="async"
              @error="broken.add(project.id)"
            />
            <template v-else>{{ initial(project.title) }}</template>
          </span>
          <span class="project-text">
            <strong>{{ project.title }}</strong>
            <span v-if="meta(project)" class="project-meta">{{ meta(project) }}</span>
            <span v-if="project.summary" class="project-summary">
              {{ project.summary }}
            </span>
            <span v-if="tags(project).length" class="project-tags">
              <span v-for="tag in tags(project)" :key="tag">{{ tag }}</span>
            </span>
            <span v-if="marks(project)" class="project-marks">{{ marks(project) }}</span>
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

const MAX_TAGS = 4

defineProps({
  projects: { type: Array, required: true }
})

const broken = reactive(new Set())

function flyCover(event) {
  if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
  morphCover(event.currentTarget.querySelector('.project-cover img'))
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

function marks(project) {
  return [project.demo_url && '在线访问', project.repo_url && '代码']
    .filter(Boolean)
    .join(' · ')
}
</script>

<style scoped>
.home-projects {
  padding: 20px 22px 22px;
  border-radius: 28px;
  color: var(--glass-text);
}
.projects-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}
.projects-head h2 {
  margin: 0;
  font-size: 18px;
  line-height: 1.4;
}
.projects-more {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  border: 1px solid rgba(255, 255, 255, 0.6);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.4);
  color: var(--glass-link);
  font-size: 13px;
  font-weight: var(--font-weight-ui);
  text-decoration: none;
  transition: background 0.2s ease;
}
.projects-more svg {
  width: 14px;
  height: 14px;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 2.2;
  transition: transform 0.35s var(--ease-spring);
}
.projects-more:hover {
  background: #fff;
}
.projects-more:hover svg {
  transform: translateX(4px);
}
.projects-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.projects-row li {
  min-width: 0;
}
.project-item {
  display: flex;
  height: 100%;
  gap: 14px;
  padding: 14px;
  border: 1px solid rgba(255, 255, 255, 0.7);
  border-radius: 18px;
  background:
    radial-gradient(
      240px circle at var(--glare-x, 50%) var(--glare-y, 50%),
      rgba(255, 255, 255, calc(0.7 * var(--glare-o, 0))),
      transparent
    ),
    rgba(255, 255, 255, 0.34);
  color: inherit;
  text-decoration: none;
  transform: perspective(900px) rotateX(var(--rotate-x, 0deg))
    rotateY(var(--rotate-y, 0deg)) translateY(var(--lift, 0));
  transition:
    transform 0.35s var(--ease-out),
    --glare-o 0.4s ease,
    border-color 0.3s ease,
    box-shadow 0.3s ease;
}
.project-item:hover {
  --lift: -4px;
  border-color: #fff;
  box-shadow: 0 18px 34px rgba(18, 38, 63, 0.2);
}
.project-item:focus-visible,
.projects-more:focus-visible {
  outline: 2px solid var(--glass-link);
  outline-offset: 2px;
}
.project-cover {
  display: grid;
  width: 80px;
  height: 80px;
  flex: none;
  place-items: center;
  overflow: hidden;
  border-radius: 14px;
  background: linear-gradient(135deg, #2563eb, #7c3aed);
  color: #fff;
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 600;
}
.project-cover img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.7s var(--ease-out);
}
.project-item:hover .project-cover img {
  transform: scale(1.12);
}
.project-text {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}
.project-text strong {
  overflow: hidden;
  font-size: 16px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.project-meta,
.project-marks {
  color: var(--glass-muted);
  font-size: 12px;
  line-height: 1.5;
}
.project-meta {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.project-marks {
  margin-top: auto;
}
.project-summary {
  display: -webkit-box;
  overflow: hidden;
  color: var(--glass-muted);
  font-size: 13px;
  line-height: 1.6;
  overflow-wrap: anywhere;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.project-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 2px;
}
.project-tags span {
  max-width: 100%;
  padding: 1px 8px;
  overflow: hidden;
  border-radius: 999px;
  background: rgba(37, 99, 235, 0.12);
  color: #1e3a8a;
  font-size: 11px;
  line-height: 1.7;
  text-overflow: ellipsis;
  white-space: nowrap;
}
@media (max-width: 700px) {
  .home-projects {
    padding: 14px;
  }
  .projects-row {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (prefers-reduced-motion: reduce) {
  .project-item {
    transform: none;
    transition: none;
  }
  .project-cover img,
  .projects-more,
  .projects-more svg {
    transition: none;
  }
}
</style>
