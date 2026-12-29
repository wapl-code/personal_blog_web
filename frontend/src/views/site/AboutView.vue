<template>
  <section ref="scroller" class="page">
    <div class="page-inner sheet about">
      <LoadError
        v-if="!site.loaded && site.error"
        :message="site.error"
        @retry="site.ensureLoaded()"
      />
      <div v-else-if="!site.loaded">
        <p class="visually-hidden" role="status">正在读取……</p>
        <div class="about-head" aria-hidden="true">
          <i class="skeleton about-portrait-skeleton"></i>
          <div class="about-intro">
            <i class="skeleton" style="width: 45%; height: 44px"></i>
            <i class="skeleton" style="width: 80%; height: 18px; margin-top: 14px"></i>
          </div>
        </div>
        <ArticleSkeleton class="about-body" />
      </div>

      <template v-else>
        <header v-reveal class="about-head">
          <div v-tilt class="frame about-portrait">
            <InitialAvatar
              :name="displayName"
              :src="mediaUrl(site.settings.avatar_url, 400) || ''"
            />
          </div>
          <div class="about-intro">
            <h1>{{ displayName }}</h1>
            <p v-if="site.settings.bio" class="about-bio">{{ site.settings.bio }}</p>
            <ul v-if="activeLinks.length" class="about-links" aria-label="社交链接">
              <li v-for="(link, index) in activeLinks" :key="`${link.label}-${index}`">
                <a class="text-link" v-bind="linkAttrs(link.url)">
                  <PlatformIcon :label="link.label" />
                  {{ link.label }}
                </a>
              </li>
            </ul>
          </div>
        </header>

        <div v-if="runningDays || auth.isAuthenticated" v-reveal="1" class="about-facts">
          <p v-if="runningDays">
            小站已经运行 <strong>{{ runningDays }}</strong> 天
          </p>
          <RouterLink v-if="auth.isAuthenticated" class="text-link" to="/photos">
            看看照片墙
            <AppIcon name="arrow-right" :size="16" />
          </RouterLink>
        </div>

        <ArticleBody
          v-if="aboutHtml"
          v-reveal="2"
          class="about-body"
          :html="aboutHtml"
          :scroller="scroller"
        />
        <EmptyState
          v-else-if="auth.isAdmin"
          class="about-body"
          compact
          title="还没有写关于内容"
          text="可以在后台的“站点设置”中补充。"
        >
          <RouterLink class="btn btn-secondary" to="/admin/settings">去填写</RouterLink>
        </EmptyState>
        <p v-else class="about-body about-empty">这里还没有更多介绍，先随便逛逛吧。</p>
      </template>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import ArticleBody from '../../components/ArticleBody.vue'
import ArticleSkeleton from '../../components/ArticleSkeleton.vue'
import LoadError from '../../components/LoadError.vue'
import PlatformIcon from '../../components/PlatformIcon.vue'
import AppIcon from '../../components/ui/AppIcon.vue'
import EmptyState from '../../components/ui/EmptyState.vue'
import InitialAvatar from '../../components/ui/InitialAvatar.vue'
import { useAuthStore } from '../../stores/auth.js'
import { useSiteStore } from '../../stores/site.js'
import { linkAttrs, safeHref } from '../../utils/links.js'
import { renderMarkdownWithToc } from '../../utils/markdown.js'
import { mediaUrl } from '../../utils/media.js'

const auth = useAuthStore()
const site = useSiteStore()
const scroller = ref(null)

const displayName = computed(() => site.settings.display_name || site.siteTitle)
const activeLinks = computed(() =>
  (site.settings.social_links || []).filter(
    (link) => link.label && safeHref(link.url)
  )
)
const aboutHtml = computed(
  () => renderMarkdownWithToc(site.settings.about_markdown).html
)
const runningDays = computed(() => {
  const start = new Date(site.settings.started_at || NaN).getTime()
  return Number.isNaN(start) ? 0 : Math.max(0, Math.floor((Date.now() - start) / 86400000))
})

onMounted(() => site.ensureLoaded())
</script>

<style scoped>
.about {
  max-width: 820px;
}
.about-head {
  display: flex;
  align-items: center;
  gap: var(--sp-6);
}
.about-portrait {
  --avatar-size: 144px;
  flex: none;
  border-radius: 50%;
  box-shadow: 0 14px 32px rgba(4, 7, 18, 0.45);
}
.about-portrait-skeleton {
  flex: none;
  width: 144px;
  height: 144px;
  border-radius: 50%;
}
.about-intro {
  flex: 1;
  min-width: 0;
}
.about-intro h1 {
  font-size: var(--fs-2xl);
  overflow-wrap: anywhere;
}
.about-bio {
  margin-top: var(--sp-2);
  color: var(--text-2);
  font-size: var(--fs-md);
  overflow-wrap: anywhere;
}
.about-links {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2) var(--sp-5);
  margin: var(--sp-4) 0 0;
  padding: 0;
  list-style: none;
}
.about-links .text-link {
  gap: var(--sp-2);
  overflow-wrap: anywhere;
}
.about-facts {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-2) var(--sp-5);
  margin-top: var(--sp-6);
  padding: var(--sp-4) 0;
  border-block: 1px solid var(--line);
  color: var(--text-2);
  font-size: 14px;
}
.about-facts strong {
  color: var(--text-1);
  font-variant-numeric: tabular-nums;
}
.about-body {
  margin-top: var(--sp-7);
}
.about-body :deep(.markdown-body) {
  font-size: var(--fs-md);
  line-height: 1.9;
}
.about-empty {
  color: var(--text-3);
}
@media (max-width: 900px) {
  .about-links {
    gap: 0 var(--sp-5);
    margin-top: var(--sp-2);
  }
  .about-links .text-link,
  .about-facts .text-link {
    min-height: 44px;
  }
  .about-facts {
    padding: var(--sp-2) 0;
  }
}
@media (max-width: 600px) {
  .about-head {
    align-items: flex-start;
    flex-direction: column;
    gap: var(--sp-4);
  }
  .about-portrait {
    --avatar-size: 104px;
  }
  .about-portrait-skeleton {
    width: 104px;
    height: 104px;
  }
  .about-intro {
    align-self: stretch;
  }
  .about-facts {
    margin-top: var(--sp-5);
  }
  .about-body {
    margin-top: var(--sp-6);
  }
  .about-body :deep(.markdown-body) {
    font-size: 16px;
  }
}
</style>
