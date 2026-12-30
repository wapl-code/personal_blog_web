<template>
  <div v-fluid="'.row'" class="articles has-fluid">
    <RouterLink
      v-tilt="5"
      class="lead zoom-parent"
      :to="{ name: 'post-detail', params: { slug: lead.slug } }"
      @click="flyCover"
    >
      <span class="frame is-zoom lead-cover">
        <img
          v-if="lead.cover_url && !broken.has(lead.id)"
          alt=""
          decoding="async"
          v-bind="mediaImage(lead.cover_url, { desktop: 480, phone: 90 })"
          @error="broken.add(lead.id)"
        />
        <span v-else class="frame-fallback" aria-hidden="true">{{ initial(lead.title) }}</span>
      </span>
      <span class="lead-text tilt-layer">
        <h3 class="clamp-2">{{ lead.title }}</h3>
        <p v-if="lead.summary" class="lead-summary clamp-2">{{ lead.summary }}</p>
        <span class="meta">
          <time :datetime="lead.published_at">{{ formatDate(lead.published_at) }}</time>
          <span v-if="lead.reading_minutes">{{ lead.reading_minutes }} 分钟</span>
        </span>
      </span>
    </RouterLink>

    <ul v-if="rest.length" class="rows">
      <li v-for="post in rest" :key="post.id">
        <RouterLink
          class="row zoom-parent"
          :to="{ name: 'post-detail', params: { slug: post.slug } }"
          @click="flyCover"
        >
          <span class="row-text">
            <strong class="clamp-2">{{ post.title }}</strong>
            <span class="meta">
              <time :datetime="post.published_at">{{ formatDate(post.published_at) }}</time>
              <span v-if="post.reading_minutes">{{ post.reading_minutes }} 分钟</span>
            </span>
          </span>
          <span v-if="post.cover_url && !broken.has(post.id)" class="frame is-zoom row-cover">
            <img
              :src="mediaUrl(post.cover_url, 320)"
              alt=""
              loading="lazy"
              decoding="async"
              @error="broken.add(post.id)"
            />
          </span>
        </RouterLink>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { computed, reactive } from 'vue'
import { morphCover } from '../router/viewTransition.js'
import { formatDate } from '../utils/date.js'
import { mediaImage, mediaUrl } from '../utils/media.js'
import { isPlainClick } from '../utils/preview.js'

const props = defineProps({
  articles: { type: Array, required: true }
})

const broken = reactive(new Set())
const lead = computed(() => props.articles[0])
const rest = computed(() => props.articles.slice(1))

function initial(title) {
  return [...String(title || '').trim()][0]?.toUpperCase() || '·'
}

// 封面飞到详情页；用新标签页打开时当前页面不动，不需要。
function flyCover(event) {
  if (isPlainClick(event)) morphCover(event.currentTarget.querySelector('.frame img'))
}
</script>

<style scoped>
.articles {
  /* 悬停时才出现的底面向外扩这么多，静止时内容仍与标题对齐。 */
  --bleed: 12px;
}
.lead {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
  gap: var(--sp-5);
  align-items: center;
  margin: calc(-1 * var(--bleed));
  padding: var(--bleed);
  border-radius: var(--r-lg);
  color: inherit;
  text-decoration: none;
  transition: background var(--dur-2) ease;
}
.lead-cover {
  display: block;
  aspect-ratio: 16 / 10;
}
.lead h3 {
  font-size: var(--fs-lg);
}
.lead-summary {
  margin-top: var(--sp-2);
  color: var(--text-2);
}
.lead .meta {
  margin-top: var(--sp-2);
}
.rows {
  margin: var(--sp-5) 0 0;
  padding: 0;
  list-style: none;
}
.rows li {
  border-top: 1px solid var(--line);
}
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-4);
  min-height: 72px;
  margin: var(--sp-1) calc(-1 * var(--bleed));
  padding: var(--sp-2) var(--bleed);
  border-radius: var(--r-md);
  color: inherit;
  text-decoration: none;
  transition: background var(--dur-2) ease;
}
.lead:hover {
  background: rgba(255, 255, 255, 0.05);
}
/* 光斑会照亮底色，元信息跟着提亮才看得清。 */
.lead:hover .meta,
.row:hover .meta {
  color: var(--text-2);
}
.row:active {
  background: rgba(255, 255, 255, 0.09);
}
.row-text {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  min-width: 0;
}
.row strong {
  font-size: 16px;
  line-height: 1.5;
}
.row-cover {
  flex: none;
  width: 84px;
  height: 56px;
  transition: transform var(--dur-3) var(--ease), box-shadow var(--dur-3) var(--ease);
}
.row:hover .row-cover {
  box-shadow: 0 8px 20px rgba(6, 10, 26, 0.45);
  transform: translateX(-6px) scale(1.08);
}
@media (max-width: 600px) {
  .articles {
    --bleed: 8px;
  }
  .lead {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-3);
  }
}
@media (prefers-reduced-motion: reduce) {
  .lead,
  .row,
  .row-cover {
    transition: none;
  }
  .row:hover .row-cover {
    transform: none;
  }
}
</style>
