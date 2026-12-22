<template>
  <div class="home-panel">
    <div class="home-inner">
      <div class="top-row">
        <ProfileCard
          :avatar="site.settings.avatar_url"
          :display-name="site.settings.display_name"
          :bio="site.settings.bio"
          :social-links="site.settings.social_links"
          :article-count="articleCount"
          :project-count="projectCount"
          :photo-count="photoCount"
        />
        <MusicPlayer />
      </div>

      <LyricsDisplay
        class="lyrics"
        :lines="music.lyricTexts"
        :current="music.currentLyricIndex"
        :loading="music.lyricState === 'loading'"
        :error="music.lyricState === 'error' ? music.lyricError : ''"
      />

      <div class="home-bottom">
        <p v-if="error" class="home-state home-state-error" role="alert">{{ error }}</p>
        <p v-else-if="loading" class="home-state">正在读取文章……</p>
        <div v-else-if="!articles.length" class="home-state home-empty">
          <strong>还没有发布文章</strong>
          <span>在后台写下第一篇之后，这里会出现内容。</span>
        </div>

        <div v-else class="home-lower">
          <div class="home-gallery-slot">
            <HomeGallery :slides="gallerySlides" />
          </div>

          <div class="home-bento-slot">
            <HomeArticleBento :articles="articles" />
          </div>
        </div>

        <HomeStatusBar />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { listPosts } from '../api/posts.js'
import { listProjects } from '../api/projects.js'
import { listPublicHomeSlides } from '../api/media.js'
import HomeArticleBento from './HomeArticleBento.vue'
import HomeGallery from './HomeGallery.vue'
import HomeStatusBar from './HomeStatusBar.vue'
import LyricsDisplay from './LyricsDisplay.vue'
import MusicPlayer from './MusicPlayer.vue'
import ProfileCard from './ProfileCard.vue'
import { useMusicStore } from '../stores/music.js'
import { useSiteStore } from '../stores/site.js'
import { listPhotoWall } from '../api/photoWall.js'
import { mediaUrl } from '../utils/media.js'

const music = useMusicStore()
const site = useSiteStore()
const articles = ref([])
const articleCount = ref(0)
const projectCount = ref(0)
const photoCount = ref(0)
const homeSlides = ref([])
const loading = ref(true)
const error = ref('')

const gallerySlides = computed(() =>
  homeSlides.value.map((slide) => ({
    url: mediaUrl(slide.url, 1000),
    alt: slide.original_name || '首页轮播图'
  }))
)

async function loadHomeData() {
  try {
    const [postsResult, projectsResult, slidesResult, photoWallResult] = await Promise.allSettled([
      listPosts({ page: 1, page_size: 20 }),
      listProjects({ page: 1, page_size: 1 }),
      listPublicHomeSlides(),
      listPhotoWall()
    ])
    if (postsResult.status === 'fulfilled') {
      articles.value = postsResult.value.items
      articleCount.value = postsResult.value.total
    } else if (postsResult.reason?.status !== 401) {
      error.value = postsResult.reason?.message || '文章加载失败，请稍后再试'
    }
    if (projectsResult.status === 'fulfilled') {
      projectCount.value = projectsResult.value.total
    } else if (projectsResult.reason?.status !== 401) {
      console.warn('项目数量加载失败', projectsResult.reason)
    }
    if (slidesResult.status === 'fulfilled') {
      homeSlides.value = slidesResult.value.items
    } else if (slidesResult.reason?.status !== 401) {
      console.warn('首页轮播加载失败', slidesResult.reason)
    }
    if (photoWallResult.status === 'fulfilled') {
      photoCount.value = photoWallResult.value.items.length
    } else if (photoWallResult.reason?.status !== 401) {
      console.warn('照片墙数量加载失败', photoWallResult.reason)
    }
  } finally {
    loading.value = false
  }
}

onMounted(loadHomeData)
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
  height: 260px;
  flex-shrink: 0;
  display: grid;
  grid-template-columns: 1.45fr 1fr;
  gap: 20px;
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
  background: rgba(255, 255, 255, 0.55);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
  color: #22344c;
  font-size: 14px;
  line-height: 1.8;
}
.home-state-error {
  border-color: rgba(248, 113, 113, 0.55);
  background: rgba(254, 226, 226, 0.85);
  color: #991b1b;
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
  color: #53677e;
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
@media (max-width: 1150px) {
  .home-lower {
    grid-template-columns: minmax(0, 1fr);
  }
  .home-gallery-slot {
    aspect-ratio: 16 / 9;
  }
  .home-bento-slot {
    height: 340px;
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
</style>
