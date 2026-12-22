<template>
  <section class="about-page">
    <div class="about-inner">
      <header class="about-head">
        <p class="about-kicker">
          {{ site.settings.subtitle || 'WAPL · ABOUT' }}
        </p>
        <h1>关于</h1>
        <p class="about-lead">关于我，以及这个站点的一些记录。</p>
      </header>

      <div class="about-grid">
        <aside v-tilt="14" class="about-profile liquid-glass">
          <div class="about-avatar-wrap">
            <img
              :src="mediaUrl(site.settings.avatar_url, 400)"
              :alt="site.settings.display_name"
              width="128"
              height="128"
              decoding="async"
            />
          </div>
          <h2>{{ site.settings.display_name }}</h2>
          <p class="about-bio">{{ site.settings.bio }}</p>
          <div v-if="activeLinks.length" class="about-links">
            <a
              v-for="(link, index) in activeLinks"
              :key="`${link.label}-${index}`"
              :href="link.url"
              :target="isExternal(link.url) ? '_blank' : undefined"
              :rel="isExternal(link.url) ? 'noopener noreferrer' : undefined"
            >
              {{ link.label }}
            </a>
          </div>
          <RouterLink to="/photos" class="about-photo-link">
            看看照片墙
            <span aria-hidden="true">→</span>
          </RouterLink>
        </aside>

        <article v-tilt="14" class="about-content liquid-glass">
          <p class="about-content-kicker">A FEW WORDS</p>
          <div
            v-if="renderedAbout"
            class="markdown-body"
            v-html="renderedAbout"
          ></div>
          <p v-else class="about-empty">
            这里还没有填写关于内容，可以在后台的“站点设置”中补充。
          </p>
        </article>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useSiteStore } from '../../stores/site.js'
import { renderMarkdown } from '../../utils/markdown.js'
import { mediaUrl } from '../../utils/media.js'

const site = useSiteStore()

const activeLinks = computed(() =>
  (site.settings.social_links || []).filter(
    (link) => link.label && link.url
  )
)
const renderedAbout = computed(() =>
  renderMarkdown(site.settings.about_markdown || '')
)

function isExternal(url) {
  return /^https?:\/\//i.test(String(url || ''))
}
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
}
.about-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.68);
  font-size: 11px;
  letter-spacing: 3px;
}
.about-head h1 {
  margin: 0 0 10px;
  font-size: 34px;
}
.about-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.8);
  font-size: 14px;
  line-height: 1.7;
}
.about-grid {
  display: grid;
  grid-template-columns: minmax(260px, 330px) minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}
.about-profile,
.about-content {
  border-radius: 26px;
  color: #22344c;
}
.about-profile {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 30px 26px;
  text-align: center;
}
.about-avatar-wrap {
  width: 128px;
  height: 128px;
  padding: 4px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.72);
  box-shadow: 0 12px 28px rgba(18, 38, 63, 0.18);
}
.about-avatar-wrap img {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  object-fit: cover;
  display: block;
}
.about-profile h2 {
  margin: 18px 0 6px;
  font-size: 27px;
  line-height: 1.2;
}
.about-bio {
  margin: 0;
  color: var(--text-body);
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
  padding: 6px 12px;
  border: 1px solid rgba(18, 38, 63, 0.12);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.55);
  color: #22344c;
  font-size: 12px;
  text-decoration: none;
  transition: background 0.2s ease, transform 0.2s ease;
}
.about-links a:hover {
  background: #fff;
  transform: translateY(-1px);
}
.about-photo-link {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-top: 22px;
  color: #2563eb;
  font-size: 13px;
  text-decoration: none;
}
.about-photo-link:hover {
  text-decoration: underline;
}
.about-content {
  min-width: 0;
  padding: 30px 36px;
}
.about-content-kicker {
  margin: 0 0 16px;
  color: #6b86a6;
  font-size: 11px;
  letter-spacing: 3px;
}
.about-content .markdown-body {
  font-size: 15px;
}
.about-empty {
  margin: 0;
  color: var(--text-body);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
}
@media (max-width: 900px) {
  .about-page {
    padding: 24px 20px;
  }
  .about-grid {
    grid-template-columns: 1fr;
  }
  .about-content {
    padding: 24px;
  }
}
</style>
