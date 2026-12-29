<template>
  <div class="reading-shell">
    <section ref="scroller" class="reading-page" tabindex="-1">
      <div class="reading-inner" :class="{ 'has-toc': toc.length || loading }">
        <RouterLink v-slot="{ href, navigate }" :to="{ name: 'posts' }" custom>
          <a class="reading-back" :href="href" @click="backToList($event, navigate)">
            <span aria-hidden="true">←</span>返回文章列表
          </a>
        </RouterLink>

        <div v-if="notFound" class="reading-state liquid-glass">
          <h1>文章不存在</h1>
          <p>它可能还没有发布，或者地址写错了。</p>
          <RouterLink :to="{ name: 'posts' }">回到文章列表</RouterLink>
        </div>
        <LoadError v-else-if="error" :message="error" @retry="loadPost" />

        <div v-else class="reading-layout" :aria-busy="loading">
          <TableOfContents
            v-if="toc.length"
            class="reading-toc"
            :items="toc"
            :scroller="scroller"
            @select="articleBody?.goToHeading($event)"
          />
          <div
            v-else-if="loading"
            class="reading-toc reading-toc-placeholder shimmer"
            aria-hidden="true"
          ></div>

          <div class="reading-main">
            <article class="reading-card">
              <p v-if="loading" class="visually-hidden" role="status">正在读取文章……</p>
              <template v-if="shown">
                <header>
                  <p class="reading-kicker">WAPL · ORBIT LOG</p>
                  <h1 class="reading-title">{{ shown.title }}</h1>
                  <div class="post-meta">
                    <time :datetime="shown.published_at">
                      {{ formatDate(shown.published_at) }}
                    </time>
                    <span v-if="shown.reading_minutes">约 {{ shown.reading_minutes }} 分钟读完</span>
                    <span v-if="shown.tags.length" class="post-tags">
                      <RouterLink
                        v-for="tag in shown.tags"
                        :key="tag"
                        class="reading-chip"
                        :to="{ name: 'posts', query: { tag } }"
                        :aria-label="`查看标签“${tag}”下的文章`"
                      >
                        {{ tag }}
                      </RouterLink>
                    </span>
                  </div>
                </header>

                <img
                  v-if="shown.cover_url && !coverFailed"
                  class="reading-cover"
                  :style="coverStyle"
                  :src="mediaUrl(shown.cover_url, 1600)"
                  alt=""
                  decoding="async"
                  @error="coverFailed = true"
                />

                <p v-if="shown.summary" class="reading-lead post-summary">{{ shown.summary }}</p>
              </template>
              <ArticleBody
                v-if="post"
                ref="articleBody"
                class="reading-body"
                :html="article.html"
                :scroller="scroller"
              />
              <ArticleSkeleton
                v-else
                :header="!shown"
                :class="{ 'reading-body': shown }"
              />
            </article>

            <nav
              v-if="post && (post.previous || post.next)"
              class="post-siblings"
              aria-label="上一篇和下一篇"
            >
              <RouterLink
                v-if="post.previous"
                v-tilt="0"
                class="post-sibling liquid-glass"
                :to="siblingRoute(post.previous)"
              >
                <span class="post-sibling-arrow" aria-hidden="true">←</span>
                <span class="post-sibling-text">
                  <span>上一篇</span>
                  <strong>{{ post.previous.title }}</strong>
                </span>
              </RouterLink>
              <RouterLink
                v-if="post.next"
                v-tilt="0"
                class="post-sibling post-sibling-next liquid-glass"
                :to="siblingRoute(post.next)"
              >
                <span class="post-sibling-text">
                  <span>下一篇</span>
                  <strong>{{ post.next.title }}</strong>
                </span>
                <span class="post-sibling-arrow" aria-hidden="true">→</span>
              </RouterLink>
            </nav>
          </div>
        </div>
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
import { useScrollMemory } from '../../composables/useScrollMemory.js'
import { useSiteStore } from '../../stores/site.js'
import { formatDate } from '../../utils/date.js'
import { renderMarkdownWithToc } from '../../utils/markdown.js'
import { mediaUrl } from '../../utils/media.js'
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
  preview.value?.cover_url
    ? { backgroundImage: `url(${JSON.stringify(mediaUrl(preview.value.cover_url, 800))})` }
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
.post-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
  color: #53677e;
  font-size: 13px;
}
.post-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.post-summary {
  padding-left: 18px;
  border-left: 3px solid #a5b4fc;
}
.reading-title + .post-meta + .post-summary {
  margin-top: 24px;
}
.post-siblings {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-top: 18px;
}
.post-sibling {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px 22px;
  border-radius: 22px;
  color: var(--glass-text);
  text-decoration: none;
}
.post-sibling-next {
  grid-column: 2;
  justify-content: flex-end;
  text-align: right;
}
.post-sibling-text {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}
.post-sibling-text > span {
  color: var(--glass-muted);
  font-size: 12px;
}
.post-sibling-text strong {
  display: -webkit-box;
  overflow: hidden;
  font-size: 15px;
  line-height: 1.5;
  overflow-wrap: anywhere;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.post-sibling-arrow {
  display: grid;
  width: 38px;
  height: 38px;
  flex: none;
  place-items: center;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.6);
  color: var(--glass-link);
  font-size: 16px;
  transition: translate 0.45s var(--ease-spring), background 0.3s ease;
}
.post-sibling:is(:hover, :focus-visible) .post-sibling-arrow {
  background: #fff;
  translate: -5px 0;
}
.post-sibling-next:is(:hover, :focus-visible) .post-sibling-arrow {
  translate: 5px 0;
}
.post-sibling:focus-visible {
  outline: 2px solid #7dd3fc;
  outline-offset: 3px;
}
@media (max-width: 600px) {
  .post-siblings {
    grid-template-columns: 1fr;
    gap: 12px;
  }
  .post-sibling-next {
    grid-column: 1;
  }
}
@media (prefers-reduced-motion: reduce) {
  .post-sibling-arrow {
    transition: none;
  }
  .post-sibling:is(:hover, :focus-visible) .post-sibling-arrow {
    translate: none;
  }
}
</style>
