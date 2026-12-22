<template>
  <section class="posts-page">
    <div class="posts-inner">
      <header class="posts-header">
        <p class="posts-kicker">WAPL · ORBIT LOG</p>
        <h1>文章</h1>
        <p class="posts-lead">把一些想法、过程和记录留在这里。</p>
      </header>

      <p v-if="error" class="posts-state posts-state-error" role="alert">
        {{ error }}
      </p>
      <p v-else-if="loading" class="posts-state">正在读取文章……</p>
      <div v-else-if="!posts.length" class="posts-state posts-empty">
        <h2>还没有文章</h2>
        <p>后台发布第一篇文章之后，这里就会出现内容。</p>
      </div>

      <div v-else class="post-grid">
        <div
          v-for="post in posts"
          :key="post.id"
          class="post-card-shell"
        >
          <RouterLink
            class="post-card"
            :to="{ name: 'post-detail', params: { slug: post.slug } }"
            @pointermove="handleTilt"
            @pointerleave="resetTilt"
            @pointercancel="resetTilt"
          >
            <img
              v-if="post.cover_url && !brokenCovers.has(post.id)"
              class="post-card-cover"
              :src="mediaUrl(post.cover_url, 800)"
              alt=""
              loading="lazy"
              decoding="async"
              @error="markCoverBroken(post.id)"
            />
            <div v-else class="post-card-cover post-card-cover-fallback"></div>
            <div class="post-card-overlay" aria-hidden="true"></div>

            <div class="post-card-content">
              <h2>{{ post.title }}</h2>
              <p v-if="post.summary" class="post-card-summary">
                {{ post.summary }}
              </p>
              <div class="post-card-meta">
                <time :datetime="post.published_at">
                  {{ formatDate(post.published_at) }}
                </time>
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

      <nav
        v-if="!loading && !error && totalPages > 1"
        class="posts-pager"
        aria-label="文章分页"
      >
        <button type="button" :disabled="page <= 1" @click="goToPage(page - 1)">
          上一页
        </button>
        <span>第 {{ page }} / {{ totalPages }} 页</span>
        <button
          type="button"
          :disabled="page >= totalPages"
          @click="goToPage(page + 1)"
        >
          下一页
        </button>
      </nav>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { listPosts } from '../../api/posts.js'
import { formatDate } from '../../utils/date.js'
import { mediaUrl } from '../../utils/media.js'

const pageSize = 10
const posts = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(true)
const error = ref('')
const brokenCovers = reactive(new Set())

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

function markCoverBroken(postId) {
  brokenCovers.add(postId)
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

async function loadPosts() {
  loading.value = true
  error.value = ''
  try {
    const data = await listPosts({ page: page.value, page_size: pageSize })
    posts.value = data.items
    total.value = data.total
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '文章加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

function goToPage(nextPage) {
  if (nextPage < 1 || nextPage > totalPages.value || loading.value) return
  page.value = nextPage
  loadPosts()
}

onMounted(loadPosts)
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
.posts-header {
  color: #fff;
}
.posts-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.68);
  font-size: 11px;
  letter-spacing: 3px;
}
.posts-header h1 {
  margin: 0 0 10px;
  font-size: 34px;
}
.posts-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.8);
  font-size: 14px;
  line-height: 1.7;
}
.posts-state {
  margin: 0;
  padding: 24px 26px;
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.58);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
  color: #22344c;
  font-size: 14px;
  line-height: 1.7;
}
.posts-state-error {
  border-color: rgba(248, 113, 113, 0.55);
  background: rgba(254, 226, 226, 0.82);
  color: #991b1b;
}
.posts-empty h2 {
  margin: 0 0 8px;
  font-size: 22px;
}
.posts-empty p {
  margin: 0;
  color: #53677e;
}
.post-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
.post-card-shell {
  min-width: 0;
  perspective: 900px;
}
.post-card {
  position: relative;
  display: block;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.22);
  border-radius: 22px;
  background: #17263c;
  box-shadow: 0 16px 36px rgba(4, 12, 28, 0.3);
  color: #fff;
  text-decoration: none;
  transform: rotateX(var(--rotate-x, 0deg)) rotateY(var(--rotate-y, 0deg))
    translateY(var(--lift, 0px));
  transform-style: preserve-3d;
  transition: transform 0.16s ease, box-shadow 0.2s ease, border-color 0.2s ease;
  will-change: transform;
}
.post-card:hover {
  --lift: -4px;
  border-color: rgba(255, 255, 255, 0.42);
  box-shadow: 0 24px 46px rgba(2, 10, 28, 0.42);
}
.post-card::after {
  position: absolute;
  inset: 0;
  z-index: 4;
  background: radial-gradient(
    circle at var(--glare-x, 50%) var(--glare-y, 50%),
    rgba(255, 255, 255, 0.32),
    rgba(255, 255, 255, 0) 46%
  );
  content: '';
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease;
}
.post-card:hover::after {
  opacity: 1;
}
.post-card-cover {
  position: absolute;
  inset: 0;
  z-index: 1;
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.6s ease;
}
.post-card:hover .post-card-cover {
  transform: scale(1.04);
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
    rgba(2, 6, 23, 0.06) 0%,
    rgba(2, 6, 23, 0.16) 42%,
    rgba(2, 6, 23, 0.86) 100%
  );
}
.post-card-content {
  position: absolute;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 3;
  padding: 20px 22px;
  transform: translateZ(18px);
}
.post-card-content h2 {
  display: -webkit-box;
  margin: 0 0 8px;
  overflow: hidden;
  color: #fff;
  font-size: 20px;
  font-weight: 600;
  line-height: 1.35;
  text-shadow: 0 2px 12px rgba(0, 0, 0, 0.6);
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.post-card-summary {
  display: -webkit-box;
  margin: 0 0 12px;
  overflow: hidden;
  color: rgba(226, 232, 240, 0.8);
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
  gap: 10px;
  color: rgba(226, 232, 240, 0.68);
  font-size: 11px;
}
.post-card-meta time {
  letter-spacing: 0.5px;
}
.post-card-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.post-card-tag {
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.12);
  color: rgba(241, 245, 249, 0.86);
}
.posts-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  padding: 4px 0 12px;
  color: rgba(255, 255, 255, 0.85);
  font-size: 13px;
}
.posts-pager button {
  padding: 8px 14px;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.18);
  color: #fff;
  font: inherit;
  cursor: pointer;
}
.posts-pager button:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.3);
}
.posts-pager button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
@media (max-width: 1100px) {
  .post-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 700px) {
  .posts-page {
    padding: 20px;
  }
  .post-grid {
    grid-template-columns: 1fr;
  }
  .post-card {
    aspect-ratio: 16 / 10;
  }
  .post-card-content h2 {
    font-size: 19px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .post-card {
    transition: none;
  }
  .post-card-cover {
    transition: none;
  }
}
</style>
