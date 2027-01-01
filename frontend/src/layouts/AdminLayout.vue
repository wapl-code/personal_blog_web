<template>
  <div class="admin-shell">
    <aside class="admin-aside">
      <RouterLink class="admin-brand" to="/admin">
        <img src="/dafeiyu-160.webp" alt="" width="32" height="32" decoding="async" />
        <strong>后台管理</strong>
      </RouterLink>

      <nav ref="nav" class="admin-nav" aria-label="后台导航">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="admin-nav-item"
          :class="{ active: isActive(item) }"
          :aria-current="isActive(item) ? 'page' : undefined"
        >
          <AppIcon :name="item.icon" />
          {{ item.label }}
          <span v-if="item.to === '/admin/guestbook' && pending.guestbook" class="admin-nav-count">
            {{ pending.guestbook }}<span class="visually-hidden"> 条待审核</span>
          </span>
        </RouterLink>
      </nav>

      <div class="admin-account">
        <InitialAvatar :name="accountName" :src="authStore.user?.avatar_url || ''" />
        <strong>{{ accountName }}</strong>
        <button
          type="button"
          class="icon-btn"
          :title="loggingOut ? '退出中…' : '退出登录'"
          aria-label="退出登录"
          :disabled="loggingOut"
          @click="handleLogout"
        >
          <AppIcon name="logout" />
        </button>
      </div>
    </aside>

    <div class="admin-body">
      <header class="admin-topbar">
        <h1>{{ route.meta.title || '后台管理' }}</h1>
        <RouterLink to="/" class="text-link">
          返回站点
          <AppIcon name="arrow-right" :size="16" />
        </RouterLink>
      </header>
      <main class="admin-content">
        <RouterView />
      </main>
    </div>

    <div class="admin-toast" role="status">
      <div v-if="adminNotice" class="notice">
        <span>{{ adminNotice.message }}</span>
        <button type="button" class="icon-btn" aria-label="关闭提示" @click="dismissNotice">
          <AppIcon name="close" :size="16" />
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppIcon from '../components/ui/AppIcon.vue'
import InitialAvatar from '../components/ui/InitialAvatar.vue'
import { useAuthStore } from '../stores/auth.js'
import { usePendingStore } from '../stores/pending.js'
import { adminNotice, dismissNotice } from '../views/admin/notice.js'
import '../styles/admin.css'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const pending = usePendingStore()
const loggingOut = ref(false)
const nav = ref(null)
const accountName = computed(() => authStore.user?.display_name || '管理员')

const navItems = [
  { label: '概览', icon: 'dashboard', to: '/admin', exact: true },
  { label: '文章', icon: 'post', to: '/admin/posts' },
  { label: '项目', icon: 'project', to: '/admin/projects' },
  { label: '图库', icon: 'photo', to: '/admin/media' },
  { label: '照片墙', icon: 'globe', to: '/admin/photo-wall' },
  { label: '动态', icon: 'moment', to: '/admin/moments' },
  { label: '留言', icon: 'message', to: '/admin/guestbook' },
  { label: '用户', icon: 'user', to: '/admin/users' },
  { label: '站点设置', icon: 'settings', to: '/admin/settings' }
]

function isActive(item) {
  if (item.exact) return route.path === item.to
  return route.path === item.to || route.path.startsWith(`${item.to}/`)
}

// 手机上导航横向滚动，让当前栏目保持可见。
function showActiveItem() {
  nav.value?.querySelector('.active')?.scrollIntoView({ block: 'nearest', inline: 'center' })
}
onMounted(() => {
  showActiveItem()
  void pending.refresh()
})
watch(() => route.path, showActiveItem, { flush: 'post' })

async function handleLogout() {
  if (loggingOut.value) return
  loggingOut.value = true
  try {
    await authStore.logout()
    await router.replace({ name: 'login' })
  } catch (error) {
    window.alert(error?.message || '退出失败，请稍后重试')
  } finally {
    loggingOut.value = false
  }
}
</script>

<style scoped>
.admin-shell {
  display: flex;
  height: 100vh;
  height: 100dvh;
  overflow: hidden;
  background: var(--canvas);
}
.admin-aside {
  display: flex;
  flex: none;
  flex-direction: column;
  width: 216px;
  padding: var(--sp-5) var(--sp-3) var(--sp-4);
  border-right: 1px solid var(--line);
  background: var(--surface-1);
}
.admin-brand {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin-bottom: var(--sp-5);
  padding: 0 var(--sp-2);
  border-radius: var(--r-md);
  color: var(--text-1);
  text-decoration: none;
}
.admin-brand img {
  border-radius: 8px;
}
.admin-nav {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-height: 0;
  overflow-y: auto;
}
.admin-nav-item {
  display: flex;
  flex: none;
  align-items: center;
  gap: var(--sp-3);
  height: 40px;
  padding: 0 var(--sp-3);
  border-radius: var(--r-md);
  color: var(--text-2);
  font-size: 14px;
  font-weight: var(--fw-medium);
  text-decoration: none;
  white-space: nowrap;
  transition: background var(--dur-1) ease, color var(--dur-1) ease;
}
.admin-nav-item:hover {
  background: rgba(255, 255, 255, 0.05);
  color: var(--text-1);
}
.admin-nav-item.active {
  background: rgba(255, 255, 255, 0.07);
  color: var(--text-1);
}
.admin-nav-item.active .app-icon {
  color: var(--accent);
}
.admin-nav-item:focus-visible {
  outline-offset: -2px;
}
.admin-nav-count {
  margin-left: auto;
  min-width: 20px;
  padding: 0 6px;
  border-radius: var(--r-full);
  background: var(--accent-soft);
  color: var(--accent);
  font-size: var(--fs-xs);
  font-variant-numeric: tabular-nums;
  line-height: 20px;
  text-align: center;
}
.admin-toast {
  position: fixed;
  right: var(--sp-5);
  bottom: var(--sp-5);
  z-index: 100;
  max-width: calc(100vw - 2 * var(--sp-5));
}
.admin-toast .notice {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-1) var(--sp-1) var(--sp-1) var(--sp-4);
  background: var(--surface-solid);
  box-shadow: var(--shadow-pop);
  color: var(--text-1);
}
.admin-account {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-3) 0 0 var(--sp-3);
  border-top: 1px solid var(--line);
  --avatar-size: 28px;
}
.admin-account strong {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  font-size: 14px;
  font-weight: var(--fw-medium);
  text-overflow: ellipsis;
  white-space: nowrap;
}
.admin-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}
.admin-topbar {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-4);
  min-height: 72px;
  padding: 0 var(--sp-6);
  border-bottom: 1px solid var(--line);
}
.admin-topbar h1 {
  font-size: var(--fs-lg);
}
.admin-content {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--sp-5) var(--sp-6) var(--sp-8);
}
@media (max-width: 900px) {
  .admin-shell {
    flex-direction: column;
  }
  .admin-aside {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    width: 100%;
    padding: var(--sp-2) var(--sp-4) 0;
    border-right: none;
    border-bottom: 1px solid var(--line);
  }
  .admin-brand {
    margin-bottom: 0;
    padding: 0;
  }
  .admin-account {
    padding: 0;
    border-top: none;
  }
  .admin-account strong {
    display: none;
  }
  /* 导航占一整行，横向滚动。 */
  .admin-nav {
    grid-row: 2;
    grid-column: 1 / -1;
    flex-direction: row;
    margin: var(--sp-1) calc(-1 * var(--sp-4)) 0;
    padding: 0 var(--sp-3) var(--sp-2);
    overflow-x: auto;
    scrollbar-width: none;
  }
  .admin-nav-item {
    gap: var(--sp-2);
  }
  .admin-body {
    min-height: 0;
  }
  .admin-topbar {
    min-height: 56px;
    padding: 0 var(--sp-4);
    border-bottom: none;
  }
  .admin-content {
    padding: var(--sp-2) var(--sp-4) var(--sp-7);
  }
}
@media (prefers-reduced-motion: reduce) {
  .admin-nav-item {
    transition: none;
  }
}
</style>
