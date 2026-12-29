<template>
  <div class="article-bento" role="region" aria-label="最新文章">
    <div ref="scroller" class="bento-track" @scroll.passive="updateActivePage">
      <div
        v-for="(page, pageIndex) in pages"
        :key="pageIndex"
        class="bento-page"
      >
        <RouterLink
          v-for="(post, index) in page"
          :key="post.id"
          v-tilt="26"
          v-reveal="index + 1"
          class="bento-card"
          :class="[
            index === 0 ? 'featured' : '',
            index === 1 ? 'secondary' : '',
            index === 2 ? 'mini' : '',
            `tone-${(pageIndex * 3 + index) % 4}`
          ]"
          :to="{ name: 'post-detail', params: { slug: post.slug } }"
          @click="flyCover"
        >
          <template v-if="post.cover_url && !broken.has(post.id)">
            <img
              class="bento-cover"
              :src="mediaUrl(post.cover_url, index === 0 ? 1000 : 600)"
              alt=""
              :loading="pageIndex === 0 ? 'eager' : 'lazy'"
              decoding="async"
              @error="markBroken(post.id)"
            />
          </template>
          <div class="bento-mask" aria-hidden="true"></div>
          <span class="bento-arrow" aria-hidden="true">
            <svg viewBox="0 0 24 24"><path d="M7 17L17 7M9 7h8v8" /></svg>
          </span>
          <div class="bento-content">
            <h3>{{ post.title }}</h3>
            <p v-if="index < 2 && post.summary" class="bento-summary">
              {{ post.summary }}
            </p>
            <time class="bento-date" :datetime="post.published_at">
              {{ formatDate(post.published_at) }}
            </time>
          </div>
        </RouterLink>
      </div>
    </div>

    <div v-if="pages.length > 1" class="bento-pager">
      <button
        type="button"
        class="pager-arrow"
        aria-label="上一组文章"
        :disabled="activePage === 0"
        @click="goToPage(activePage - 1)"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>
      </button>
      <button
        v-for="(_, index) in pages"
        :key="index"
        type="button"
        class="pager-dot"
        :class="{ active: index === activePage }"
        :aria-label="`第 ${index + 1} 组文章`"
        :aria-current="index === activePage ? 'true' : undefined"
        @click="goToPage(index)"
      ></button>
      <button
        type="button"
        class="pager-arrow"
        aria-label="下一组文章"
        :disabled="activePage === pages.length - 1"
        @click="goToPage(activePage + 1)"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg>
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { prefersReducedMotion } from '../directives/tilt.js'
import { morphCover } from '../router/viewTransition.js'
import { formatDate } from '../utils/date.js'
import { mediaUrl } from '../utils/media.js'

const props = defineProps({
  articles: { type: Array, default: () => [] }
})

const scroller = ref(null)
const activePage = ref(0)
const broken = reactive(new Set())
const pages = computed(() => {
  const result = []
  for (let index = 0; index < props.articles.length; index += 3) {
    result.push(props.articles.slice(index, index + 3))
  }
  return result
})

function markBroken(postId) {
  broken.add(postId)
}

function pageOffset(index) {
  const pageElements = scroller.value.children
  return pageElements[index].offsetLeft - pageElements[0].offsetLeft
}

function updateActivePage() {
  const { scrollLeft, children } = scroller.value
  let nearest = 0
  for (let index = 1; index < children.length; index += 1) {
    const isCloser =
      Math.abs(pageOffset(index) - scrollLeft) <
      Math.abs(pageOffset(nearest) - scrollLeft)
    if (isCloser) nearest = index
  }
  activePage.value = nearest
}

function goToPage(index) {
  if (index < 0 || index >= pages.value.length) return
  scroller.value.scrollTo({
    left: pageOffset(index),
    behavior: prefersReducedMotion() ? 'auto' : 'smooth'
  })
}

// 封面飞到详情页；用新标签页打开时当前页面不动，不需要。
function flyCover(event) {
  if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
  morphCover(event.currentTarget.querySelector('.bento-cover'))
}
</script>

<style scoped>
.article-bento {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
/* 四周留出 10px 再用负边距抵消，卡片悬停抬起和倾斜时不会被滚动容器切掉。 */
.bento-track {
  --bleed: 10px;
  display: flex;
  flex: 1;
  gap: calc(var(--bleed) * 2);
  min-height: 0;
  margin: calc(var(--bleed) * -1);
  padding: var(--bleed);
  overflow-x: auto;
  overflow-y: hidden;
  overscroll-behavior-x: contain;
  scroll-padding: var(--bleed);
  scroll-snap-type: x mandatory;
  scrollbar-width: none;
}
.bento-track::-webkit-scrollbar {
  display: none;
}
.bento-pager {
  position: relative;
  z-index: 1;
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  height: 28px;
  margin-top: 6px;
  margin-bottom: -4px;
}
.pager-arrow,
.pager-dot {
  display: grid;
  height: 28px;
  padding: 0;
  place-items: center;
  border: none;
  border-radius: 999px;
  background: transparent;
  color: #fff;
  cursor: pointer;
}
.pager-arrow {
  width: 36px;
  transition: opacity 0.2s ease, transform 0.35s var(--ease-spring);
}
.pager-arrow:hover:not(:disabled) {
  transform: scale(1.2);
}
.pager-arrow:disabled {
  cursor: default;
  opacity: 0.35;
}
.pager-arrow svg,
.bento-arrow svg {
  width: 16px;
  height: 16px;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 2.2;
}
.pager-arrow svg {
  filter: drop-shadow(0 1px 3px rgba(4, 12, 28, 0.7));
}
.pager-dot {
  width: 24px;
}
.pager-dot::before {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.62);
  box-shadow: 0 1px 4px rgba(4, 12, 28, 0.5);
  content: '';
  transition: width 0.45s var(--ease-out), background 0.25s ease;
}
.pager-dot.active {
  width: 36px;
}
.pager-dot:hover::before,
.pager-dot.active::before {
  background: #fff;
}
.pager-dot.active::before {
  width: 26px;
}
.pager-arrow:focus-visible,
.pager-dot:focus-visible {
  outline: 2px solid #a6dfff;
  outline-offset: -2px;
}
.bento-page {
  flex: 0 0 100%;
  width: 100%;
  height: 100%;
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: 16px;
  scroll-snap-align: start;
}
.bento-card {
  position: relative;
  display: block;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  isolation: isolate;
  border: 1px solid rgba(255, 255, 255, 0.65);
  border-radius: 20px;
  box-shadow: 0 14px 34px rgba(18, 38, 63, 0.15);
  color: #fff;
  text-decoration: none;
  background: linear-gradient(160deg, rgba(56, 189, 248, 0.85), rgba(37, 99, 235, 0.55) 55%, rgba(250, 204, 21, 0.5));
  transform: perspective(900px) rotateX(var(--rotate-x, 0deg))
    rotateY(var(--rotate-y, 0deg)) translateY(var(--lift, 0px));
  transition:
    transform 0.35s var(--ease-out),
    --glare-o 0.4s ease,
    box-shadow 0.3s ease,
    border-color 0.3s ease;
  will-change: transform;
}
.bento-card:hover {
  --lift: -4px;
  border-color: rgba(255, 255, 255, 0.85);
  box-shadow: 0 24px 46px rgba(4, 12, 28, 0.34);
}
.bento-card:focus-visible {
  outline: 3px solid #fff;
  outline-offset: -5px;
}
@media (prefers-reduced-motion: reduce) {
  .bento-card,
  .bento-card:hover {
    transform: none;
    transition: none;
  }
  .bento-card .bento-cover,
  .bento-card .bento-arrow,
  .pager-arrow,
  .pager-dot::before {
    transition: none;
  }
}
.bento-card::after {
  position: absolute;
  inset: 0;
  z-index: 4;
  background: radial-gradient(
    circle at var(--glare-x, 50%) var(--glare-y, 50%),
    rgba(255, 255, 255, 0.3),
    rgba(255, 255, 255, 0) 46%
  );
  content: '';
  opacity: var(--glare-o, 0);
  pointer-events: none;
}
.bento-arrow {
  position: absolute;
  top: 16px;
  right: 16px;
  z-index: 3;
  display: grid;
  width: 36px;
  height: 36px;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 50%;
  background: rgba(8, 18, 38, 0.36);
  opacity: 0;
  transform: translate(-10px, 10px);
  transition: opacity 0.3s ease, transform 0.5s var(--ease-out);
}
.bento-card:hover .bento-arrow,
.bento-card:focus-visible .bento-arrow {
  opacity: 1;
  transform: none;
}
.bento-card.featured {
  grid-column: span 2;
  border-radius: 28px;
}
.bento-card.tone-1 {
  background: linear-gradient(135deg, rgba(147, 51, 234, 0.55), rgba(56, 189, 248, 0.65));
}
.bento-card.tone-2 {
  background: linear-gradient(135deg, rgba(225, 29, 72, 0.5), rgba(250, 204, 21, 0.55));
}
.bento-card.tone-3 {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.55), rgba(56, 189, 248, 0.6));
}
.bento-cover {
  position: absolute;
  inset: 0;
  z-index: 1;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center;
  transition: transform 0.9s var(--ease-out);
}
.bento-card:hover .bento-cover {
  transform: scale(1.07);
}
.bento-mask {
  position: absolute;
  inset: 0;
  z-index: 2;
  background: linear-gradient(180deg, transparent 28%, rgba(4, 10, 24, 0.84));
}
.bento-content {
  position: absolute;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 3;
  padding: 15px;
}
.bento-card.featured .bento-content {
  padding: 24px;
}
.bento-card.secondary {
  border-radius: 22px;
}
.bento-card.secondary .bento-content {
  padding: 18px;
}
.bento-card.mini {
  border-radius: 22px;
}
.bento-card.mini .bento-content {
  padding: 16px;
}
.bento-content h3 {
  display: -webkit-box;
  margin: 0 0 5px;
  overflow: hidden;
  font-size: 18px;
  line-height: 1.35;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.45);
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.bento-card.featured h3 {
  margin-bottom: 10px;
  font-size: 20px;
  -webkit-line-clamp: 3;
}
.bento-card.secondary h3 {
  font-size: 19px;
}
.bento-card.mini h3 {
  font-size: 18px;
}
.bento-summary {
  display: -webkit-box;
  margin: 0 0 14px;
  overflow: hidden;
  font-size: 13px;
  line-height: 1.6;
  opacity: 0.88;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.bento-date {
  font-size: 11px;
  opacity: 0.82;
}
.bento-card.featured .bento-date {
  font-size: 12px;
}
@media (max-width: 1150px) {
  .article-bento {
    position: relative;
    inset: auto;
    height: 100%;
  }
}
@media (max-width: 700px) {
  .bento-page {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-template-rows: 1.3fr 1fr;
  }
  .bento-card.featured {
    grid-column: 1 / -1;
  }
  .bento-card.secondary .bento-summary {
    display: none;
  }
  .bento-card.featured .bento-content {
    padding: 18px;
  }
  .bento-card.featured h3 {
    font-size: 20px;
    -webkit-line-clamp: 2;
  }
  .bento-card.secondary h3,
  .bento-card.mini h3 {
    font-size: 18px;
  }
}
</style>
