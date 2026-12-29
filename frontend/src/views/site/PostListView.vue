<template>
  <section ref="scroller" class="posts-page">
    <div class="posts-inner">
      <div class="posts-top">
        <header class="posts-header">
          <p class="posts-kicker">WAPL · ORBIT LOG</p>
          <h1>文章</h1>
          <p class="posts-lead">把一些想法、过程和记录留在这里。</p>
        </header>

        <PostFilters
          :q="filters.q"
          :tag="filters.tag"
          :tags="tags"
          @search="setFilters({ q: $event }, { replace: true })"
          @tag="setFilters({ tag: $event })"
        />
      </div>

      <p v-if="filtered" class="posts-result" role="status">{{ resultText }}</p>

      <LoadError v-if="error" :message="error" @retry="reload()" />
      <div v-else-if="loading && !loaded" class="card-grid">
        <p class="visually-hidden" role="status">正在读取文章……</p>
        <div
          v-for="(span, index) in skeletonSpans"
          :key="index"
          class="post-skeleton shimmer"
          :class="span"
          aria-hidden="true"
        ></div>
      </div>
      <div
        v-else-if="loaded && !posts.length && filtered"
        v-tilt="0"
        class="posts-empty liquid-glass"
      >
        <h2>没有找到相关文章</h2>
        <p>换个关键词，或者看看全部文章。</p>
        <button type="button" @click="setFilters({ q: '', tag: '' })">清除筛选</button>
      </div>
      <div v-else-if="loaded && !posts.length" v-tilt="0" class="posts-empty liquid-glass">
        <h2>还没有文章</h2>
        <p>后台发布第一篇文章之后，这里就会出现内容。</p>
      </div>

      <div
        v-else-if="loaded"
        class="card-grid"
        :class="{ 'is-refreshing': loading }"
        :aria-busy="loading"
      >
        <div
          v-for="(post, index) in posts"
          :key="post.id"
          v-reveal="index < 4 ? index : index % 3"
          class="post-card-shell"
          :class="spans[index]"
        >
          <RouterLink
            v-tilt="18"
            class="post-card"
            :to="{ name: 'post-detail', params: { slug: post.slug } }"
            @click="openPost($event, post)"
          >
            <img
              v-if="post.cover_url && !brokenCovers.has(post.id)"
              class="post-card-cover"
              :src="mediaUrl(post.cover_url, featured && index === 0 ? 1600 : 800)"
              alt=""
              :loading="index < 4 ? 'eager' : 'lazy'"
              decoding="async"
              @error="markCoverBroken(post.id)"
            />
            <div v-else class="post-card-cover post-card-cover-fallback"></div>
            <div class="post-card-overlay" aria-hidden="true"></div>
            <span class="post-card-go" aria-hidden="true">
              <svg viewBox="0 0 24 24"><path d="M7 17 17 7M9 7h8v8" /></svg>
            </span>

            <div class="post-card-content">
              <span v-if="featured && index === 0" class="post-card-latest">最新</span>
              <h2>{{ post.title }}</h2>
              <p v-if="post.summary" class="post-card-summary">
                {{ post.summary }}
              </p>
              <div class="post-card-meta">
                <time :datetime="post.published_at">
                  {{ formatDate(post.published_at) }}
                </time>
                <span v-if="post.reading_minutes">约 {{ post.reading_minutes }} 分钟</span>
                <span v-if="post.tags.length" class="post-card-tags">
                  <span
                    v-for="tag in post.tags.slice(0, 2)"
                    :key="tag"
                    class="post-card-tag"
                  >
                    {{ tag }}
                  </span>
                </span>
              </div>
            </div>
          </RouterLink>
        </div>
      </div>

      <ListPager
        v-if="loaded && !error"
        :page="page"
        :total-pages="totalPages"
        :disabled="loading"
        label="文章分页"
        @change="goToPage"
      />
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { listPosts, listTags } from '../../api/posts.js'
import ListPager from '../../components/ListPager.vue'
import LoadError from '../../components/LoadError.vue'
import PostFilters from '../../components/PostFilters.vue'
import { usePagedList } from '../../composables/usePagedList.js'
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { morphCover } from '../../router/viewTransition.js'
import { cardSpans } from '../../utils/cardGrid.js'
import { formatDate } from '../../utils/date.js'
import { mediaUrl } from '../../utils/media.js'
import { isPlainClick, rememberPreview } from '../../utils/preview.js'
import '../../styles/card-grid.css'

// 首页第一篇放大显示，文章太少时不放大。
const MIN_FEATURED = 4

const scroller = ref(null)
const tags = ref([])
const brokenCovers = reactive(new Set())

const {
  items: posts,
  total,
  page,
  totalPages,
  filters,
  loading,
  loaded,
  error,
  reload,
  goToPage,
  setFilters
} = usePagedList(
  // 手工改写的超长条件截断到接口允许的长度。
  ({ q, tag, ...paging }) =>
    listPosts({ ...paging, q: q.slice(0, 100), tag: tag.slice(0, 50) }),
  { fallbackError: '文章加载失败，请稍后再试', filterKeys: ['q', 'tag'] }
)
const { restore } = useScrollMemory(scroller)

const filtered = computed(() => Boolean(filters.value.q || filters.value.tag))
const resultText = computed(() =>
  loading.value || error.value || !loaded.value ? '' : `找到 ${total.value} 篇文章`
)

// 版式跟着列表数据一起变化；翻页请求期间保持原样，避免旧卡片先跳动一次。
const featured = ref(false)
const spans = computed(() => cardSpans(posts.value.length, { featured: featured.value }))
const skeletonSpans = cardSpans(filtered.value || page.value > 1 ? 6 : 7, {
  featured: !filtered.value && page.value === 1
})
watch(
  posts,
  (items) => {
    featured.value =
      !filtered.value && page.value === 1 && items.length >= MIN_FEATURED
  },
  { flush: 'sync' }
)

function markCoverBroken(postId) {
  brokenCovers.add(postId)
}

function openPost(event, post) {
  if (!isPlainClick(event)) return
  rememberPreview('post', post)
  morphCover(event.currentTarget.querySelector('img.post-card-cover'))
}

async function loadTags() {
  try {
    tags.value = (await listTags()).items
  } catch {
    // 标签只是辅助筛选，读取失败时不显示即可。
  }
}

watch(loading, (busy) => {
  if (!busy && !error.value) restore()
})
onMounted(loadTags)
</script>

<style scoped>
.posts-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.posts-inner {
  display: flex;
  flex-direction: column;
  gap: 24px;
  width: 100%;
  max-width: 1180px;
  margin: 0 auto;
}
.posts-top {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.posts-header {
  color: #fff;
  text-shadow: 0 2px 18px rgba(4, 12, 32, 0.45);
}
.posts-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.78);
  font-size: 11px;
  letter-spacing: 3px;
}
.posts-header h1 {
  margin: 0 0 10px;
  font-size: 38px;
  line-height: 1.25;
}
.posts-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.88);
  font-size: 14px;
  line-height: 1.7;
}
/* 宽屏时搜索框和标题同一行，标签单独一行。 */
@media (min-width: 901px) {
  .posts-top {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 400px);
    align-items: end;
  }
  .posts-top .post-filters {
    display: contents;
  }
  .posts-top :deep(.post-search) {
    justify-self: end;
  }
  .posts-top :deep(.post-tag-filter) {
    grid-column: 1 / -1;
  }
}
.posts-result {
  min-height: 1.7em;
  margin: -8px 0;
  color: rgba(255, 255, 255, 0.9);
  font-size: 13px;
}
.posts-empty {
  padding: 40px 36px;
  border-radius: 24px;
  color: var(--glass-text);
  font-size: 14px;
  line-height: 1.7;
}
.posts-empty h2 {
  margin: 0 0 8px;
  font-size: 24px;
}
.posts-empty p {
  margin: 0;
  color: var(--glass-muted);
}
.posts-empty button {
  min-height: 42px;
  margin-top: 18px;
  padding: 8px 20px;
  border: 1px solid rgba(255, 255, 255, 0.9);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.8);
  color: #1d4ed8;
  font: inherit;
  cursor: pointer;
  transition: background var(--dur-fast) ease, transform 0.4s var(--ease-spring);
}
.posts-empty button:hover {
  background: #fff;
  transform: translateY(-2px);
}
.posts-empty button:focus-visible {
  outline: 2px solid var(--glass-link);
  outline-offset: 3px;
}
.post-card-shell {
  perspective: 1000px;
}
.post-card,
.post-skeleton {
  aspect-ratio: 4 / 3;
  border-radius: 24px;
}
.span-half > .post-card,
.post-skeleton.span-half {
  aspect-ratio: 16 / 9;
}
.span-full > .post-card,
.post-skeleton.span-full {
  aspect-ratio: 5 / 2;
}
.post-card {
  position: relative;
  display: block;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.24);
  background: #17263c;
  box-shadow: 0 16px 38px rgba(4, 12, 28, 0.32);
  color: #fff;
  text-decoration: none;
  transform: rotateX(var(--rotate-x, 0deg)) rotateY(var(--rotate-y, 0deg))
    translateY(var(--lift, 0px));
  transition:
    transform 0.4s var(--ease-out),
    --glare-o 0.4s ease,
    box-shadow 0.4s ease,
    border-color 0.4s ease;
  will-change: transform;
}
.post-card:is(:hover, :focus-visible) {
  --lift: -6px;
  border-color: rgba(255, 255, 255, 0.5);
  box-shadow:
    0 30px 60px rgba(2, 10, 28, 0.5),
    0 0 44px rgba(129, 140, 248, 0.26);
}
.post-card:focus-visible {
  outline: 3px solid #7dd3fc;
  outline-offset: 3px;
}
/* 跟随鼠标的高光。 */
.post-card::after {
  position: absolute;
  inset: 0;
  z-index: 4;
  background: radial-gradient(
    420px circle at var(--glare-x, 50%) var(--glare-y, 50%),
    rgba(255, 255, 255, 0.3),
    rgba(186, 230, 253, 0.1) 45%,
    transparent 70%
  );
  content: '';
  opacity: var(--glare-o, 0);
  pointer-events: none;
}
.post-skeleton {
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: rgba(160, 184, 220, 0.2);
}
.post-card-cover {
  position: absolute;
  inset: 0;
  z-index: 1;
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.9s var(--ease-out);
}
.post-card:is(:hover, :focus-visible) .post-card-cover {
  transform: scale(1.07);
}
.post-card-cover-fallback {
  background:
    radial-gradient(circle at 20% 20%, rgba(125, 211, 252, 0.55), transparent 42%),
    radial-gradient(circle at 80% 25%, rgba(196, 181, 253, 0.45), transparent 45%),
    linear-gradient(135deg, #1e3a5f, #111827);
}
.post-card-overlay {
  position: absolute;
  inset: 0;
  z-index: 2;
  background: linear-gradient(
    180deg,
    rgba(2, 6, 23, 0) 0%,
    rgba(2, 6, 23, 0.14) 38%,
    rgba(2, 6, 23, 0.84) 100%
  );
}
.post-card-go {
  position: absolute;
  top: 16px;
  right: 16px;
  z-index: 3;
  display: grid;
  width: 38px;
  height: 38px;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 50%;
  background: rgba(10, 24, 48, 0.34);
  opacity: 0;
  transform: translate(-10px, 10px) scale(0.8);
  transition: opacity 0.3s ease, transform 0.45s var(--ease-spring);
}
.post-card-go svg {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: #fff;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 2;
}
.post-card:is(:hover, :focus-visible) .post-card-go {
  opacity: 1;
  transform: none;
}
.post-card-content {
  position: absolute;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 3;
  padding: 20px 22px;
  transition: transform 0.45s var(--ease-out);
}
.post-card:is(:hover, :focus-visible) .post-card-content {
  transform: translateY(-5px);
}
.post-card-content h2 {
  display: -webkit-box;
  margin: 0 0 8px;
  overflow: hidden;
  color: #fff;
  font-size: 20px;
  font-weight: 600;
  line-height: 1.38;
  text-shadow: 0 2px 12px rgba(0, 0, 0, 0.6);
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.post-card-summary {
  display: -webkit-box;
  margin: 0 0 12px;
  overflow: hidden;
  color: rgba(236, 242, 250, 0.88);
  font-size: var(--body-font-size);
  line-height: 1.6;
  text-shadow: 0 1px 8px rgba(0, 0, 0, 0.55);
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.post-card-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  color: rgba(236, 242, 250, 0.88);
  font-size: 12px;
}
.post-card-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.post-card-tag {
  padding: 2px 9px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.14);
  color: #fff;
}
.post-card-latest {
  display: inline-block;
  margin-bottom: 12px;
  padding: 3px 12px;
  border-radius: 999px;
  background: linear-gradient(90deg, #7dd3fc, #c4b5fd);
  color: #14233d;
  font-size: 12px;
  font-weight: 600;
}
@media (min-width: 701px) {
  .span-full > .post-card {
    border-radius: 28px;
  }
  .span-full .post-card-overlay {
    background:
      linear-gradient(90deg, rgba(2, 6, 23, 0.55), transparent 62%),
      linear-gradient(180deg, transparent 34%, rgba(2, 6, 23, 0.72) 100%);
  }
  .span-full .post-card-content {
    padding: 32px 36px;
  }
  .span-full .post-card-content h2 {
    max-width: 22em;
    margin-bottom: 10px;
    font-size: 30px;
  }
  .span-full .post-card-summary {
    max-width: 42em;
    margin-bottom: 16px;
    font-size: 15px;
  }
}
@media (max-width: 700px) {
  .posts-page {
    padding: 20px;
  }
  .posts-inner {
    gap: 20px;
  }
  .posts-header h1 {
    font-size: 34px;
  }
  .post-card-shell > .post-card,
  .post-skeleton[class*='span-'] {
    aspect-ratio: 16 / 10;
  }
  .post-card-content h2 {
    font-size: 19px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .post-card,
  .post-card-cover,
  .post-card-go,
  .post-card-content,
  .posts-empty button {
    transition: none;
  }
  .post-card:is(:hover, :focus-visible) {
    --lift: 0px;
  }
  .post-card:is(:hover, :focus-visible) :is(.post-card-cover, .post-card-content) {
    transform: none;
  }
}
</style>
