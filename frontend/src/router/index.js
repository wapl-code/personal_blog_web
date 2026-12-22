import { createRouter, createWebHistory } from 'vue-router'

import HomePanel from '../components/HomePanel.vue'
import AdminLayout from '../layouts/AdminLayout.vue'
import AuthLayout from '../layouts/AuthLayout.vue'
import SiteLayout from '../layouts/SiteLayout.vue'
import { useAuthStore } from '../stores/auth.js'
import { useSiteStore } from '../stores/site.js'
import AdminPostEditorView from '../views/admin/AdminPostEditorView.vue'
import AdminPostsView from '../views/admin/AdminPostsView.vue'
import AdminOverviewView from '../views/admin/AdminOverviewView.vue'
import AdminMediaView from '../views/admin/AdminMediaView.vue'
import AdminGuestbookView from '../views/admin/AdminGuestbookView.vue'
import AdminMomentEditorView from '../views/admin/AdminMomentEditorView.vue'
import AdminMomentsView from '../views/admin/AdminMomentsView.vue'
import AdminPhotoWallView from '../views/admin/AdminPhotoWallView.vue'
import AdminPlaceholderView from '../views/admin/AdminPlaceholderView.vue'
import AdminProjectEditorView from '../views/admin/AdminProjectEditorView.vue'
import AdminProjectsView from '../views/admin/AdminProjectsView.vue'
import AdminSettingsView from '../views/admin/AdminSettingsView.vue'
import ForgotPasswordView from '../views/auth/ForgotPasswordView.vue'
import GuestbookView from '../views/site/GuestbookView.vue'
import LoginView from '../views/auth/LoginView.vue'
import RegisterView from '../views/auth/RegisterView.vue'
import PostDetailView from '../views/site/PostDetailView.vue'
import PostListView from '../views/site/PostListView.vue'
import MomentListView from '../views/site/MomentListView.vue'
import ProjectDetailView from '../views/site/ProjectDetailView.vue'
import ProjectListView from '../views/site/ProjectListView.vue'
import MusicView from '../views/site/MusicView.vue'
import AboutView from '../views/site/AboutView.vue'
import AccountSettingsView from '../views/site/AccountSettingsView.vue'
import PhotoWallEntryView from '../views/site/PhotoWallEntryView.vue'
import PhotoWallView from '../views/site/PhotoWallView.vue'
import SiteMessageView from '../views/site/SiteMessageView.vue'
import SecretLinkView from '../views/site/SecretLinkView.vue'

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
        component: AdminPostsView,
        meta: { title: '文章管理' }
      },
      {
        path: 'posts/new',
        name: 'admin-post-new',
        component: AdminPostEditorView,
        meta: { title: '新建文章' }
      },
      {
        path: 'posts/:id/edit',
        name: 'admin-post-edit',
        component: AdminPostEditorView,
        meta: { title: '编辑文章' }
      },
      {
        path: 'projects',
        name: 'admin-projects',
        component: AdminProjectsView,
        meta: { title: '项目管理' }
      },
      {
        path: 'projects/new',
        name: 'admin-project-new',
        component: AdminProjectEditorView,
        meta: { title: '新建项目' }
      },
      {
        path: 'projects/:id/edit',
        name: 'admin-project-edit',
        component: AdminProjectEditorView,
        meta: { title: '编辑项目' }
      },
      {
        path: 'media',
        name: 'admin-media',
        component: AdminMediaView,
        meta: { title: '图库' }
      },
      {
        path: 'photo-wall',
        name: 'admin-photo-wall',
        component: AdminPhotoWallView,
        meta: { title: '照片墙' }
      },
      {
        path: 'moments',
        name: 'admin-moments',
        component: AdminMomentsView,
        meta: { title: '动态管理' }
      },
      {
        path: 'moments/new',
        name: 'admin-moment-new',
        component: AdminMomentEditorView,
        meta: { title: '新建动态' }
      },
      {
        path: 'moments/:id/edit',
        name: 'admin-moment-edit',
        component: AdminMomentEditorView,
        meta: { title: '编辑动态' }
      },
      {
        path: 'guestbook',
        name: 'admin-guestbook',
        component: AdminGuestbookView,
        meta: { title: '留言管理' }
      },
      {
        path: 'settings',
        name: 'admin-settings',
        component: AdminSettingsView,
        meta: { title: '站点设置' }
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
    path: '/photos/wall',
    name: 'photo-wall',
    component: PhotoWallView,
    meta: { requiresAuth: true, title: '照片墙' }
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
        component: PostListView,
        meta: { title: '文章' }
      },
      {
        path: 'posts/:slug',
        name: 'post-detail',
        component: PostDetailView,
        meta: { title: '文章' }
      },
      {
        path: 'projects',
        name: 'projects',
        component: ProjectListView,
        meta: { title: '项目' }
      },
      {
        path: 'projects/:slug',
        name: 'project-detail',
        component: ProjectDetailView,
        meta: { title: '项目' }
      },
      {
        path: 'moments',
        name: 'moments',
        component: MomentListView,
        meta: { title: '动态' }
      },
      {
        path: 'music',
        name: 'music',
        component: MusicView,
        meta: { title: '音乐' }
      },
      {
        path: 'photos',
        name: 'photos',
        component: PhotoWallEntryView,
        meta: {
          title: '照片墙',
          description: '在照片之间，慢慢走。'
        }
      },
      {
        path: 'about',
        name: 'about',
        component: AboutView,
        meta: { title: '关于' }
      },
      {
        path: 'guestbook',
        name: 'guestbook',
        component: GuestbookView,
        meta: { title: '留言' }
      },
      {
        path: 'settings',
        name: 'account-settings',
        component: AccountSettingsView,
        meta: { title: '设置' }
      },
      {
        path: 'links/:platform',
        name: 'secret-link',
        component: SecretLinkView,
        meta: { title: '暂时不透露' }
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
  const siteStore = useSiteStore()
  const base = siteStore.settings.title || 'wapl 的小站'
  document.title = to.meta.title ? `${to.meta.title} · ${base}` : base
})

export default router
