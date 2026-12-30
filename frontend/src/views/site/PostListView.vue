<template>
  <section ref="scroller" class="page">
    <div class="page-inner">
      <PageHeader title="文章" lead="把一些想法、过程和记录留在这里。" />

      <PostFilters
        class="posts-toolbar"
        :q="filters.q"
        :tag="filters.tag"
        :tags="tags"
        :loading="tagsLoading"
        @search="setFilters({ q: $event }, { replace: true })"
        @tag="setFilters({ tag: $event })"
      />

      <p v-if="filtered" class="posts-result" role="status">{{ resultText }}</p>

      <LoadError v-if="error" :message="error" @retry="reload()" />
      <div v-else-if="loading && !loaded" class="card-grid">
        <p class="visually-hidden" role="status">正在读取文章……</p>
        <div
          v-for="(span, index) in skeletonSpans"
          :key="index"
          class="post-cell"
          :class="span"
          aria-hidden="true"
        >
          <div class="card post-card">
            <i class="skeleton post-cover"></i>
            <div class="post-text">
              <i class="skeleton" style="width: 78%; height: 22px"></i>
              <i class="skeleton" style="width: 100%; height: 14px"></i>
              <i class="skeleton" style="width: 42%; height: 14px"></i>
            </div>
          </div>
        </div>
      </div>
      <EmptyState
        v-else-if="loaded && !posts.length && filtered"
        title="没有找到相关文章"
        text="换个关键词，或者看看全部文章。"
      >
        <button type="button" class="btn btn-secondary" @click="setFilters({ q: '', tag: '' })">
          清除筛选
        </button>
      </EmptyState>
      <EmptyState
        v-else-if="loaded && !posts.length"
        title="还没有文章"
        text="写下第一篇之后，会出现在这里。"
      >
        <RouterLink v-if="auth.isAdmin" class="btn btn-secondary" to="/admin/posts">去写文章</RouterLink>
      </EmptyState>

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
          class="post-cell"
          :class="spans[index]"
        >
          <RouterLink
            v-tilt="featured && index === 0 ? 5 : 8"
            class="card is-link post-card zoom-parent"
            :class="{ 'is-featured': featured && index === 0 }"
            :to="{ name: 'post-detail', params: { slug: post.slug } }"
            @click="openPost($event, post)"
          >
            <span class="frame is-zoom post-cover">
              <img
                v-if="post.cover_url && !brokenCovers.has(post.id)"
                alt=""
                :loading="index < 4 ? 'eager' : 'lazy'"
                decoding="async"
                v-bind="mediaImage(post.cover_url, { desktop: featured && index === 0 ? 760 : 560, phone: 92 })"
                @error="markCoverBroken(post.id)"
              />
              <span v-else class="frame-fallback" aria-hidden="true">{{ initial(post.title) }}</span>
            </span>

            <div class="post-text tilt-layer">
              <h2 class="clamp-2">{{ post.title }}</h2>
              <p v-if="post.summary" class="post-summary clamp-2">{{ post.summary }}</p>
              <div class="meta">
                <span v-if="featured && index === 0" class="badge is-accent">最新</span>
                <time :datetime="post.published_at">{{ formatDate(post.published_at) }}</time>
                <span v-if="post.reading_minutes">约 {{ post.reading_minutes }} 分钟</span>
                <span v-if="post.tags.length" class="post-tags">
                  <span v-for="tag in post.tags.slice(0, 2)" :key="tag" class="tag">
                    <span class="clamp-1">{{ tag }}</span>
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
import EmptyState from '../../components/ui/EmptyState.vue'
import PageHeader from '../../components/ui/PageHeader.vue'
import { usePagedList } from '../../composables/usePagedList.js'
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { morphCover } from '../../router/viewTransition.js'
import { useAuthStore } from '../../stores/auth.js'
import { cardSpans } from '../../utils/cardGrid.js'
import { formatDate } from '../../utils/date.js'
import { mediaImage } from '../../utils/media.js'
import { isPlainClick, rememberPreview } from '../../utils/preview.js'
import '../../styles/card-grid.css'

// 首页第一篇放大显示，文章太少时不放大。
const MIN_FEATURED = 4

const auth = useAuthStore()
const scroller = ref(null)
const tags = ref([])
const tagsLoading = ref(true)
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

function initial(title) {
  return [...String(title || '').trim()][0]?.toUpperCase() || '·'
}

function openPost(event, post) {
  if (!isPlainClick(event)) return
  const cover = event.currentTarget.querySelector('.post-cover img')
  rememberPreview('post', post, cover)
  morphCover(cover)
}

async function loadTags() {
  try {
    tags.value = (await listTags()).items
  } catch {
    // 标签只是辅助筛选，读取失败时不显示即可。
  } finally {
    tagsLoading.value = false
  }
}

watch(loading, (busy) => {
  if (!busy && !error.value) restore()
})
onMounted(loadTags)
</script>

<style scoped>
.card-grid {
  gap: 20px;
}
.posts-toolbar {
  margin-bottom: var(--sp-6);
}
.posts-result {
  min-height: 1.75em;
  margin: calc(-1 * var(--sp-3)) 0 var(--sp-4);
  color: var(--text-1);
  font-size: var(--fs-sm);
}
/* 卡片按自己所占的宽度决定版式：整行宽时封面在左、文字在右，否则上下排列。 */
.post-cell {
  display: grid;
  container: post-cell / inline-size;
}
/* 倾斜的卡片会略微超出格子，要盖住旁边的卡片。 */
.post-cell:hover {
  z-index: 1;
}
.post-card {
  display: flex;
  flex-direction: column;
  padding: var(--sp-3);
}
.post-cover {
  display: block;
  aspect-ratio: 16 / 10;
  border-radius: var(--r-md);
}
.post-text {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--sp-2);
  min-width: 0;
  padding: var(--sp-4) var(--sp-2) var(--sp-2);
}
.post-card h2 {
  font-size: var(--fs-md);
  line-height: 1.5;
  text-decoration: underline transparent 1px;
  text-underline-offset: 5px;
  transition: text-decoration-color var(--dur-1) ease;
}
.post-card:hover h2 {
  text-decoration-color: var(--text-3);
}
.post-card.is-featured h2 {
  font-size: var(--fs-lg);
}
.post-summary {
  color: var(--text-2);
  font-size: 14px;
  line-height: 1.65;
}
/* 同一行的卡片标题行数不同时，日期和标签仍然对齐在底部。 */
.post-text .meta {
  margin-top: auto;
  padding-top: var(--sp-1);
}
.post-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  min-width: 0;
}
@container post-cell (min-width: 680px) {
  .post-card {
    display: grid;
    grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr);
    gap: var(--sp-6);
    align-items: center;
    padding: var(--sp-4);
  }
  .post-text {
    gap: var(--sp-3);
    padding: 0 var(--sp-4) 0 0;
  }
  .post-card h2,
  .post-card.is-featured h2 {
    font-size: var(--fs-xl);
    line-height: 1.35;
    -webkit-line-clamp: 3;
  }
  .post-summary {
    font-size: var(--fs-base);
    line-height: var(--lh-body);
    -webkit-line-clamp: 4;
  }
}
@media (prefers-reduced-motion: reduce) {
  .post-card h2 {
    transition: none;
  }
}
</style>
