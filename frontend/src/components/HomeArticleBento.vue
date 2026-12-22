<template>
  <div class="article-bento" aria-label="最新文章">
    <div class="bento-track">
      <div
        v-for="(page, pageIndex) in pages"
        :key="pageIndex"
        class="bento-page"
      >
        <RouterLink
          v-for="(post, index) in page"
          :key="post.id"
          class="bento-card"
          :class="[
            index === 0 ? 'featured' : '',
            index === 1 ? 'secondary' : '',
            index === 2 ? 'mini' : '',
            `tone-${(pageIndex * 3 + index) % 4}`
          ]"
          :to="{ name: 'post-detail', params: { slug: post.slug } }"
          @pointermove="handleTilt"
          @pointerleave="resetTilt"
          @pointercancel="resetTilt"
        >
          <template v-if="post.cover_url && !broken.has(post.id)">
            <img
              class="bento-cover"
              :src="mediaUrl(post.cover_url, index === 0 ? 1000 : 600)"
              alt=""
              decoding="async"
              @error="markBroken(post.id)"
            />
          </template>
          <div class="bento-mask" aria-hidden="true"></div>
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
  </div>
</template>

<script setup>
import { computed, reactive } from 'vue'
import { formatDate } from '../utils/date.js'
import { mediaUrl } from '../utils/media.js'

const props = defineProps({
  articles: { type: Array, default: () => [] }
})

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

function handleTilt(event) {
  if (event.pointerType === 'touch') return
  const card = event.currentTarget
  const rect = card.getBoundingClientRect()
  const x = (event.clientX - rect.left) / rect.width - 0.5
  const y = (event.clientY - rect.top) / rect.height - 0.5
  card.style.setProperty('--rotate-y', `${(x * 26).toFixed(2)}deg`)
  card.style.setProperty('--rotate-x', `${(-y * 26).toFixed(2)}deg`)
  card.style.setProperty('--glare-x', `${((x + 0.5) * 100).toFixed(1)}%`)
  card.style.setProperty('--glare-y', `${((y + 0.5) * 100).toFixed(1)}%`)
}

function resetTilt(event) {
  const card = event.currentTarget
  card.style.setProperty('--rotate-y', '0deg')
  card.style.setProperty('--rotate-x', '0deg')
}
</script>

<style scoped>
.article-bento {
  position: absolute;
  inset: 0;
  min-width: 0;
  overflow-x: auto;
  overflow-y: hidden;
  overscroll-behavior-x: contain;
  scroll-snap-type: x mandatory;
  scrollbar-width: thin;
  scrollbar-color: rgba(255, 255, 255, 0.55) rgba(255, 255, 255, 0.12);
}
.article-bento::-webkit-scrollbar {
  height: 6px;
}
.article-bento::-webkit-scrollbar-track {
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.12);
}
.article-bento::-webkit-scrollbar-thumb {
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.55);
}
.bento-track {
  display: flex;
  height: 100%;
  gap: 16px;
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
  transition: transform 0.16s ease, box-shadow 0.2s ease, border-color 0.2s ease;
  will-change: transform;
}
.bento-card:hover {
  --lift: -4px;
  border-color: rgba(255, 255, 255, 0.85);
  box-shadow: 0 24px 46px rgba(4, 12, 28, 0.34);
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
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease;
}
.bento-card:hover::after {
  opacity: 1;
}
.bento-card.featured {
  grid-column: span 2;
  border-radius: 24px;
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
    height: 340px;
  }
}
</style>
