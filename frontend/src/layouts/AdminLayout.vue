<template>
  <div class="admin-shell">
    <aside class="admin-aside">
      <RouterLink class="admin-brand" to="/admin">
        <span class="admin-brand-mark">W</span>
        <span>
          <strong>WAPL</strong>
          <small>后台管理</small>
        </span>
      </RouterLink>

      <nav class="admin-nav" aria-label="后台导航">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="admin-nav-item"
          :class="{ active: isActive(item) }"
        >
          {{ item.label }}
        </RouterLink>
      </nav>

      <div class="admin-account">
        <strong>{{ authStore.user?.display_name || '管理员' }}</strong>
        <span>{{ authStore.user?.email }}</span>
        <div class="admin-account-actions">
          <RouterLink to="/" class="admin-action-link">返回站点</RouterLink>
          <button
            type="button"
            class="admin-action-button"
            :disabled="loggingOut"
            @click="handleLogout"
          >
            {{ loggingOut ? '退出中…' : '退出登录' }}
          </button>
        </div>
      </div>
    </aside>

    <div class="admin-body">
      <header class="admin-topbar">
        <div>
          <p class="admin-kicker">WAPL ADMIN</p>
          <h1>{{ route.meta.title || '后台管理' }}</h1>
        </div>
        <RouterLink to="/" class="admin-back">查看站点</RouterLink>
      </header>
      <main class="admin-content">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const loggingOut = ref(false)

const navItems = [
  { label: '概览', to: '/admin', exact: true },
  { label: '文章', to: '/admin/posts' },
  { label: '项目', to: '/admin/projects' },
  { label: '图库', to: '/admin/media' },
  { label: '照片墙', to: '/admin/photo-wall' },
  { label: '动态', to: '/admin/moments' },
  { label: '留言', to: '/admin/guestbook' },
  { label: '站点设置', to: '/admin/settings' }
]

function isActive(item) {
  if (item.exact) return route.path === item.to
  return route.path === item.to || route.path.startsWith(`${item.to}/`)
}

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
  overflow: hidden;
  background: #eef3fa;
  color: #13223b;
}
.admin-aside {
  width: 240px;
  flex-shrink: 0;
  padding: 24px 18px;
  display: flex;
  flex-direction: column;
  gap: 26px;
  background: radial-gradient(circle at top left, #17345f, #071326 65%);
  color: #fff;
}
.admin-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  color: #fff;
  text-decoration: none;
}
.admin-brand-mark {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: linear-gradient(135deg, #38bdf8, #2563eb);
  font-size: 20px;
  font-weight: 600;
}
.admin-brand strong {
  display: block;
  font-size: 18px;
  letter-spacing: 2px;
}
.admin-brand small {
  display: block;
  margin-top: 2px;
  font-size: 11px;
  font-weight: var(--font-weight-ui);
  letter-spacing: 2px;
  color: #9bb6d8;
}
.admin-nav {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.admin-nav-item {
  padding: 11px 13px;
  border-radius: 9px;
  color: #b9cce4;
  font-size: 14px;
  font-weight: var(--font-weight-ui);
  letter-spacing: 1px;
  text-decoration: none;
  transition: background 0.18s ease, color 0.18s ease;
}
.admin-nav-item:hover {
  background: rgba(255, 255, 255, 0.08);
  color: #fff;
}
.admin-nav-item.active {
  background: linear-gradient(90deg, rgba(56, 189, 248, 0.25), rgba(37, 99, 235, 0.18));
  color: #fff;
  box-shadow: inset 2px 0 0 #38bdf8;
}
.admin-account {
  margin-top: auto;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.06);
}
.admin-account strong {
  font-size: 14px;
}
.admin-account span {
  overflow: hidden;
  font-size: 12px;
  color: #9bb6d8;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.admin-account-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}
.admin-action-link,
.admin-action-button {
  padding: 6px 9px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 7px;
  background: transparent;
  color: #d9e8fb;
  font: inherit;
  font-size: 12px;
  text-decoration: none;
  cursor: pointer;
}
.admin-action-link:hover,
.admin-action-button:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
}
.admin-action-button:disabled {
  opacity: 0.5;
  cursor: wait;
}
.admin-body {
  flex: 1;
  min-width: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
}
.admin-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 24px 32px 0;
}
.admin-kicker {
  margin: 0 0 6px;
  font-size: 11px;
  letter-spacing: 3px;
  color: #7a91b2;
}
.admin-topbar h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 32px;
  font-weight: var(--font-weight-title);
  letter-spacing: var(--title-letter-spacing);
}
.admin-back {
  color: #2563eb;
  font-size: 13px;
  text-decoration: none;
}
.admin-back:hover {
  text-decoration: underline;
}
.admin-content {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 24px 32px 36px;
}
@media (max-width: 860px) {
  .admin-shell {
    flex-direction: column;
  }
  .admin-aside {
    width: 100%;
    padding: 16px 18px;
    gap: 14px;
  }
  .admin-nav {
    flex-direction: row;
    flex-wrap: wrap;
    overflow-x: visible;
    gap: 6px;
  }
  .admin-nav-item {
    white-space: nowrap;
  }
  .admin-account {
    margin-top: 0;
    flex-direction: row;
    align-items: center;
    flex-wrap: wrap;
  }
  .admin-account-actions {
    margin-top: 0;
    margin-left: auto;
  }
  .admin-body {
    height: auto;
    min-height: 0;
  }
  .admin-topbar {
    padding: 18px 20px 0;
  }
  .admin-content {
    padding: 18px 20px 28px;
  }
}
</style>
