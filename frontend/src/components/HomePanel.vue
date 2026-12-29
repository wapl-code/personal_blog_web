<template>
  <div class="page">
    <div class="page-inner home">
      <ProfileCard
        v-reveal="0"
        :avatar="site.settings.avatar_url"
        :display-name="displayName"
        :bio="site.settings.bio"
        :social-links="site.settings.social_links"
        :stats="stats"
        :action="action"
      />

      <div class="home-main" :class="{ single: !canReadPosts || !canUseMembers }">
        <section v-if="canReadPosts" v-reveal="1" aria-labelledby="home-posts-title">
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
          >
            <RouterLink v-if="auth.isAdmin" class="btn btn-secondary" to="/admin/posts">去写文章</RouterLink>
          </EmptyState>
          <div v-else role="status">
            <span class="visually-hidden">正在读取文章……</span>
            <i class="skeleton lead-skeleton"></i>
            <i v-for="n in 3" :key="n" class="skeleton row-skeleton"></i>
          </div>
        </section>

        <aside v-if="canUseMembers" v-reveal="2" class="home-aside" aria-label="音乐与图片">
          <MusicPlayer class="card home-player" />
          <HomeGallery
            :slides="gallerySlides"
            :loading="slides.loading"
            :error="slides.error"
            @retry="slides.load()"
          />
        </aside>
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
          :projects="projects.data.items"
        />
      </template>

      <HomeStatusBar />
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
import { mediaUrl } from '../utils/media.js'

// 一篇头条加四篇列表，更早的内容去文章列表看。
const ARTICLE_COUNT = 5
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
    url: mediaUrl(slide.url, 1000),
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
.home {
  display: flex;
  flex-direction: column;
  gap: var(--sp-7);
}
.home-main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: var(--sp-7);
  align-items: start;
}
.home-main.single {
  grid-template-columns: minmax(0, 1fr);
}
.home-aside {
  position: sticky;
  top: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sp-5);
  min-width: 0;
}
.home-player {
  padding: var(--sp-5);
}
.lead-skeleton {
  aspect-ratio: 2 / 1;
  margin-bottom: var(--sp-5);
  border-radius: var(--r-lg);
}
.row-skeleton {
  height: 64px;
  margin-top: var(--sp-4);
  border-radius: var(--r-md);
}
@media (max-width: 1100px) {
  .home-main {
    grid-template-columns: minmax(0, 1fr) 280px;
    gap: var(--sp-6);
  }
  .home-player {
    padding: var(--sp-4);
  }
}
@media (max-width: 1000px) {
  .home-main {
    grid-template-columns: minmax(0, 1fr);
  }
  .home-aside {
    position: static;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: start;
  }
}
@media (max-width: 700px) {
  .home,
  .home-main {
    gap: var(--sp-6);
  }
  .home-aside {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
