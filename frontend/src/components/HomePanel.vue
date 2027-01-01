<template>
  <div class="page">
    <div class="page-inner home">
      <div class="home-row is-top" :class="{ single: !canUseMembers }">
        <ProfileCard
          v-reveal="0"
          :avatar="site.settings.avatar_url"
          :display-name="displayName"
          :bio="site.settings.bio"
          :social-links="site.settings.social_links"
          :stats="stats"
          :action="action"
        />
        <MusicPlayer
          v-if="canUseMembers"
          v-reveal="1"
          v-tilt="6"
          v-liquid="{ edge: 34, strength: 150 }"
          class="liquid home-player"
        />
      </div>

      <div class="home-row is-main" :class="{ single: !canReadPosts || !canUseMembers }">
        <HomeGallery
          v-if="canUseMembers"
          v-reveal="2"
          class="home-gallery"
          :slides="gallerySlides"
          :loading="slides.loading"
          :error="slides.error"
          @retry="slides.load()"
        />
        <section
          v-if="canReadPosts"
          v-reveal="3"
          v-tilt="0"
          class="card home-block"
          aria-labelledby="home-posts-title"
        >
          <header class="section-head">
            <h2 id="home-posts-title">最新文章</h2>
            <RouterLink class="text-link" :to="{ name: 'posts' }">
              全部文章
              <AppIcon name="arrow-right" :size="16" />
            </RouterLink>
          </header>
          <HomeArticles v-if="articles.length" :articles="articles" />
          <LoadError
            v-else-if="posts.error"
            :message="posts.error"
            :busy="posts.loading"
            @retry="posts.load()"
          />
          <EmptyState
            v-else-if="posts.data"
            compact
            heading="h3"
            title="还没有发布文章"
            text="写下第一篇之后，会出现在这里。"
          />
          <div v-else role="status">
            <span class="visually-hidden">正在读取文章……</span>
            <i v-for="n in 4" :key="n" class="skeleton row-skeleton"></i>
          </div>
        </section>
      </div>

      <template v-if="canReadProjects">
        <LoadError
          v-if="projects.error"
          :message="projects.error"
          :busy="projects.loading"
          @retry="projects.load()"
        />
        <HomeProjects
          v-else-if="projects.data?.items.length"
          v-reveal
          v-tilt="0"
          class="card home-block"
          :projects="projects.data.items"
        />
      </template>

      <HomeStatusBar v-tilt="0" class="card home-status" />
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, watch } from 'vue'
import { errorMessage } from '../api/http.js'
import { listPublicHomeSlides } from '../api/media.js'
import { listPhotoWall } from '../api/photoWall.js'
import { listPosts } from '../api/posts.js'
import { listProjects } from '../api/projects.js'
import HomeArticles from './HomeArticles.vue'
import HomeGallery from './HomeGallery.vue'
import HomeProjects from './HomeProjects.vue'
import HomeStatusBar from './HomeStatusBar.vue'
import LoadError from './LoadError.vue'
import MusicPlayer from './MusicPlayer.vue'
import ProfileCard from './ProfileCard.vue'
import AppIcon from './ui/AppIcon.vue'
import EmptyState from './ui/EmptyState.vue'
import { useAuthStore } from '../stores/auth.js'
import { useSiteStore } from '../stores/site.js'

// 一篇头条加三篇列表，更早的内容去文章列表看。
const ARTICLE_COUNT = 4
const PROJECT_COUNT = 3

const auth = useAuthStore()
const site = useSiteStore()

const canReadPosts = computed(() => site.canRead('posts'))
const canReadProjects = computed(() => site.canRead('projects'))
// 轮播、照片墙和音乐不能公开，登录后才显示。
const canUseMembers = computed(() => site.canRead('photos'))

// 每块内容各自加载、各自重试，互不等待。
function useRequest(request, fallback) {
  const state = reactive({
    data: null,
    loading: false,
    error: '',
    async load() {
      if (state.loading) return
      state.loading = true
      try {
        state.data = await request()
        state.error = ''
      } catch (exception) {
        state.error = errorMessage(exception, fallback)
      } finally {
        state.loading = false
      }
    }
  })
  return state
}

const posts = useRequest(
  () => listPosts({ page: 1, page_size: ARTICLE_COUNT }),
  '文章加载失败，请稍后再试'
)
const projects = useRequest(
  () => listProjects({ page: 1, page_size: PROJECT_COUNT }),
  '项目加载失败，请稍后再试'
)
const slides = useRequest(listPublicHomeSlides, '轮播图加载失败，请稍后再试')
const photoWall = useRequest(listPhotoWall, '照片墙加载失败，请稍后再试')

const articles = computed(() => posts.data?.items || [])
const gallerySlides = computed(() =>
  (slides.data?.items || []).map((slide) => ({
    url: slide.url,
    alt: slide.original_name || '首页轮播图'
  }))
)
const displayName = computed(() => site.settings.display_name || site.siteTitle)
const action = computed(() => {
  if (articles.value.length) {
    return {
      label: '读最新一篇',
      to: { name: 'post-detail', params: { slug: articles.value[0].slug } }
    }
  }
  return auth.isAuthenticated ? null : { label: '登录', to: { name: 'login' } }
})
const stats = computed(() =>
  [
    {
      open: canReadPosts.value,
      label: '文章',
      unit: '篇',
      to: { name: 'posts' },
      value: posts.data?.total
    },
    {
      open: canReadProjects.value,
      label: '项目',
      unit: '个',
      to: { name: 'projects' },
      value: projects.data?.total
    },
    {
      open: canUseMembers.value,
      label: '照片',
      unit: '张',
      to: { name: 'photos' },
      value: photoWall.data?.items.length
    }
  ].filter((stat) => stat.open)
)

function loadWhenOpen(open, ...requests) {
  watch(
    open,
    (value) => {
      if (value) requests.forEach((request) => void request.load())
    },
    { immediate: true }
  )
}

loadWhenOpen(canReadPosts, posts)
loadWhenOpen(canReadProjects, projects)
loadWhenOpen(canUseMembers, slides, photoWall)
</script>

<style scoped>
.page {
  --page-x: 32px;
  --page-y: 16px;
  padding-bottom: calc(16px + var(--dock-space, 0px));
}
.home {
  display: flex;
  flex-direction: column;
  gap: 20px;
  max-width: 1200px;
}
.home-row {
  display: grid;
  gap: 20px;
}
.is-top {
  grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr);
}
.is-main {
  grid-template-columns: minmax(0, 1fr) minmax(0, 2fr);
}
.home-row.single {
  grid-template-columns: minmax(0, 1fr);
}
.home-player,
.home-block {
  padding: var(--sp-5);
}
.home-block .section-head {
  margin-bottom: var(--sp-5);
}
/* 鼠标在里面的卡片上时只保留那张卡片的光斑，叠在一起会让文字变淡。 */
.home-block[data-tilt]:has([data-tilt='on'])::before {
  opacity: 0;
}
/* 播放器靠下，露出上方的彗星。 */
.home-player {
  --liquid-blur: 3px;
  --liquid-tone: brightness(0.44) saturate(1.45);
  position: relative;
  align-self: end;
  border-radius: var(--r-lg);
}
.home-gallery {
  height: 100%;
  min-height: 420px;
  aspect-ratio: auto;
}
.home-status {
  padding: var(--sp-4) var(--sp-5);
}
.row-skeleton {
  height: 72px;
  margin-top: var(--sp-3);
  border-radius: var(--r-md);
}
@media (max-width: 1150px) {
  .is-top,
  .is-main {
    grid-template-columns: minmax(0, 1fr);
  }
  .home-gallery {
    height: auto;
    min-height: 0;
    aspect-ratio: 16 / 9;
  }
}
@media (max-width: 600px) {
  .page {
    --page-x: 14px;
    --page-y: 14px;
  }
  .home,
  .home-row {
    gap: 14px;
  }
  .home-player,
  .home-block {
    padding: var(--sp-4);
  }
  .home-player {
    padding: var(--sp-3);
  }
  .home-gallery {
    aspect-ratio: 4 / 3;
  }
}
</style>
