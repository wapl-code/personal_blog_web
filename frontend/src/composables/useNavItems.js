import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'
import { useSiteStore } from '../stores/site.js'

// section 对应可公开的栏目；没有 section 的只对登录用户显示。
const NAV_ITEMS = [
  { label: '首页', to: '/', icon: 'home', section: 'any' },
  { label: '文章', to: '/posts', icon: 'post', section: 'posts' },
  { label: '项目', to: '/projects', icon: 'project', section: 'projects' },
  { label: '动态', to: '/moments', icon: 'moment' },
  { label: '音乐', to: '/music', icon: 'music' },
  { label: '照片墙', to: '/photos', icon: 'photo' },
  { label: '关于', to: '/about', icon: 'user', section: 'about' },
  { label: '留言', to: '/guestbook', icon: 'message' },
  { label: '设置', to: '/settings', icon: 'settings' }
]

/** 当前访客能看到的导航项，侧栏和手机底部栏共用。 */
export function useNavItems() {
  const route = useRoute()
  const authStore = useAuthStore()
  const siteStore = useSiteStore()

  const items = computed(() =>
    NAV_ITEMS.filter(
      (item) =>
        authStore.isAuthenticated || (item.section && siteStore.canRead(item.section))
    )
  )

  /** 详情页也算在所属栏目里。 */
  function isActive(item) {
    if (item.to === '/') return route.path === '/'
    return route.path === item.to || route.path.startsWith(`${item.to}/`)
  }

  return { items, isActive }
}
