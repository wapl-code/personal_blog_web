<template>
  <section class="post-detail-page">
    <div class="post-detail-inner">
      <RouterLink class="back-link" :to="{ name: 'posts' }">← 返回文章列表</RouterLink>

      <p v-if="loading" class="post-state">正在读取文章……</p>
      <div v-else-if="notFound" class="post-state post-state-empty">
        <h1>文章不存在</h1>
        <p>它可能还没有发布，或者地址写错了。</p>
        <RouterLink :to="{ name: 'posts' }">回到文章列表</RouterLink>
      </div>
      <p v-else-if="error" class="post-state post-state-error" role="alert">{{ error }}</p>

      <article v-else-if="post" class="post-article">
        <header class="post-header">
          <p class="post-kicker">WAPL · ORBIT LOG</p>
          <h1>{{ post.title }}</h1>
          <div class="post-meta">
            <time :datetime="post.published_at">
              {{ formatDate(post.published_at) }}
            </time>
            <span v-if="post.tags.length" class="post-tags">
              <span v-for="tag in post.tags" :key="tag" class="post-tag">{{ tag }}</span>
            </span>
          </div>
        </header>

        <img
          v-if="post.cover_url && !coverFailed"
          class="post-cover"
          :src="mediaUrl(post.cover_url, 1600)"
          alt=""
          decoding="async"
          @error="coverFailed = true"
        />

        <p v-if="post.summary" class="post-summary">{{ post.summary }}</p>
        <div class="markdown-body" v-html="renderedContent"></div>
      </article>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { getPost } from '../../api/posts.js'
import { useSiteStore } from '../../stores/site.js'
import { formatDate } from '../../utils/date.js'
import { renderMarkdown } from '../../utils/markdown.js'
import { mediaUrl } from '../../utils/media.js'

const route = useRoute()
const siteStore = useSiteStore()
const post = ref(null)
const loading = ref(true)
const notFound = ref(false)
const error = ref('')
const coverFailed = ref(false)

const renderedContent = computed(() => renderMarkdown(post.value?.content_md || ''))

async function loadPost() {
  loading.value = true
  notFound.value = false
  error.value = ''
  coverFailed.value = false
  post.value = null
  try {
    const data = await getPost(String(route.params.slug))
    post.value = data
    document.title = `${data.title} · ${siteStore.settings.title || 'wapl 的小站'}`
  } catch (exception) {
    if (exception?.status === 404) {
      notFound.value = true
    } else if (exception?.status !== 401) {
      error.value = exception?.message || '文章加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

onMounted(loadPost)
watch(
  () => route.params.slug,
  (nextSlug, previousSlug) => {
    if (nextSlug && nextSlug !== previousSlug) loadPost()
  }
)
</script>

<style scoped>
.post-detail-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.post-detail-inner {
  max-width: 960px;
  margin: 0 auto;
}
.back-link {
  display: inline-block;
  margin-bottom: 18px;
  color: rgba(255, 255, 255, 0.82);
  font-size: 13px;
  text-decoration: none;
}
.back-link:hover {
  color: #fff;
  text-decoration: underline;
}
.post-state {
  margin: 0;
  padding: 28px;
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.78);
  color: #22344c;
  font-size: 14px;
  line-height: 1.8;
}
.post-state-error {
  border-color: rgba(248, 113, 113, 0.55);
  background: rgba(254, 226, 226, 0.85);
  color: #991b1b;
}
.post-state-empty h1 {
  margin: 0 0 8px;
}
.post-state-empty p {
  margin: 0 0 16px;
}
.post-state-empty a {
  color: #2563eb;
}
.post-article {
  padding: 48px;
  border: 1px solid rgba(255, 255, 255, 0.8);
  border-radius: 28px;
  background: rgba(255, 255, 255, 0.92);
  -webkit-backdrop-filter: blur(16px);
  backdrop-filter: blur(16px);
  box-shadow: 0 22px 60px rgba(4, 15, 35, 0.25);
  color: #15233a;
}
.post-kicker {
  margin: 0 0 12px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 3px;
}
.post-header h1 {
  margin: 0 0 14px;
  font-size: 34px;
  line-height: 1.3;
}
.post-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  color: #6b86a6;
  font-size: 13px;
}
.post-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.post-tag {
  padding: 2px 9px;
  border-radius: 999px;
  background: rgba(37, 99, 235, 0.08);
  color: #2563eb;
  font-size: 12px;
}
.post-cover {
  display: block;
  width: 100%;
  max-height: 420px;
  margin: 26px 0;
  border-radius: 18px;
  object-fit: cover;
}
.post-summary {
  margin: 26px 0 0;
  padding: 16px 18px;
  border-left: 3px solid #38bdf8;
  border-radius: 0 12px 12px 0;
  background: #f4f8fd;
  color: var(--text-body);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
}
.markdown-body {
  margin-top: 30px;
}
@media (max-width: 900px) {
  .post-detail-page {
    padding: 20px;
  }
  .post-article {
    padding: 26px 22px;
  }
  .post-header h1 {
    font-size: 30px;
  }
}
</style>
