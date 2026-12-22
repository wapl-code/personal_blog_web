import { createApp, watch } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import { tilt } from './directives/tilt.js'
import { setUnauthorizedHandler } from './api/http.js'
import router from './router/index.js'
import { useAuthStore } from './stores/auth.js'
import { useSiteStore } from './stores/site.js'
import './styles/auth.css'
import './styles/markdown.css'
import './styles/liquid-glass.css'
import './styles/misans.css'
import './styles/typography.css'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.directive('tilt', tilt)

const authStore = useAuthStore(pinia)
const siteStore = useSiteStore(pinia)
setUnauthorizedHandler(() => {
  const current = router.currentRoute.value
  authStore.clearSession()
  if (current.meta.requiresAuth) {
    router.replace({ name: 'login', query: { redirect: current.fullPath } })
  }
})

app.use(router)

let previousSiteTitle = siteStore.settings.title || 'wapl 的小站'
watch(
  () => siteStore.settings.title,
  (title) => {
    const nextTitle = title || 'wapl 的小站'
    const previousSuffix = ` · ${previousSiteTitle}`
    if (document.title === previousSiteTitle) {
      document.title = nextTitle
    } else if (document.title.endsWith(previousSuffix)) {
      document.title =
        document.title.slice(0, -previousSuffix.length) + ` · ${nextTitle}`
    }
    previousSiteTitle = nextTitle
  }
)

app.mount('#app')
