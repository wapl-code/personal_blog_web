<template>
  <div class="reading-shell">
    <section ref="scroller" class="reading-page" tabindex="-1">
      <!-- 目录要等正文解析后才知道有没有，因此始终留出右侧位置，正文不会左右移动。 -->
      <div class="reading-inner has-toc">
        <RouterLink v-slot="{ href, navigate }" :to="{ name: 'posts' }" custom>
          <a class="text-link is-back reading-back" :href="href" @click="backToList($event, navigate)">
            <AppIcon name="arrow-left" :size="16" />
            返回文章列表
          </a>
        </RouterLink>

        <EmptyState
          v-if="notFound"
          heading="h1"
          title="文章不存在"
          text="它可能还没有发布，或者地址写错了。"
        >
          <RouterLink class="btn btn-secondary" :to="{ name: 'posts' }">回到文章列表</RouterLink>
        </EmptyState>
        <LoadError v-else-if="error" :message="error" @retry="loadPost" />

        <template v-else>
          <article class="reading-layout" :aria-busy="loading">
            <p v-if="loading" class="visually-hidden" role="status">正在读取文章……</p>
            <header v-if="shown" class="post-head">
              <h1 class="reading-title">{{ shown.title }}</h1>
              <div class="meta reading-meta">
                <time :datetime="shown.published_at">{{ formatDate(shown.published_at) }}</time>
                <span v-if="shown.reading_minutes">约 {{ shown.reading_minutes }} 分钟读完</span>
                <span v-if="shown.tags.length" class="post-tags">
                  <RouterLink
                    v-for="tag in shown.tags"
                    :key="tag"
                    class="tag"
                    :to="{ name: 'posts', query: { tag } }"
                    :aria-label="`查看标签“${tag}”下的文章`"
                  >
                    {{ tag }}
                  </RouterLink>
                </span>
              </div>
              <p v-if="shown.summary" class="reading-lead">{{ shown.summary }}</p>
              <div
                v-if="shown.cover_url && !coverFailed"
                v-tilt="6"
                class="frame reading-cover"
                :style="coverStyle"
              >
                <img
                  alt=""
                  decoding="async"
                  v-bind="mediaImage(shown.cover_url, { desktop: 760, phone: 92 })"
                  @error="coverFailed = true"
                />
              </div>
            </header>
            <div v-else class="post-head" aria-hidden="true">
              <i class="skeleton post-head-title"></i>
              <i class="skeleton post-head-meta"></i>
              <i class="skeleton post-head-lead"></i>
              <i class="skeleton post-head-cover"></i>
            </div>

            <TableOfContents
              v-if="toc.length"
              class="reading-toc post-toc"
              :items="toc"
              :scroller="scroller"
              @select="articleBody?.goToHeading($event)"
            />

            <div class="reading-main">
              <ArticleBody
                v-if="post"
                ref="articleBody"
                class="reading-body"
                :html="article.html"
                :scroller="scroller"
              />
              <ArticleSkeleton v-else class="reading-body" />
            </div>
          </article>

          <nav
            v-if="post && (post.previous || post.next)"
            class="post-siblings"
            aria-label="上一篇和下一篇"
          >
            <RouterLink
              v-if="post.previous"
              v-tilt="5"
              class="card is-link post-sibling"
              :to="siblingRoute(post.previous)"
            >
              <span class="tilt-layer"><AppIcon name="arrow-left" :size="14" />上一篇</span>
              <strong class="clamp-2 tilt-layer">{{ post.previous.title }}</strong>
            </RouterLink>
            <RouterLink
              v-if="post.next"
              v-tilt="5"
              class="card is-link post-sibling is-next"
              :to="siblingRoute(post.next)"
            >
              <span class="tilt-layer">下一篇<AppIcon name="arrow-right" :size="14" /></span>
              <strong class="clamp-2 tilt-layer">{{ post.next.title }}</strong>
            </RouterLink>
          </nav>
        </template>
      </div>
    </section>
    <ReadingProgress :scroller="scroller" />
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { errorMessage } from '../../api/http.js'
import { getPost } from '../../api/posts.js'
import ArticleBody from '../../components/ArticleBody.vue'
import ArticleSkeleton from '../../components/ArticleSkeleton.vue'
import LoadError from '../../components/LoadError.vue'
import ReadingProgress from '../../components/ReadingProgress.vue'
import TableOfContents from '../../components/TableOfContents.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { useSiteStore } from '../../stores/site.js'
import { formatDate } from '../../utils/date.js'
import { renderMarkdownWithToc } from '../../utils/markdown.js'
import { mediaImage } from '../../utils/media.js'
import { readPreview } from '../../utils/preview.js'
import '../../styles/reading.css'

const MIN_TOC_ITEMS = 3

const route = useRoute()
const router = useRouter()
const siteStore = useSiteStore()
const ownRouteName = route.name
const scroller = ref(null)
const articleBody = ref(null)
const post = ref(null)
const loading = ref(true)
const notFound = ref(false)
const error = ref('')
const coverFailed = ref(false)
// 文章列表在浏览历史中的位置；直接打开文章时为 null。
const listPosition = ref(null)
// 从列表点进来时先显示列表里已有的标题和封面，正文加载完再接上。
const preview = ref(null)
const shown = computed(() => post.value || (loading.value ? preview.value : null))
// 列表里的小图已经在缓存中，大图到达前先垫在下面。
const coverStyle = computed(() =>
  preview.value?.shownCover
    ? { backgroundImage: `url(${JSON.stringify(preview.value.shownCover)})` }
    : null
)
let requestId = 0

const { restore } = useScrollMemory(scroller)

const article = computed(() => renderMarkdownWithToc(post.value?.content_md))
const toc = computed(() =>
  article.value.toc.length >= MIN_TOC_ITEMS ? article.value.toc : []
)

function findListPosition() {
  const state = window.history.state || {}
  if (Number.isInteger(state.listPosition)) return state.listPosition
  if (!state.back || !Number.isInteger(state.position)) return null
  return router.resolve(state.back).name === 'posts' ? state.position - 1 : null
}

/** 从列表进来的读者回到原来的页码和位置，其他情况打开列表首页。 */
function backToList(event, navigate) {
  const modified = event.button || event.metaKey || event.ctrlKey || event.shiftKey
  if (modified || listPosition.value === null) {
    navigate(event)
    return
  }
  event.preventDefault()
  router.go(listPosition.value - window.history.state.position)
}

function siblingRoute({ slug }) {
  const target = { name: 'post-detail', params: { slug } }
  // 连续翻看几篇之后，仍然能直接回到列表。
  if (listPosition.value !== null) target.state = { listPosition: listPosition.value }
  return target
}

async function loadPost() {
  requestId += 1
  const current = requestId
  loading.value = true
  notFound.value = false
  error.value = ''
  coverFailed.value = false
  post.value = null
  preview.value = readPreview('post', String(route.params.slug))
  // 翻到另一篇时先回到顶部，加载完成后再恢复记录的位置。
  if (scroller.value) scroller.value.scrollTop = 0
  try {
    const data = await getPost(String(route.params.slug))
    if (current !== requestId) return
    post.value = data
  } catch (exception) {
    if (current !== requestId) return
    if (exception?.status === 404) notFound.value = true
    else error.value = errorMessage(exception, '文章加载失败，请稍后再试')
  }
  loading.value = false
  if (!post.value) return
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
    if (route.name !== ownRouteName) return
    listPosition.value = findListPosition()
    loadPost()
  },
  { immediate: true }
)

// 路由切换会重设标题，因此地址变化后也要重新写入；离开本页后不再改动。
watch(
  [post, () => route.fullPath, () => siteStore.settings.title],
  () => {
    if (!post.value || route.name !== ownRouteName) return
    document.title = `${post.value.title} · ${siteStore.settings.title || 'wapl 的小站'}`
  }
)

onBeforeUnmount(() => {
  requestId += 1
})
</script>

<style scoped>
.reading-meta {
  gap: var(--sp-2) var(--sp-4);
}
.post-tags {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
}
/* 窄屏时目录排在封面和正文之间。 */
.post-toc {
  margin-top: var(--sp-6);
}
.post-head-title {
  width: 76%;
  height: calc(var(--fs-2xl) * 1.3);
}
.post-head-meta {
  width: 42%;
  height: 20px;
  margin-top: var(--sp-4);
}
.post-head-lead {
  height: 60px;
  margin-top: var(--sp-4);
}
.post-head-cover {
  aspect-ratio: 2 / 1;
  margin-top: var(--sp-6);
  border-radius: var(--r-lg);
}
.post-siblings {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  margin-top: 20px;
}
.post-sibling {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  min-width: 0;
  padding: var(--sp-5);
}
.post-sibling.is-next {
  align-items: flex-end;
  text-align: right;
}
/* 第一篇和最后一篇只有一个方向，铺满整行。 */
.post-sibling:only-child {
  grid-column: 1 / -1;
}
.post-sibling > span {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-1);
  color: var(--text-3);
  font-size: var(--fs-sm);
}
.post-sibling .app-icon {
  transition: transform var(--dur-2) var(--ease);
}
.post-sibling:hover .app-icon {
  transform: translateX(-3px);
}
.post-sibling.is-next:hover .app-icon {
  transform: translateX(3px);
}
.post-sibling strong {
  font-weight: var(--fw-medium);
  line-height: 1.6;
}
@container reading (min-width: 900px) {
  .has-toc .reading-layout {
    grid-template-rows: auto 1fr;
    row-gap: 0;
  }
  .has-toc .reading-layout > .post-head {
    z-index: 1;
    grid-row: 1;
    grid-column: 1;
    min-width: 0;
    padding: var(--sp-7) var(--sp-7) 0;
  }
  .has-toc .reading-layout > .reading-main {
    grid-row: 2;
    padding-top: 0;
  }
  .post-siblings {
    margin-right: 240px;
  }
  .has-toc .reading-layout > .post-toc {
    grid-row: 1 / 3;
    margin-top: 0;
  }
}
@media (max-width: 900px) {
  .reading-back {
    min-height: 44px;
    margin: -10px 0 var(--sp-3);
  }
  /* 标签本身保持小巧，只把可点范围扩大到 44px。 */
  .post-tags {
    gap: var(--sp-4) var(--sp-3);
  }
  .post-tags .tag {
    position: relative;
  }
  .post-tags .tag::after {
    position: absolute;
    inset: -11px -6px;
    content: '';
  }
}
@media (max-width: 600px) {
  .post-head-cover {
    margin-top: var(--sp-5);
    aspect-ratio: 16 / 9;
  }
  .post-siblings {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-3);
  }
  .post-sibling {
    padding: var(--sp-4);
  }
}
@media (prefers-reduced-motion: reduce) {
  .post-sibling .app-icon {
    transition: none;
  }
  .post-sibling:hover .app-icon {
    transform: none;
  }
}
</style>
