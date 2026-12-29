<template>
  <div class="home-panel">
    <div class="home-inner">
      <div class="top-row" :class="{ single: !canUseMembers }">
        <ProfileCard
          v-reveal="0"
          :avatar="site.settings.avatar_url"
          :display-name="site.settings.display_name"
          :bio="site.settings.bio"
          :social-links="site.settings.social_links"
          :stats="stats"
        />
        <MusicPlayer v-if="canUseMembers" v-reveal="1" />
      </div>

      <LyricsDisplay
        v-if="canUseMembers"
        v-reveal="2"
        class="lyrics"
        :lines="music.lyricTexts"
        :current="music.currentLyricIndex"
        :loading="music.lyricState === 'loading'"
        :error="music.lyricState === 'error' ? music.lyricError : ''"
      />

      <div class="home-bottom">
        <div
          v-if="canReadPosts || canUseMembers"
          class="home-lower"
          :class="{ single: !canReadPosts || !canUseMembers }"
        >
          <div v-if="canUseMembers" v-reveal="3" class="home-gallery-slot">
            <HomeGallery
              :slides="gallerySlides"
              :loading="slides.loading"
              :error="slides.error"
              @retry="slides.load()"
            />
          </div>

          <div
            v-if="canReadPosts"
            class="home-bento-slot"
            :class="{ plain: !articles.length && !posts.loading }"
          >
            <HomeArticleBento v-if="articles.length" :articles="articles" />
            <LoadError
              v-else-if="posts.error"
              :message="posts.error"
              :busy="posts.loading"
              @retry="posts.load()"
            />
            <div v-else-if="posts.loading" class="bento-skeleton" role="status">
              <span class="visually-hidden">正在读取文章……</span>
              <i class="shimmer"></i>
              <i class="shimmer"></i>
              <i class="shimmer"></i>
            </div>
            <div v-else-if="posts.data" class="home-state home-empty">
              <strong>还没有发布文章</strong>
              <span>在后台写下第一篇之后，这里会出现内容。</span>
            </div>
          </div>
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

        <HomeStatusBar v-reveal />
      </div>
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
import HomeArticleBento from './HomeArticleBento.vue'
import HomeGallery from './HomeGallery.vue'
import HomeProjects from './HomeProjects.vue'
import HomeStatusBar from './HomeStatusBar.vue'
import LoadError from './LoadError.vue'
import LyricsDisplay from './LyricsDisplay.vue'
import MusicPlayer from './MusicPlayer.vue'
import ProfileCard from './ProfileCard.vue'
import { useMusicStore } from '../stores/music.js'
import { useSiteStore } from '../stores/site.js'
import { mediaUrl } from '../utils/media.js'

// 文章卡片每页 3 张，横向最多翻 3 页，更早的内容去文章列表看。
const ARTICLE_COUNT = 9
const PROJECT_COUNT = 3

const music = useMusicStore()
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
const stats = computed(() =>
  [
    {
      open: canReadPosts.value,
      label: '文章',
      tone: 'posts',
      to: { name: 'posts' },
      value: posts.data?.total
    },
    {
      open: canReadProjects.value,
      label: '项目',
      tone: 'projects',
      to: { name: 'projects' },
      value: projects.data?.total
    },
    {
      open: canUseMembers.value,
      label: '照片',
      tone: 'photos',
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
.home-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow-x: hidden;
  overflow-y: auto;
  padding: 36px 48px 16px;
}
.home-inner {
  flex: 1;
  width: 100%;
  max-width: 1280px;
  min-width: 0;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 20px;
  justify-content: space-between;
}
.top-row {
  min-height: 260px;
  flex-shrink: 0;
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
  gap: 20px;
}
.top-row.single {
  grid-template-columns: minmax(0, 1fr);
}
.lyrics {
  height: 110px;
  flex-shrink: 0;
}
.home-state {
  margin: 0;
  padding: 22px 26px;
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.72);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
  color: #22344c;
  font-size: 14px;
  line-height: 1.8;
}
.bento-skeleton {
  display: grid;
  height: 100%;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
.bento-skeleton i {
  border: 1px solid rgba(255, 255, 255, 0.3);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.16);
}
.bento-skeleton i:nth-of-type(1) {
  grid-column: span 2;
}
.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
.home-empty {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.home-empty strong {
  color: #12263f;
  font-size: 18px;
}
.home-empty span {
  color: var(--glass-muted);
}
.home-bottom {
  display: flex;
  flex-shrink: 0;
  flex-direction: column;
  gap: 20px;
  min-width: 0;
}
.home-lower {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 2fr);
  align-items: stretch;
  gap: 16px;
  min-width: 0;
}
.home-gallery-slot {
  width: 100%;
  aspect-ratio: 5 / 6;
}
.home-bento-slot {
  position: relative;
  min-width: 0;
  min-height: 0;
}
/* 只显示其中一块时占满整行，高度不再由旁边的轮播决定。 */
.home-lower.single {
  grid-template-columns: minmax(0, 1fr);
}
.home-lower.single .home-gallery-slot {
  aspect-ratio: 16 / 9;
  max-height: 460px;
}
.home-lower.single .home-bento-slot {
  height: 400px;
}
.home-lower .home-bento-slot.plain {
  height: auto;
}
@media (max-width: 1150px) {
  .top-row {
    grid-template-columns: minmax(0, 1fr);
  }
  .home-lower {
    grid-template-columns: minmax(0, 1fr);
  }
  .home-gallery-slot {
    aspect-ratio: 16 / 9;
  }
  .home-bento-slot {
    height: 380px;
  }
}
@media (max-width: 900px) {
  .home-panel {
    padding: 20px 20px 16px;
  }
  .top-row {
    grid-template-columns: 1fr;
    height: auto;
  }
}
@media (max-width: 700px) {
  .home-panel {
    padding: 14px 14px 12px;
  }
  .home-inner,
  .home-bottom {
    gap: 14px;
  }
  .top-row {
    gap: 14px;
  }
  .lyrics {
    height: 92px;
  }
  .home-gallery-slot {
    aspect-ratio: 4 / 3;
  }
  .home-bento-slot {
    height: 412px;
  }
}
</style>
