<template>
  <div class="sidebar-wrap" :class="{ collapsed }">
    <nav class="sidebar" aria-label="站点导航">
      <RouterLink class="brand" to="/" title="回到首页">
        <img src="/dafeiyu-160.webp" alt="" width="48" height="48" decoding="async" />
        <div class="brand-text">
          <strong>{{ site.title }}</strong>
          <span>{{ site.subtitle }}</span>
        </div>
      </RouterLink>

      <div class="nav-list">
        <RouterLink
          v-for="(item, i) in items"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item) }"
          :style="{ '--i': i }"
          :title="item.label"
        >
          <span class="num">0{{ i + 1 }}</span>
          <span class="name">{{ item.label }}</span>
        </RouterLink>
      </div>

      <div class="account">
        <div class="account-base" :title="user?.email || '当前账号'">
          <img
            v-if="user?.avatar_url"
            class="account-avatar-image"
            :src="user.avatar_url"
            alt=""
            width="30"
            height="30"
            decoding="async"
          />
          <span v-else class="account-avatar" aria-hidden="true">
            {{ initial }}
          </span>
          <div class="account-text">
            <strong>{{ user?.display_name || '未登录' }}</strong>
            <span>{{ user?.email }}</span>
          </div>
        </div>
        <div class="account-actions">
          <RouterLink v-if="isAdmin" to="/admin" class="account-link" title="管理后台">
            后台
          </RouterLink>
          <button
            type="button"
            class="account-link"
            :disabled="loggingOut"
            title="退出登录"
            @click="handleLogout"
          >
            {{ loggingOut ? '…' : '退出' }}
          </button>
        </div>
      </div>
    </nav>

    <button
      type="button"
      class="toggle"
      :aria-label="collapsed ? '展开侧栏' : '收起侧栏'"
      :aria-expanded="!collapsed"
      @click="collapsed = !collapsed"
    >
      {{ collapsed ? '›' : '‹' }}
    </button>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'
import { useSiteStore } from '../stores/site.js'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const siteStore = useSiteStore()

const items = [
  { label: '首页', to: '/' },
  { label: '文章', to: '/posts' },
  { label: '项目', to: '/projects' },
  { label: '动态', to: '/moments' },
  { label: '音乐', to: '/music' },
  { label: '照片墙', to: '/photos' },
  { label: '关于', to: '/about' },
  { label: '留言', to: '/guestbook' },
  { label: '设置', to: '/settings' }
]

const collapsed = ref(false)
const loggingOut = ref(false)
const site = computed(() => siteStore.settings)
const user = computed(() => authStore.user)
const isAdmin = computed(() => authStore.isAdmin)
const initial = computed(() => {
  const name = user.value?.display_name || user.value?.email || '?'
  return name.slice(0, 1).toUpperCase()
})

function isActive(item) {
  if (item.to === '/') return route.path === '/'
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
.sidebar-wrap {
  position: relative;
  flex-shrink: 0;
  width: 300px;
  margin: 16px 0 16px 16px;
  transition: width 0.3s ease;
}
.sidebar {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: calc(100vh - 32px);
  padding: 28px 22px;
  border-radius: 28px;
  overflow: hidden;
  background: url("/cloud-600.webp") center 30% / cover no-repeat;
  color: #1e3a5f;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.25);
  transition: padding 0.3s ease;
}
.brand {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  gap: 12px;
  margin-bottom: 30px;
  color: inherit;
  text-decoration: none;
  animation: brand-in 0.5s ease;
}
@keyframes brand-in {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
.brand img {
  width: 48px;
  height: 48px;
  flex-shrink: 0;
  border-radius: 12px;
  object-fit: cover;
  transition: transform 0.3s ease;
}
.brand img:hover {
  transform: rotate(-8deg) scale(1.1);
}
.brand-text {
  min-width: 0;
  overflow: hidden;
}
.brand strong {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 20px;
  color: #12263f;
  white-space: nowrap;
}
.brand span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 11px;
  font-family: var(--font-display);
  font-weight: var(--font-weight-ui);
  letter-spacing: 2px;
  color: #5b7a9e;
  white-space: nowrap;
}
.nav-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}
.nav-item {
  position: relative;
  display: flex;
  align-items: baseline;
  gap: 14px;
  width: 100%;
  padding: 14px 10px 12px;
  border-bottom: 2px solid transparent;
  color: inherit;
  text-decoration: none;
  transition: background 0.2s ease, transform 0.2s ease;
  animation: item-in 0.4s ease both;
  animation-delay: calc(var(--i) * 0.07s);
}
@keyframes item-in {
  from {
    opacity: 0;
    transform: translateX(-16px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}
.nav-item:hover {
  background: rgba(255, 255, 255, 0.35);
  transform: translateX(6px);
}
.nav-item:hover .num,
.nav-item:hover .name {
  color: #0ea5e9;
}
.nav-item:active {
  transform: scale(0.97);
}
.nav-item .num {
  font-size: 13px;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  color: #6b8aa8;
  transition: color 0.2s ease;
}
.nav-item .name {
  font-size: 19px;
  font-weight: var(--font-weight-ui);
  color: #1e3a5f;
  white-space: nowrap;
}
.nav-item.active {
  background: rgba(255, 255, 255, 0.25);
}
.nav-item.active::after {
  content: "";
  position: absolute;
  left: 10px;
  right: 10px;
  bottom: 0;
  height: 2px;
  background: linear-gradient(90deg, #38bdf8, #facc15, #38bdf8);
  background-size: 200% 100%;
  animation: line-flow 2s linear infinite;
}
@keyframes line-flow {
  from {
    background-position: 0% 0;
  }
  to {
    background-position: 200% 0;
  }
}
.nav-item.active .num,
.nav-item.active .name {
  color: #0ea5e9;
}
.account {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  gap: 8px;
  margin-top: 18px;
  padding: 12px;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.2);
  -webkit-backdrop-filter: blur(8px);
  backdrop-filter: blur(8px);
}
.account-base {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.account-avatar {
  display: grid;
  place-items: center;
  flex: none;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #1e3a5f;
  color: #fff;
  font-size: 13px;
  font-weight: 600;
}
.account-avatar-image {
  width: 30px;
  height: 30px;
  flex: none;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 50%;
  object-fit: cover;
}
.account-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  gap: 2px;
}
.account-text strong,
.account-text span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.account-text strong {
  color: #12263f;
  font-size: 13px;
}
.account-text span {
  color: #537191;
  font-size: 11px;
}
.account-actions {
  display: flex;
  gap: 6px;
}
.account-link {
  flex: 1;
  box-sizing: border-box;
  padding: 6px 8px;
  border: none;
  border-radius: 9px;
  background: rgba(255, 255, 255, 0.55);
  color: #1e3a5f;
  font: inherit;
  font-size: 12px;
  text-align: center;
  text-decoration: none;
  cursor: pointer;
  transition: background 0.18s ease, color 0.18s ease;
}
.account-link:hover:not(:disabled) {
  background: #fff;
  color: #0f172a;
}
.account-link:disabled {
  opacity: 0.5;
  cursor: wait;
}
.toggle {
  position: absolute;
  top: 50%;
  right: -16px;
  z-index: 5;
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 50%;
  background: #fff;
  color: #1e3a5f;
  font-size: 20px;
  line-height: 1;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22);
  transform: translateY(-50%);
  cursor: pointer;
  transition: transform 0.2s ease, background 0.2s ease;
}
.toggle:hover {
  background: #fff;
  transform: translateY(-50%) scale(1.1);
}
.sidebar-wrap.collapsed {
  width: 84px;
}
.sidebar-wrap.collapsed .sidebar {
  padding: 28px 12px;
}
.sidebar-wrap.collapsed .brand {
  justify-content: center;
}
.sidebar-wrap.collapsed .brand-text,
.sidebar-wrap.collapsed .nav-item .name,
.sidebar-wrap.collapsed .account-text {
  display: none;
}
.sidebar-wrap.collapsed .nav-item {
  justify-content: center;
  padding: 14px 0 12px;
}
.sidebar-wrap.collapsed .nav-item:hover {
  transform: none;
}
.sidebar-wrap.collapsed .account {
  align-items: center;
  padding: 8px 6px;
}
.sidebar-wrap.collapsed .account-actions {
  flex-direction: column;
  width: 100%;
  gap: 5px;
}
.sidebar-wrap.collapsed .account-link {
  padding: 5px 0;
  font-size: 11px;
}
.nav-item:focus-visible,
.brand:focus-visible,
.account-link:focus-visible,
.toggle:focus-visible {
  outline: 2px solid #0ea5e9;
  outline-offset: 3px;
}
</style>
