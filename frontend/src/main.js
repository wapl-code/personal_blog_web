import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import { setUnauthorizedHandler } from './api/http.js'
import router from './router/index.js'
import { useAuthStore } from './stores/auth.js'
import './styles/auth.css'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)

const authStore = useAuthStore(pinia)
setUnauthorizedHandler(() => {
  const current = router.currentRoute.value
  authStore.clearSession()
  if (current.meta.requiresAuth) {
    router.replace({ name: 'login', query: { redirect: current.fullPath } })
  }
})

app.use(router)
app.mount('#app')
