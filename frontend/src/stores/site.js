import { ref } from 'vue'
import { defineStore } from 'pinia'
import { getSite } from '../api/site.js'
import { siteConfig } from '../config/site.js'

const DEFAULT_ABOUT =
  '这里是关于页面。\n\n' +
  '你可以在后台的「站点设置」中填写个人介绍、联系方式和社交链接。'

const fallbackSettings = {
  title: 'wapl 的小站',
  subtitle: 'WAPL · ORBIT LOG',
  display_name: 'wapl',
  bio: '一个穷逼',
  avatar_url: '/avatar.jpg',
  started_at: siteConfig.startedAt,
  social_links: [
    { label: 'GitHub', url: '' },
    { label: 'Gitee', url: '' },
    { label: '邮箱', url: '' },
    { label: 'QQ', url: '' }
  ],
  footer_links: siteConfig.footerLinks,
  status_badges: siteConfig.statusBadges,
  about_markdown: DEFAULT_ABOUT
}

function cloneFallback() {
  return {
    ...fallbackSettings,
    social_links: fallbackSettings.social_links.map((link) => ({ ...link })),
    footer_links: fallbackSettings.footer_links.map((link) => ({ ...link })),
    status_badges: fallbackSettings.status_badges.map((badge) => ({ ...badge }))
  }
}

export const useSiteStore = defineStore('site', () => {
  const settings = ref(cloneFallback())
  const loaded = ref(false)
  const loading = ref(false)
  const error = ref('')
  let loadPromise = null

  function applySettings(data) {
    const fallback = cloneFallback()
    settings.value = {
      ...fallback,
      ...data,
      social_links: Array.isArray(data?.social_links)
        ? data.social_links
        : fallback.social_links,
      footer_links: Array.isArray(data?.footer_links)
        ? data.footer_links
        : fallback.footer_links,
      status_badges: Array.isArray(data?.status_badges)
        ? data.status_badges
        : fallback.status_badges
    }
    loaded.value = true
  }

  async function load() {
    loading.value = true
    error.value = ''
    try {
      applySettings(await getSite())
    } catch (exception) {
      if (exception?.status !== 401) {
        error.value = exception?.message || '站点信息加载失败'
      }
    } finally {
      loading.value = false
    }
  }

  function ensureLoaded() {
    if (loaded.value) return Promise.resolve()
    if (!loadPromise) {
      loadPromise = load().finally(() => {
        loadPromise = null
      })
    }
    return loadPromise
  }

  return {
    settings,
    loaded,
    loading,
    error,
    ensureLoaded,
    applySettings
  }
})
