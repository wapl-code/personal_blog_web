<template>
  <section class="moments-page">
    <div class="moments-inner">
      <header class="moments-head">
        <p class="moments-kicker">WAPL · MOMENTS</p>
        <h1>动态</h1>
        <p class="moments-lead">一些日常记录和随手拍。</p>
      </header>

      <p
        v-if="error"
        v-tilt="12"
        class="moments-state moments-state-error liquid-glass liquid-glass-error"
        role="alert"
      >
        {{ error }}
        <button type="button" class="moments-retry" @click="loadMoments">
          重新加载
        </button>
      </p>
      <p v-else-if="loading" v-tilt="12" class="moments-state liquid-glass">
        正在翻看动态……
      </p>
      <div
        v-else-if="!moments.length"
        v-tilt="12"
        class="moments-state moments-empty liquid-glass"
      >
        <strong>还没有动态</strong>
        <span>发布第一条动态后，这里会出现时间线。</span>
        <RouterLink
          v-if="isAdmin"
          to="/admin/moments"
          class="moments-empty-link"
        >
          去后台发布动态
        </RouterLink>
      </div>

      <div v-else class="moment-list">
        <article
          v-for="moment in moments"
          :key="moment.id"
          v-tilt="14"
          class="moment-card liquid-glass"
        >
          <header class="moment-card-head">
            <time :datetime="moment.published_at">
              {{ formatDateTime(moment.published_at) }}
            </time>
            <span v-if="moment.images.length" class="moment-image-count">
              {{ moment.images.length }} 张图片
            </span>
          </header>

          <p v-if="moment.content" class="moment-content">
            {{ moment.content }}
          </p>

          <div
            v-if="moment.images.length"
            class="moment-images"
            :class="`moment-images--${Math.min(moment.images.length, 3)}`"
          >
            <a
              v-for="image in moment.images"
              :key="image.id"
              class="moment-image"
              :href="image.url"
              target="_blank"
              rel="noopener"
            >
              <img
                :src="mediaUrl(image.url, 1000)"
                :alt="image.original_name"
                loading="lazy"
                decoding="async"
              />
            </a>
          </div>
        </article>
      </div>

      <nav
        v-if="!loading && !error && totalPages > 1"
        class="moments-pager"
        aria-label="动态分页"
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
import { computed, onMounted, ref } from 'vue'
import { listMoments } from '../../api/moments.js'
import { useAuthStore } from '../../stores/auth.js'
import { formatDateTime } from '../../utils/date.js'
import { mediaUrl } from '../../utils/media.js'

const authStore = useAuthStore()
const pageSize = 10

const moments = ref([])
const total = ref(0)
const page = ref(1)
const loading = ref(true)
const error = ref('')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
const isAdmin = computed(() => authStore.isAdmin)

async function loadMoments() {
  loading.value = true
  error.value = ''
  try {
    const data = await listMoments({ page: page.value, page_size: pageSize })
    moments.value = data.items
    total.value = data.total
  } catch (exception) {
    if (exception?.status !== 401) {
      error.value = exception?.message || '动态加载失败，请稍后再试'
    }
  } finally {
    loading.value = false
  }
}

function goToPage(nextPage) {
  if (nextPage < 1 || nextPage > totalPages.value || loading.value) return
  page.value = nextPage
  loadMoments()
}

onMounted(loadMoments)
</script>

<style scoped>
.moments-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.moments-inner {
  display: flex;
  flex-direction: column;
  gap: 22px;
  width: 100%;
  max-width: 1040px;
  margin: 0 auto;
}
.moments-head {
  color: #fff;
}
.moments-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.68);
  font-size: 11px;
  letter-spacing: 3px;
}
.moments-head h1 {
  margin: 0 0 10px;
  font-size: 34px;
}
.moments-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.82);
  font-size: 14px;
  line-height: 1.7;
}
.moments-state {
  margin: 0;
  padding: 24px 26px;
  border-radius: 20px;
  color: #22344c;
  font-size: 14px;
  line-height: 1.7;
}
.moments-state-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  color: #991b1b;
}
.moments-retry {
  flex-shrink: 0;
  padding: 7px 12px;
  border: 1px solid rgba(153, 27, 27, 0.25);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.45);
  color: inherit;
  cursor: pointer;
}
.moments-empty {
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.moments-empty strong {
  color: #12263f;
  font-size: 20px;
}
.moments-empty-link {
  align-self: flex-start;
  margin-top: 8px;
  color: #2563eb;
  font-size: 13px;
  text-decoration: none;
}
.moments-empty-link:hover {
  text-decoration: underline;
}
.moment-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.moment-card {
  padding: 22px 24px;
  border-radius: 24px;
  color: #22344c;
}
.moment-card-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 12px;
}
.moment-card-head time {
  color: #44617f;
  font-size: 12px;
  letter-spacing: 1px;
}
.moment-image-count {
  color: #466180;
  font-size: 12px;
}
.moment-content {
  margin: 0;
  color: var(--text-body);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.moment-content + .moment-images {
  margin-top: 14px;
}
.moment-images {
  display: grid;
  gap: 8px;
}
.moment-images--1 {
  grid-template-columns: minmax(0, 1fr);
  max-width: 620px;
}
.moment-images--2 {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  max-width: 760px;
}
.moment-images--3 {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.moment-image {
  display: block;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.4);
}
.moment-images--1 .moment-image {
  aspect-ratio: 16 / 10;
}
.moment-image img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.35s ease;
}
.moment-image:hover img {
  transform: scale(1.03);
}
.moments-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  padding: 4px 0 12px;
  color: rgba(255, 255, 255, 0.85);
  font-size: 13px;
}
.moments-pager button {
  padding: 8px 14px;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.18);
  color: #fff;
  font: inherit;
  cursor: pointer;
}
.moments-pager button:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.3);
}
.moments-pager button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
@media (max-width: 900px) {
  .moments-page {
    padding: 20px;
  }
  .moment-card {
    padding: 18px;
  }
  .moment-images--2,
  .moment-images--3 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
