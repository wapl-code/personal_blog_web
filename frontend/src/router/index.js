import { createRouter, createWebHistory } from 'vue-router'

import HomePanel from '../components/HomePanel.vue'
import AdminLayout from '../layouts/AdminLayout.vue'
import AuthLayout from '../layouts/AuthLayout.vue'
import SiteLayout from '../layouts/SiteLayout.vue'
import { useAuthStore } from '../stores/auth.js'
import AdminOverviewView from '../views/admin/AdminOverviewView.vue'
import AdminPlaceholderView from '../views/admin/AdminPlaceholderView.vue'
import ForgotPasswordView from '../views/auth/ForgotPasswordView.vue'
import LoginView from '../views/auth/LoginView.vue'
import RegisterView from '../views/auth/RegisterView.vue'
import SiteMessageView from '../views/site/SiteMessageView.vue'

const routes = [
  {
    path: '/login',
    component: AuthLayout,
    meta: { guestOnly: true, title: '登录' },
    children: [
      {
        path: '',
        name: 'login',
        component: LoginView,
        meta: { say: '来了？先报个名字。' }
      }
    ]
  },
  {
    path: '/register',
    component: AuthLayout,
    meta: { guestOnly: true, title: '注册' },
    children: [
      {
        path: '',
        name: 'register',
        component: RegisterView,
        meta: { say: '新面孔？那先登记一下。' }
      }
    ]
  },
  {
    path: '/forgot-password',
    component: AuthLayout,
    meta: { guestOnly: true, title: '找回密码' },
    children: [
      {
        path: '',
        name: 'forgot-password',
        component: ForgotPasswordView,
        meta: { say: '暗号忘了？邮箱还认得你。' }
      }
    ]
  },
  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAuth: true, requiresAdmin: true },
    children: [
      {
        path: '',
        name: 'admin-overview',
        component: AdminOverviewView,
        meta: { title: '后台概览' }
      },
      {
        path: 'posts',
        name: 'admin-posts',
        component: AdminPlaceholderView,
        meta: { title: '文章管理', description: '文章列表、编辑器和发布流程将在内容模块阶段接入。' }
      },
      {
        path: 'projects',
        name: 'admin-projects',
        component: AdminPlaceholderView,
        meta: { title: '项目管理', description: '这里将维护项目展示、链接和排序。' }
      },
      {
        path: 'moments',
        name: 'admin-moments',
        component: AdminPlaceholderView,
        meta: { title: '动态管理', description: '这里将维护短动态和图片内容。' }
      },
      {
        path: 'guestbook',
        name: 'admin-guestbook',
        component: AdminPlaceholderView,
        meta: { title: '留言管理', description: '这里将处理留言审核、回复和删除。' }
      },
      {
        path: 'settings',
        name: 'admin-settings',
        component: AdminPlaceholderView,
        meta: { title: '站点设置', description: '这里将维护站点标题、资料和社交链接。' }
      },
      {
        path: ':pathMatch(.*)*',
        name: 'admin-not-found',
        component: AdminPlaceholderView,
        meta: { title: '页面不存在', description: '这个后台页面不存在，请从左侧导航重新进入。' }
      }
    ]
  },
  {
    path: '/',
    component: SiteLayout,
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'home',
        component: HomePanel,
        meta: { title: '首页' }
      },
      {
        path: 'posts',
        name: 'posts',
        component: SiteMessageView,
        meta: { title: '文章', description: '文章列表将在内容模块阶段接入。' }
      },
      {
        path: 'posts/:slug',
        name: 'post-detail',
        component: SiteMessageView,
        meta: { title: '文章', description: '单篇文章的内容会显示在这里。' }
      },
      {
        path: 'projects',
        name: 'projects',
        component: SiteMessageView,
        meta: { title: '项目', description: '项目与作品展示将在后续阶段接入。' }
      },
      {
        path: 'projects/:slug',
        name: 'project-detail',
        component: SiteMessageView,
        meta: { title: '项目', description: '单个项目的介绍会显示在这里。' }
      },
      {
        path: 'moments',
        name: 'moments',
        component: SiteMessageView,
        meta: { title: '动态', description: '短动态和生活记录将在后续阶段接入。' }
      },
      {
        path: 'about',
        name: 'about',
        component: SiteMessageView,
        meta: { title: '关于', description: '个人介绍、联系方式和友链会显示在这里。' }
      },
      {
        path: 'guestbook',
        name: 'guestbook',
        component: SiteMessageView,
        meta: { title: '留言', description: '留言功能将在后续阶段接入。' }
      },
      {
        path: 'forbidden',
        name: 'forbidden',
        component: SiteMessageView,
        meta: {
          title: '无权限',
          description: '这个页面需要管理员身份才能访问。',
          backHome: true
        }
      },
      {
        path: ':pathMatch(.*)*',
        name: 'not-found',
        component: SiteMessageView,
        meta: {
          title: '页面不存在',
          description: '这里什么也没有，也许地址写错了。',
          backHome: true
        }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
})

router.beforeEach(async (to) => {
  const authStore = useAuthStore()
  await authStore.ensureInitialized()

  if (to.meta.guestOnly && authStore.isAuthenticated) {
    return { name: 'home' }
  }
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.requiresAdmin && !authStore.isAdmin) {
    return { name: 'forbidden' }
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · wapl 的小站` : 'wapl 的小站'
})

export default router
