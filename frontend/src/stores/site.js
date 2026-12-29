import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { errorMessage } from '../api/http.js'
import { getPublicSite, getSite } from '../api/site.js'
import { DEFAULT_AVATAR_URL, DEFAULT_SITE_TITLE } from '../config/site.js'
import { useAuthStore } from './auth.js'

// 加载完成前保持空白，不把示例内容当作站长的真实资料显示。
function emptySettings() {
  return {
    title: '',
    subtitle: '',
    display_name: '',
    bio: '',
    avatar_url: DEFAULT_AVATAR_URL,
    started_at: '',
    social_links: [],
    footer_links: [],
    status_badges: [],
    about_markdown: '',
    login_intro: '',
    public_sections: [],
    version: null
  }
}

// 读取失败时按全部关闭处理；是否允许注册由服务器最终判断。
function closedPublicInfo() {
  return {
    title: '',
    display_name: '',
    login_intro: '',
    public_sections: [],
    registration_enabled: true
  }
}

const asList = (value) => (Array.isArray(value) ? value : [])

export const useSiteStore = defineStore('site', () => {
  const settings = ref(emptySettings())
  const loaded = ref(false)
  const loading = ref(false)
  const error = ref('')
  const publicInfo = ref(closedPublicInfo())
  const publicLoaded = ref(false)
  let loadPromise = null
  let publicPromise = null
  // 会话变化时加一，之前发出的请求返回后不再写入。
  let generation = 0
  let publicGeneration = 0

  const siteTitle = computed(
    () => settings.value.title || publicInfo.value.title || DEFAULT_SITE_TITLE
  )

  function applySettings(data) {
    settings.value = {
      ...emptySettings(),
      ...data,
      social_links: asList(data?.social_links),
      footer_links: asList(data?.footer_links),
      status_badges: asList(data?.status_badges),
      public_sections: asList(data?.public_sections)
    }
    loaded.value = true
    error.value = ''
  }

  async function load() {
    const current = generation
    loading.value = true
    error.value = ''
    try {
      const data = await getSite()
      if (current === generation) applySettings(data)
    } catch (exception) {
      if (current === generation) {
        error.value = errorMessage(exception, '站点信息加载失败，请稍后再试')
      }
    } finally {
      if (current === generation) loading.value = false
    }
  }

  /** 读取站点设置；失败后再次调用会重新请求。 */
  function ensureLoaded() {
    if (loaded.value) return Promise.resolve()
    if (!loadPromise) {
      const promise = load().finally(() => {
        if (loadPromise === promise) loadPromise = null
      })
      loadPromise = promise
    }
    return loadPromise
  }

  async function loadPublic() {
    const current = publicGeneration
    try {
      const data = await getPublicSite()
      if (current !== publicGeneration) return
      publicInfo.value = {
        ...closedPublicInfo(),
        ...data,
        public_sections: asList(data?.public_sections)
      }
      publicLoaded.value = true
    } catch {
      if (current !== publicGeneration) return
      publicInfo.value = closedPublicInfo()
      publicLoaded.value = false
    }
  }

  /** 重新读取登录前可见的信息，例如公开栏目可能刚被关闭。 */
  function refreshPublic() {
    if (!publicPromise) {
      const promise = loadPublic().finally(() => {
        if (publicPromise === promise) publicPromise = null
      })
      publicPromise = promise
    }
    return publicPromise
  }

  function ensurePublicLoaded() {
    return publicLoaded.value ? Promise.resolve() : refreshPublic()
  }

  /** 登录用户可读全部栏目；访客只能读公开栏目，'any' 表示至少公开了一个。 */
  function canRead(section) {
    if (useAuthStore().isAuthenticated) return true
    const open = publicInfo.value.public_sections
    return section === 'any' ? open.length > 0 : open.includes(section)
  }

  function reset({ keepPublic = false } = {}) {
    generation += 1
    loadPromise = null
    settings.value = emptySettings()
    loaded.value = false
    loading.value = false
    error.value = ''
    if (keepPublic) return
    publicGeneration += 1
    publicPromise = null
    publicInfo.value = closedPublicInfo()
    publicLoaded.value = false
  }

  return {
    settings,
    loaded,
    loading,
    error,
    publicInfo,
    publicLoaded,
    siteTitle,
    ensureLoaded,
    ensurePublicLoaded,
    refreshPublic,
    applySettings,
    canRead,
    reset
  }
})
