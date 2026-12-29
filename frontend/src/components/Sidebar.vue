<template>
  <div
    class="sidebar-wrap"
    :class="{ collapsed: isCollapsed, 'mobile-open': props.mobileOpen }"
    :inert="props.narrow && !props.mobileOpen"
  >
    <nav ref="panel" class="sidebar" tabindex="-1" aria-label="站点导航">
      <button
        type="button"
        class="mobile-close"
        aria-label="关闭导航"
        @click="emit('close')"
      >
        ×
      </button>
      <RouterLink
        class="brand"
        to="/"
        title="回到首页"
        @click="emit('navigate')"
      >
        <img src="/dafeiyu-160.webp" alt="" width="48" height="48" decoding="async" />
        <div class="brand-text">
          <strong>{{ siteStore.siteTitle }}</strong>
          <span>{{ site.subtitle }}</span>
        </div>
      </RouterLink>

      <div ref="list" class="nav-list">
        <span
          class="nav-indicator"
          :class="{ ready: indicator.ready }"
          :style="{
            height: `${indicator.height}px`,
            transform: `translateY(${indicator.top}px)`
          }"
          aria-hidden="true"
        ></span>
        <RouterLink
          v-for="(item, i) in items"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item) }"
          :style="{ '--i': i }"
          :title="item.label"
          :aria-current="isActive(item) ? 'page' : undefined"
          @click="emit('navigate')"
        >
          <span class="num" aria-hidden="true">0{{ i + 1 }}</span>
          <span class="name">{{ item.label }}</span>
        </RouterLink>
      </div>

      <button
        type="button"
        class="motion-switch"
        role="switch"
        :aria-checked="!motionReduced"
        :title="motionReduced ? '开启动态效果' : '关闭动态效果'"
        aria-label="动态效果"
        @click="setMotion(motionReduced)"
      >
        <span class="motion-label">
          {{ motionReduced && !motionChoice ? '动态效果（系统已关闭）' : '动态效果' }}
        </span>
        <span class="motion-track" aria-hidden="true"></span>
      </button>

      <div v-if="!user" class="account">
        <p class="account-guest">登录后可以看到全部内容</p>
        <div class="account-actions">
          <RouterLink
            class="account-link"
            :to="{ name: 'login', query: { redirect: route.fullPath } }"
            @click="emit('navigate')"
          >
            登录
          </RouterLink>
          <RouterLink
            v-if="siteStore.publicInfo.registration_enabled"
            class="account-link"
            :to="{ name: 'register', query: { redirect: route.fullPath } }"
            @click="emit('navigate')"
          >
            注册
          </RouterLink>
        </div>
      </div>
      <div v-else class="account">
        <div class="account-base" :title="user.email">
          <img
            v-if="user.avatar_url"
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
            <strong>{{ user.display_name }}</strong>
            <span>{{ user.email }}</span>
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
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDialogFocus } from '../composables/useDialogFocus.js'
import { useAuthStore } from '../stores/auth.js'
import { useSiteStore } from '../stores/site.js'
import { motionChoice, motionReduced, setMotion } from '../utils/motion.js'

const props = defineProps({
  mobileOpen: { type: Boolean, default: false },
  // 窄屏时侧栏是抽屉：关闭后不可聚焦，也不使用收起状态。
  narrow: { type: Boolean, default: false }
})
// close 只关闭抽屉；navigate 表示点了链接，关闭后焦点应移到正文。
const emit = defineEmits(['close', 'navigate'])

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const siteStore = useSiteStore()

// section 对应可公开的栏目；没有 section 的只对登录用户显示。
const allItems = [
  { label: '首页', to: '/', section: 'any' },
  { label: '文章', to: '/posts', section: 'posts' },
  { label: '项目', to: '/projects', section: 'projects' },
  { label: '动态', to: '/moments' },
  { label: '音乐', to: '/music' },
  { label: '照片墙', to: '/photos' },
  { label: '关于', to: '/about', section: 'about' },
  { label: '留言', to: '/guestbook' },
  { label: '设置', to: '/settings' }
]
const items = computed(() =>
  allItems.filter(
    (item) =>
      authStore.isAuthenticated || (item.section && siteStore.canRead(item.section))
  )
)

const panel = ref(null)
const collapsed = ref(false)
const isCollapsed = computed(() => collapsed.value && !props.narrow)
const loggingOut = ref(false)
const site = computed(() => siteStore.settings)
const user = computed(() => authStore.user)
const isAdmin = computed(() => authStore.isAdmin)
useDialogFocus(() => props.narrow && props.mobileOpen, panel, {
  onClose: () => emit('close')
})

// 当前栏目的高亮块：量出选中项的位置，切换时滑过去。
const list = ref(null)
const indicator = reactive({ top: 0, height: 0, ready: false })
let listObserver = null

function placeIndicator() {
  const active = list.value?.querySelector('.nav-item.active')
  indicator.ready = Boolean(active)
  if (!active) return
  indicator.top = active.offsetTop
  indicator.height = active.offsetHeight
}

watch([() => route.path, items, isCollapsed], placeIndicator, { flush: 'post' })
onMounted(() => {
  placeIndicator()
  if (typeof ResizeObserver === 'undefined') return
  listObserver = new ResizeObserver(placeIndicator)
  listObserver.observe(list.value)
})
onBeforeUnmount(() => listObserver?.disconnect())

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
  position: relative;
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
  outline: none;
  transition: padding 0.3s ease;
}
/* 左侧一层薄雾托住文字，右侧保留完整的插画。 */
.sidebar::before {
  position: absolute;
  inset: 0;
  background: linear-gradient(
    90deg,
    rgba(255, 255, 255, 0.66) 0%,
    rgba(255, 255, 255, 0.46) 34%,
    rgba(255, 255, 255, 0) 66%
  );
  content: '';
  pointer-events: none;
}
.sidebar > * {
  position: relative;
}
.mobile-close {
  display: none;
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
  color: #2f4f73;
  white-space: nowrap;
}
.nav-list {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  overflow-x: hidden;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: rgba(30, 58, 95, 0.45) transparent;
}
.nav-item {
  position: relative;
  display: flex;
  flex: none;
  align-items: center;
  gap: 14px;
  box-sizing: border-box;
  /* 随屏幕高度伸缩，保证最后一项「设置」不用滚动就能看到。 */
  min-height: clamp(34px, 6.2vh, 56px);
  padding: 4px 12px;
  border-radius: 16px;
  color: #17304f;
  text-decoration: none;
  /* 文字外的白色柔光，保证压在插画深色处时也能看清。 */
  text-shadow:
    0 0 5px rgba(255, 255, 255, 0.95),
    0 0 12px rgba(255, 255, 255, 0.85);
  animation: item-in 0.5s var(--ease-out) both;
  animation-delay: calc(var(--i) * 0.05s);
}
@keyframes item-in {
  from {
    opacity: 0;
    translate: -18px 0;
  }
}
.nav-item .num,
.nav-item .name {
  transition: color 0.2s ease, transform 0.35s var(--ease-spring);
}
.nav-item .num {
  color: #3f5f80;
  font-family: var(--font-mono);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
.nav-item .name {
  font-size: 19px;
  font-weight: var(--font-weight-ui);
  white-space: nowrap;
}
.nav-item:hover .name {
  color: #0369a1;
  transform: translateX(6px);
}
.nav-item:hover .num {
  color: #0369a1;
}
.nav-item:active .name {
  transform: translateX(6px) scale(0.96);
}
.nav-item.active .num,
.nav-item.active .name {
  color: #0369a1;
}
.nav-item.active .name {
  font-weight: 600;
}
.nav-indicator {
  position: absolute;
  top: 0;
  right: 0;
  left: 0;
  overflow: hidden;
  border-radius: 16px;
  background: linear-gradient(
    100deg,
    rgba(255, 255, 255, 0.86),
    rgba(255, 255, 255, 0.5) 52%,
    rgba(255, 255, 255, 0.14)
  );
  box-shadow:
    0 8px 22px rgba(30, 58, 95, 0.14),
    inset 0 1px 0 rgba(255, 255, 255, 0.9);
  opacity: 0;
  pointer-events: none;
}
.nav-indicator.ready {
  opacity: 1;
  transition: transform 0.5s var(--ease-out), height 0.3s ease, opacity 0.3s ease;
}
.nav-indicator::after {
  position: absolute;
  right: 12px;
  bottom: 0;
  left: 12px;
  height: 2px;
  border-radius: 2px;
  background: linear-gradient(90deg, #38bdf8, #facc15, #38bdf8);
  background-size: 200% 100%;
  content: '';
  animation: line-flow 2.4s linear infinite;
}
@keyframes line-flow {
  to {
    background-position: 200% 0;
  }
}
.motion-switch {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-height: 36px;
  margin-top: 8px;
  padding: 4px 12px;
  border: none;
  border-radius: 12px;
  background: none;
  color: #17304f;
  font-size: 12px;
  text-shadow: 0 0 6px #fff;
  cursor: pointer;
}
.motion-switch:hover {
  background: rgba(255, 255, 255, 0.4);
}
.motion-track {
  position: relative;
  flex: none;
  width: 36px;
  height: 20px;
  border-radius: 999px;
  background: rgba(30, 58, 95, 0.45);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.6);
  transition: background 0.25s ease;
}
.motion-track::after {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.3);
  content: '';
  transition: transform 0.35s var(--ease-spring);
}
.motion-switch[aria-checked='true'] .motion-track {
  background: linear-gradient(100deg, #0ea5e9, #7c3aed);
}
.motion-switch[aria-checked='true'] .motion-track::after {
  transform: translateX(16px);
}
.sidebar-wrap.collapsed .motion-label {
  display: none;
}
.sidebar-wrap.collapsed .motion-switch {
  justify-content: center;
  padding: 4px 0;
}
.account {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  gap: 8px;
  margin-top: 8px;
  padding: 12px;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.38);
  -webkit-backdrop-filter: blur(12px) saturate(1.4);
  backdrop-filter: blur(12px) saturate(1.4);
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
  color: #3f5f80;
  font-size: 11px;
}
.account-guest {
  margin: 0;
  color: #1e3a5f;
  font-size: 12px;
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
  background: rgba(255, 255, 255, 0.78);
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
.sidebar-wrap.collapsed .account-text,
.sidebar-wrap.collapsed .account-guest {
  display: none;
}
.sidebar-wrap.collapsed .nav-item {
  justify-content: center;
  padding: 4px 0;
}
.sidebar-wrap.collapsed .nav-item .num {
  color: #17304f;
  font-size: 15px;
  font-weight: 600;
}
.sidebar-wrap.collapsed .sidebar::before {
  background: rgba(255, 255, 255, 0.4);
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
.motion-switch:focus-visible,
.brand:focus-visible,
.account-link:focus-visible,
.toggle:focus-visible {
  outline: 2px solid #0369a1;
  outline-offset: 2px;
}
.nav-item:focus-visible {
  outline-offset: -2px;
}
@media (max-height: 820px) {
  .sidebar {
    padding-top: 20px;
    padding-bottom: 20px;
  }
  .brand {
    margin-bottom: 16px;
  }
  .account {
    margin-top: 6px;
  }
}
@media (max-height: 700px) {
  .brand {
    margin-bottom: 10px;
  }
  .nav-item .name {
    font-size: 16px;
  }
  .account {
    gap: 6px;
    padding: 8px 10px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .sidebar-wrap,
  .sidebar,
  .nav-item,
  .nav-item .num,
  .nav-item .name,
  .nav-indicator,
  .nav-indicator::after,
  .brand {
    animation: none !important;
    transition: none !important;
  }
}
@media (max-width: 900px) {
  .sidebar-wrap {
    position: fixed;
    top: 0;
    left: 0;
    z-index: 50;
    width: min(300px, 86vw);
    height: 100vh;
    height: 100dvh;
    margin: 0;
    visibility: hidden;
    transform: translateX(-105%);
    /* 收起动画结束后再隐藏，隐藏后键盘和读屏都不会进入抽屉。 */
    transition: transform 0.28s ease, visibility 0s linear 0.28s;
  }
  .sidebar-wrap.mobile-open {
    visibility: visible;
    transform: translateX(0);
    transition: transform 0.28s ease;
  }
  .sidebar {
    height: 100vh;
    height: 100dvh;
    border-radius: 0 28px 28px 0;
    padding: 24px 18px;
  }
  .toggle {
    display: none;
  }
  .mobile-close {
    position: absolute;
    top: 14px;
    right: 14px;
    z-index: 2;
    display: grid;
    width: 44px;
    height: 44px;
    padding: 0;
    place-items: center;
    border: 1px solid rgba(255, 255, 255, 0.5);
    border-radius: 50%;
    background: rgba(255, 255, 255, 0.7);
    color: #1e3a5f;
    font-size: 20px;
    line-height: 1;
    cursor: pointer;
  }
  .mobile-close:focus-visible {
    outline: 2px solid #0369a1;
    outline-offset: 2px;
  }
  .brand {
    padding-right: 48px;
  }
  .account-link {
    min-height: 40px;
    line-height: 28px;
  }
}
</style>
