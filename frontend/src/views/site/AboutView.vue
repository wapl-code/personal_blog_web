<template>
  <section ref="scroller" class="about-page">
    <div class="about-inner">
      <header class="about-head">
        <p class="about-kicker">
          {{ site.settings.subtitle || 'WAPL · ABOUT' }}
        </p>
        <h1>关于</h1>
        <p class="about-lead">关于我，以及这个站点的一些记录。</p>
      </header>

      <div class="about-grid">
        <aside v-tilt="12" v-reveal class="about-profile liquid-glass">
          <div class="about-sky" aria-hidden="true"></div>
          <div class="about-avatar-wrap">
            <img
              :src="avatarFailed ? '/avatar.jpg' : mediaUrl(site.settings.avatar_url, 400)"
              :alt="site.settings.display_name"
              width="128"
              height="128"
              decoding="async"
              @error="avatarFailed = true"
            />
          </div>
          <h2>{{ site.settings.display_name }}</h2>
          <p class="about-bio">{{ site.settings.bio }}</p>
          <div v-if="activeLinks.length" class="about-links">
            <a
              v-for="(link, index) in activeLinks"
              :key="`${link.label}-${index}`"
              v-bind="linkAttrs(link.url)"
            >
              <PlatformIcon :label="link.label" />
              {{ link.label }}
            </a>
          </div>
          <p v-if="runningDays" class="about-days">
            小站已经运行 <strong>{{ runningDays }}</strong> 天
          </p>
          <RouterLink v-if="auth.isAuthenticated" to="/photos" class="about-photo-link">
            看看照片墙
            <span aria-hidden="true">→</span>
          </RouterLink>
        </aside>

        <!-- 长文不倾斜，只保留跟随鼠标的高光，避免阅读时文字晃动。 -->
        <article v-tilt="0" v-reveal="1" class="about-content liquid-glass">
          <p class="about-content-kicker">A FEW WORDS</p>
          <LoadError
            v-if="!site.loaded && site.error"
            :message="site.error"
            @retry="site.ensureLoaded()"
          />
          <p v-else-if="!site.loaded" class="about-empty" role="status">正在读取……</p>
          <ArticleBody v-else-if="aboutHtml" :html="aboutHtml" :scroller="scroller" />
          <p v-else class="about-empty">
            这里还没有填写关于内容，可以在后台的“站点设置”中补充。
          </p>
        </article>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import ArticleBody from '../../components/ArticleBody.vue'
import LoadError from '../../components/LoadError.vue'
import PlatformIcon from '../../components/PlatformIcon.vue'
import { useAuthStore } from '../../stores/auth.js'
import { useSiteStore } from '../../stores/site.js'
import { linkAttrs, safeHref } from '../../utils/links.js'
import { renderMarkdownWithToc } from '../../utils/markdown.js'
import { mediaUrl } from '../../utils/media.js'

const auth = useAuthStore()
const site = useSiteStore()
const scroller = ref(null)
const avatarFailed = ref(false)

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
.about-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.about-inner {
  display: flex;
  flex-direction: column;
  gap: 24px;
  max-width: 1180px;
  margin: 0 auto;
}
.about-head {
  color: #fff;
  text-shadow: 0 2px 18px rgba(4, 12, 32, 0.45);
}
.about-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.78);
  font-size: 11px;
  letter-spacing: 3px;
}
.about-head h1 {
  margin: 0 0 10px;
  font-size: 38px;
  line-height: 1.25;
}
.about-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.88);
  font-size: 14px;
  line-height: 1.7;
}
.about-grid {
  display: grid;
  grid-template-columns: minmax(260px, 330px) minmax(0, 1fr);
  gap: 20px;
}
.about-profile,
.about-content {
  border-radius: 28px;
  color: var(--glass-text);
}
.about-profile {
  display: flex;
  flex-direction: column;
  align-items: center;
  align-self: start;
  padding: 0 26px 30px;
  text-align: center;
}
/* 头像上方的一小片夜空，与背景的极光呼应。 */
.about-sky {
  align-self: stretch;
  height: 118px;
  margin: 0 -26px;
  background:
    radial-gradient(1.5px 1.5px at 14% 32%, #fff, transparent),
    radial-gradient(1.5px 1.5px at 30% 66%, rgba(255, 255, 255, 0.8), transparent),
    radial-gradient(2px 2px at 46% 22%, #fff, transparent),
    radial-gradient(1.5px 1.5px at 63% 52%, rgba(255, 255, 255, 0.85), transparent),
    radial-gradient(2px 2px at 78% 28%, #fff, transparent),
    radial-gradient(1.5px 1.5px at 90% 64%, rgba(255, 255, 255, 0.8), transparent),
    radial-gradient(90% 120% at 12% 100%, rgba(94, 234, 212, 0.7), transparent 60%),
    radial-gradient(90% 130% at 88% 0%, rgba(240, 171, 252, 0.75), transparent 62%),
    linear-gradient(115deg, #1e3a8a, #4f46e5 55%, #7c3aed);
  -webkit-mask: linear-gradient(#000 55%, transparent);
  mask: linear-gradient(#000 55%, transparent);
}
.about-avatar-wrap {
  position: relative;
  width: 124px;
  height: 124px;
  margin-top: -64px;
  padding: 5px;
  border-radius: 50%;
}
.about-avatar-wrap::before {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: conic-gradient(#7dd3fc, #c4b5fd, #f9a8d4, #fde68a, #7dd3fc);
  box-shadow: 0 14px 34px rgba(30, 41, 99, 0.34);
  content: '';
  animation: about-ring 14s linear infinite;
}
@keyframes about-ring {
  to {
    transform: rotate(360deg);
  }
}
.about-avatar-wrap img {
  position: relative;
  display: block;
  box-sizing: border-box;
  width: 100%;
  height: 100%;
  border: 3px solid #fff;
  border-radius: 50%;
  object-fit: cover;
}
.about-profile h2 {
  margin: 16px 0 6px;
  font-size: 28px;
  line-height: 1.2;
}
.about-bio {
  margin: 0;
  color: var(--glass-text);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
}
.about-links {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 18px;
}
.about-links a {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  border: 1px solid rgba(255, 255, 255, 0.7);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.5);
  color: var(--glass-text);
  font-size: 13px;
  text-decoration: none;
  transition: background 0.3s ease, transform 0.4s var(--ease-spring);
}
.about-links a :deep(svg) {
  width: 15px;
  height: 15px;
}
.about-links a:hover {
  background: #fff;
  transform: translateY(-3px);
}
.about-days {
  align-self: stretch;
  margin: 22px 0 0;
  padding-top: 18px;
  border-top: 1px solid rgba(18, 38, 63, 0.13);
  color: var(--glass-muted);
  font-size: 13px;
}
.about-days strong {
  margin: 0 2px;
  color: var(--glass-accent);
  font-family: var(--font-mono);
  font-size: 18px;
}
.about-photo-link {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-top: 16px;
  color: var(--glass-link);
  font-size: 14px;
  font-weight: var(--font-weight-ui);
  text-decoration: none;
}
.about-photo-link span {
  transition: transform 0.45s var(--ease-spring);
}
.about-photo-link:hover span {
  transform: translateX(6px);
}
.about-links a:focus-visible,
.about-photo-link:focus-visible {
  outline: 2px solid var(--glass-link);
  outline-offset: 3px;
}
.about-content {
  min-width: 0;
  padding: 38px 42px;
}
.about-content-kicker {
  display: flex;
  align-items: center;
  gap: 16px;
  margin: 0 0 22px;
  color: var(--glass-muted);
  font-size: 11px;
  letter-spacing: 3px;
}
.about-content-kicker::after {
  flex: 1;
  height: 1px;
  background: linear-gradient(90deg, rgba(18, 38, 63, 0.24), transparent);
  content: '';
}
.about-content :deep(.markdown-body) {
  color: var(--glass-text);
  font-size: 16px;
  line-height: 1.9;
}
.about-empty {
  margin: 0;
  color: var(--glass-text);
  font-size: 15px;
  line-height: var(--body-line-height);
}
@media (max-width: 900px) {
  .about-page {
    padding: 24px 20px;
  }
  .about-head h1 {
    font-size: 34px;
  }
  .about-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .about-profile {
    align-self: stretch;
  }
  .about-content {
    padding: 26px 24px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .about-avatar-wrap::before {
    animation: none;
  }
  .about-links a,
  .about-photo-link span {
    transition: none;
  }
  .about-links a:hover,
  .about-photo-link:hover span {
    transform: none;
  }
}
</style>
