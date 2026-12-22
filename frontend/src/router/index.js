import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '../stores/auth.js'
import { useSiteStore } from '../stores/site.js'

const HomePanel = () => import('../components/HomePanel.vue')
const AdminLayout = () => import('../layouts/AdminLayout.vue')
const AuthLayout = () => import('../layouts/AuthLayout.vue')
const SiteLayout = () => import('../layouts/SiteLayout.vue')
const AdminPostEditorView = () => import('../views/admin/AdminPostEditorView.vue')
const AdminPostsView = () => import('../views/admin/AdminPostsView.vue')
const AdminOverviewView = () => import('../views/admin/AdminOverviewView.vue')
const AdminMediaView = () => import('../views/admin/AdminMediaView.vue')
const AdminGuestbookView = () => import('../views/admin/AdminGuestbookView.vue')
const AdminMomentEditorView = () =>
  import('../views/admin/AdminMomentEditorView.vue')
const AdminMomentsView = () => import('../views/admin/AdminMomentsView.vue')
const AdminPhotoWallView = () => import('../views/admin/AdminPhotoWallView.vue')
const AdminPlaceholderView = () =>
  import('../views/admin/AdminPlaceholderView.vue')
const AdminProjectEditorView = () =>
  import('../views/admin/AdminProjectEditorView.vue')
const AdminProjectsView = () => import('../views/admin/AdminProjectsView.vue')
const AdminSettingsView = () => import('../views/admin/AdminSettingsView.vue')
const ForgotPasswordView = () => import('../views/auth/ForgotPasswordView.vue')
const GuestbookView = () => import('../views/site/GuestbookView.vue')
const LoginView = () => import('../views/auth/LoginView.vue')
const RegisterView = () => import('../views/auth/RegisterView.vue')
const PostDetailView = () => import('../views/site/PostDetailView.vue')
const PostListView = () => import('../views/site/PostListView.vue')
const MomentListView = () => import('../views/site/MomentListView.vue')
const ProjectDetailView = () => import('../views/site/ProjectDetailView.vue')
const ProjectListView = () => import('../views/site/ProjectListView.vue')
const MusicView = () => import('../views/site/MusicView.vue')
const AboutView = () => import('../views/site/AboutView.vue')
const AccountSettingsView = () => import('../views/site/AccountSettingsView.vue')
const PhotoWallEntryView = () => import('../views/site/PhotoWallEntryView.vue')
const PhotoWallView = () => import('../views/site/PhotoWallView.vue')
const SiteMessageView = () => import('../views/site/SiteMessageView.vue')
const SecretLinkView = () => import('../views/site/SecretLinkView.vue')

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
