import { createApp, watch } from 'vue'
import { createPinia } from 'pinia'
import '@fontsource/inter/latin-400.css'
import '@fontsource/inter/latin-500.css'
import '@fontsource/inter/latin-600.css'
import '@fontsource/jetbrains-mono/latin-400.css'
import '@fontsource/jetbrains-mono/latin-500.css'
import '@fontsource/jetbrains-mono/latin-600.css'
import App from './App.vue'
import { dock } from './directives/dock.js'
import { fluid } from './directives/fluid.js'
import { liquid } from './directives/liquid.js'
import { reveal } from './directives/reveal.js'
import { tilt } from './directives/tilt.js'
import router from './router/index.js'
import { installRecovery, reportFailure } from './router/recovery.js'
import { installSession } from './router/session.js'
import { installViewTransition } from './router/viewTransition.js'
import { useSiteStore } from './stores/site.js'
import { installMagnet } from './utils/magnet.js'
import { installMotion } from './utils/motion.js'
import './styles/tokens.css'
import './styles/base.css'
import './styles/ui.css'
import './styles/glass.css'
import './styles/motion.css'
import './styles/markdown.css'
import './styles/auth.css'

installMotion()
installMagnet()
const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.directive('reveal', reveal)
app.directive('tilt', tilt)
app.directive('liquid', liquid)
app.directive('fluid', fluid)
app.directive('dock', dock)

// 组件初始化或渲染出错时页面会缺失内容，需要告诉用户；其余错误只记录。
// 生产构建中 info 是错误代码链接，末尾 0 和 1 分别对应 setup 和 render。
const BROKEN_VIEW = /(?:#runtime-[01]|setup function|render function)$/
app.config.errorHandler = (error, _instance, info) => {
  console.error(error)
  if (BROKEN_VIEW.test(info)) {
    reportFailure('页面显示出错了，请刷新后重试。')
  }
}

installRecovery(router)
installSession(router)
installViewTransition(router)
app.use(router)

const siteStore = useSiteStore(pinia)
watch(
  () => siteStore.siteTitle,
  (title, previous) => {
    const suffix = ` · ${previous}`
    if (document.title === previous) {
      document.title = title
    } else if (document.title.endsWith(suffix)) {
      document.title = `${document.title.slice(0, -suffix.length)} · ${title}`
    }
  }
)

app.mount('#app')

// 中文字体的规则表较大，单独加载，不阻塞首屏；失败时使用系统字体。
import('misans/lib/Normal/MiSansVF.min.css')
  .then(() => document.fonts.load("330 15px 'MiSans VF'", '的'))
  .then((fonts) => {
    // 字重按字体调整，见 styles/tokens.css。
    if (fonts.length) document.documentElement.dataset.font = 'misans'
  })
  .catch(() => {})
