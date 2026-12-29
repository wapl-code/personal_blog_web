<template>
  <div
    class="sidebar-wrap"
    :class="{ collapsed: isCollapsed, 'mobile-open': props.mobileOpen }"
    :inert="props.narrow && !props.mobileOpen"
  >
    <nav ref="panel" v-tilt="0" class="sidebar" tabindex="-1" aria-label="站点导航">
      <span class="sidebar-art" aria-hidden="true"></span>
      <div class="sidebar-head">
        <RouterLink class="brand" to="/" title="回到首页" @click="emit('navigate')">
          <img src="/dafeiyu-160.webp" alt="" width="36" height="36" decoding="async" />
          <strong class="label">{{ siteStore.siteTitle }}</strong>
        </RouterLink>
        <button
          type="button"
          class="icon-btn mobile-close"
          aria-label="关闭导航"
          @click="emit('close')"
        >
          <AppIcon name="close" />
        </button>
      </div>

      <div class="nav-list" :style="{ '--active-index': activeIndex }">
        <span
          v-if="activeIndex >= 0"
          v-liquid="{ edge: 8, strength: 20 }"
          class="nav-pill liquid"
          aria-hidden="true"
        ></span>
        <RouterLink
          v-for="item in items"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item), 'starts-group': item.group }"
          :title="isCollapsed ? item.label : undefined"
          :aria-label="isCollapsed ? item.label : undefined"
          :aria-current="isActive(item) ? 'page' : undefined"
          @click="emit('navigate')"
        >
          <AppIcon :name="item.icon" :size="19" />
          <span class="label">{{ item.label }}</span>
        </RouterLink>
      </div>

      <div v-if="showNowPlaying" class="now-playing">
        <RouterLink
          class="now-link"
          to="/music"
          :aria-label="`正在播放：${music.currentTrack.title}，打开音乐页`"
          @click="emit('navigate')"
        >
          <span class="frame now-cover">
            <img
              :src="brokenCover === music.currentTrack.id || !music.currentTrack.cover_url
                ? '/cloud-600.webp' : music.currentTrack.cover_url"
              alt=""
              referrerpolicy="no-referrer"
              decoding="async"
              @error="brokenCover = music.currentTrack.id"
            />
          </span>
          <span class="label now-text">
            <strong>{{ music.currentTrack.title }}</strong>
            <span>{{ music.currentTrack.artist }}</span>
          </span>
        </RouterLink>
        <button
          type="button"
          class="icon-btn"
          :aria-label="music.isPlaying ? '暂停' : '播放'"
          @click="music.togglePlay()"
        >
          <AppIcon :name="music.isPlaying ? 'pause' : 'play'" />
        </button>
      </div>

      <div class="sidebar-foot">
        <button
          type="button"
          class="motion-switch"
          role="switch"
          :aria-checked="!motionReduced"
          :title="motionReduced && !motionChoice ? '系统关闭了动画，点击可在本站开启' : undefined"
          aria-label="动态效果"
          @click="setMotion(motionReduced)"
        >
          <span class="label">动态效果</span>
          <span class="motion-track" aria-hidden="true"></span>
        </button>

        <div v-if="!user" class="guest">
          <p class="label">登录后可以看到全部内容</p>
          <div class="guest-actions">
            <RouterLink
              class="btn btn-primary btn-sm"
              :to="{ name: 'login', query: { redirect: route.fullPath } }"
              @click="emit('navigate')"
            >
              登录
            </RouterLink>
            <RouterLink
              v-if="siteStore.publicInfo.registration_enabled"
              class="btn btn-ghost btn-sm label"
              :to="{ name: 'register', query: { redirect: route.fullPath } }"
              @click="emit('navigate')"
            >
              注册
            </RouterLink>
          </div>
        </div>
        <div v-else class="account">
          <RouterLink
            class="account-link"
            to="/settings"
            title="账户设置"
            :aria-current="route.path === '/settings' ? 'page' : undefined"
            @click="emit('navigate')"
          >
            <InitialAvatar :name="accountName" :src="user.avatar_url || ''" />
            <span class="label account-name">{{ accountName }}</span>
          </RouterLink>
          <RouterLink v-if="isAdmin" class="icon-btn" to="/admin" title="后台" aria-label="后台">
            <AppIcon name="dashboard" />
          </RouterLink>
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
      </div>
    </nav>

    <button
      type="button"
      class="toggle"
      :title="collapsed ? '展开侧边栏' : '收起侧边栏'"
      :aria-label="collapsed ? '展开侧边栏' : '收起侧边栏'"
      :aria-expanded="!collapsed"
      @click="collapsed = !collapsed"
    >
      <AppIcon :name="collapsed ? 'chevron-right' : 'chevron-left'" :size="14" />
    </button>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDialogFocus } from '../composables/useDialogFocus.js'
import { useAuthStore } from '../stores/auth.js'
import { useMusicStore } from '../stores/music.js'
import { useSiteStore } from '../stores/site.js'
import { motionChoice, motionReduced, setMotion } from '../utils/motion.js'
import AppIcon from './ui/AppIcon.vue'
import InitialAvatar from './ui/InitialAvatar.vue'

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
const music = useMusicStore()

// section 对应可公开的栏目；没有 section 的只对登录用户显示。
const allItems = [
  { label: '首页', to: '/', icon: 'home', section: 'any' },
  { label: '文章', to: '/posts', icon: 'post', section: 'posts', group: true },
  { label: '项目', to: '/projects', icon: 'project', section: 'projects' },
  { label: '动态', to: '/moments', icon: 'moment' },
  { label: '音乐', to: '/music', icon: 'music', group: true },
  { label: '照片墙', to: '/photos', icon: 'photo' },
  { label: '关于', to: '/about', icon: 'user', section: 'about', group: true },
  { label: '留言', to: '/guestbook', icon: 'message' },
  { label: '设置', to: '/settings', icon: 'settings' }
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
const user = computed(() => authStore.user)
const isAdmin = computed(() => authStore.isAdmin)

// 首页和音乐页已经有完整的播放器，其余页面在这里控制。
const brokenCover = ref(null)
const showNowPlaying = computed(
  () =>
    authStore.isAuthenticated &&
    Boolean(music.currentTrack) &&
    route.path !== '/' &&
    route.path !== '/music'
)

useDialogFocus(() => props.narrow && props.mobileOpen, panel, {
  onClose: () => emit('close')
})

const accountName = computed(() => user.value?.display_name || '未命名')

function isActive(item) {
  if (item.to === '/') return route.path === '/'
  return route.path === item.to || route.path.startsWith(`${item.to}/`)
}

const activeIndex = computed(() => items.value.findIndex(isActive))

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
  flex: none;
  width: 232px;
  transition: width var(--dur-3) var(--ease);
}
.sidebar {
  display: flex;
  flex-direction: column;
  height: 100vh;
  height: 100dvh;
  padding: var(--sp-5) var(--sp-3) var(--sp-4);
  overflow: hidden;
  border-right: 1px solid var(--line);
  outline: none;
  background: var(--surface-1);
}
.sidebar-head {
  display: flex;
  flex: none;
  align-items: center;
  gap: var(--sp-2);
  margin-bottom: var(--sp-5);
}
.brand {
  display: flex;
  flex: 1;
  align-items: center;
  gap: var(--sp-3);
  min-width: 0;
  padding: 0 var(--sp-1);
  border-radius: var(--r-md);
  color: var(--text-1);
  text-decoration: none;
}
.brand img {
  flex: none;
  border-radius: var(--r-md);
}
.brand strong {
  overflow: hidden;
  font-size: var(--fs-base);
  text-overflow: ellipsis;
  white-space: nowrap;
}
.mobile-close {
  display: none;
}

.nav-list {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-height: 0;
  margin: 0 calc(-1 * var(--sp-1));
  padding: 2px var(--sp-1);
  overflow-x: hidden;
  overflow-y: auto;
}
.nav-item {
  position: relative;
  display: flex;
  flex: none;
  align-items: center;
  gap: var(--sp-3);
  height: 40px;
  padding: 0 var(--sp-3);
  border-radius: var(--r-md);
  color: var(--text-2);
  font-size: 14px;
  font-weight: 500;
  text-decoration: none;
  white-space: nowrap;
  transition: background var(--dur-1) ease, color var(--dur-1) ease;
}
.nav-item.starts-group {
  margin-top: var(--sp-4);
}
.nav-item:hover {
  background: rgba(255, 255, 255, 0.05);
  color: var(--text-1);
}
.nav-item.active {
  background: rgba(255, 255, 255, 0.07);
  color: var(--text-1);
}
.nav-item.active .app-icon {
  color: var(--accent);
}

.now-playing {
  display: flex;
  flex: none;
  align-items: center;
  gap: var(--sp-1);
  margin-top: var(--sp-3);
  padding: var(--sp-2);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
}
.now-link {
  display: flex;
  flex: 1;
  align-items: center;
  gap: var(--sp-3);
  min-width: 0;
  border-radius: var(--r-sm);
  color: inherit;
  text-decoration: none;
}
.now-cover {
  flex: none;
  width: 36px;
  height: 36px;
  border-radius: var(--r-sm);
}
.now-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.4;
}
.now-text > * {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.now-text strong {
  font-size: var(--fs-sm);
  font-weight: 500;
}
.now-text span {
  color: var(--text-3);
  font-size: var(--fs-xs);
}

.sidebar-foot {
  flex: none;
  margin-top: var(--sp-3);
  padding-top: var(--sp-2);
  border-top: 1px solid var(--line);
}
.motion-switch {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  min-height: 40px;
  padding: 0 var(--sp-3);
  border: none;
  border-radius: var(--r-md);
  background: none;
  color: var(--text-2);
  font-size: var(--fs-sm);
  transition: color var(--dur-1) ease;
}
.motion-switch:hover {
  color: var(--text-1);
}
.motion-track {
  position: relative;
  flex: none;
  width: 32px;
  height: 18px;
  border-radius: var(--r-full);
  background: rgba(255, 255, 255, 0.18);
  transition: background var(--dur-2) ease;
}
.motion-track::after {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #fff;
  content: '';
  transition: transform var(--dur-2) var(--ease);
}
.motion-switch[aria-checked='true'] .motion-track {
  background: var(--accent);
}
.motion-switch[aria-checked='true'] .motion-track::after {
  transform: translateX(14px);
}
.account {
  display: flex;
  align-items: center;
}
.account-link {
  display: flex;
  flex: 1;
  align-items: center;
  gap: var(--sp-3);
  min-width: 0;
  min-height: 44px;
  padding: 0 var(--sp-2) 0 var(--sp-3);
  border-radius: var(--r-md);
  color: var(--text-1);
  font-size: 14px;
  font-weight: 500;
  text-decoration: none;
  transition: background var(--dur-1) ease;
  --avatar-size: 28px;
}
.account-link:hover {
  background: rgba(255, 255, 255, 0.05);
}
.account-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.account .icon-btn {
  width: 36px;
}
.guest {
  padding: var(--sp-1) var(--sp-3) 0;
}
.guest p {
  color: var(--text-3);
  font-size: var(--fs-xs);
}
.guest-actions {
  display: flex;
  gap: var(--sp-2);
  margin-top: var(--sp-2);
}

.toggle {
  position: absolute;
  top: 30px;
  right: -12px;
  z-index: 5;
  display: grid;
  width: 24px;
  height: 24px;
  padding: 0;
  place-items: center;
  border: 1px solid var(--line-strong);
  border-radius: 50%;
  background: var(--surface-2);
  color: var(--text-2);
  opacity: 0;
  transition: opacity var(--dur-1) ease, color var(--dur-1) ease;
}
.sidebar-wrap:hover .toggle,
.toggle:focus-visible,
.collapsed .toggle {
  opacity: 1;
}
.toggle:hover {
  color: var(--text-1);
}

.collapsed {
  width: 72px;
}
.collapsed .label {
  display: none;
}
.collapsed :is(.brand, .nav-item, .motion-switch) {
  justify-content: center;
}
.collapsed .now-playing {
  flex-direction: column;
  padding: var(--sp-1);
}
.collapsed .account {
  flex-direction: column;
}
.collapsed .account-link {
  padding: 0;
}
.collapsed .guest {
  padding: 0;
}
.collapsed .guest-actions {
  justify-content: center;
}
.collapsed .guest .btn {
  padding: 0 var(--sp-2);
}

@media (hover: none) {
  .toggle {
    opacity: 1;
  }
}
/* 矮屏压缩间距，保证最后一项不用滚动就能看到。 */
@media (max-height: 760px) {
  .sidebar {
    padding-top: var(--sp-4);
  }
  .sidebar-head {
    margin-bottom: var(--sp-3);
  }
  .nav-item {
    height: 34px;
  }
  .nav-item.starts-group {
    margin-top: var(--sp-2);
  }
}
@media (max-width: 900px) {
  .sidebar-wrap {
    position: fixed;
    inset: 0 auto 0 0;
    z-index: 50;
    width: min(288px, 84vw);
    visibility: hidden;
    transform: translateX(-100%);
    /* 收起动画结束后再隐藏，隐藏后键盘和读屏都不会进入抽屉。 */
    transition: transform var(--dur-3) var(--ease), visibility 0s linear var(--dur-3);
  }
  .sidebar-wrap.mobile-open {
    visibility: visible;
    transform: none;
    transition: transform var(--dur-3) var(--ease);
  }
  .sidebar {
    padding: var(--sp-4) var(--sp-3);
  }
  .nav-item {
    height: 44px;
  }
  .toggle {
    display: none;
  }
  .mobile-close {
    display: grid;
  }
}
@media (max-width: 900px) and (max-height: 640px) {
  .nav-item {
    height: 40px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .sidebar-wrap,
  .sidebar-wrap.mobile-open,
  .nav-item,
  .nav-item .app-icon,
  .nav-pill,
  .toggle,
  .account-link,
  .motion-switch,
  .motion-track,
  .motion-track::after {
    transition: none;
  }
}
/* ---------- 云朵插画侧栏 ---------- */
.sidebar-wrap {
  width: 256px;
  margin: 16px 0 16px 16px;
}
.sidebar {
  --text-1: #14263f;
  --text-2: #1d3554;
  --text-3: #3d5674;
  --line: rgba(20, 38, 63, 0.12);
  --surface-1: rgba(255, 255, 255, 0.5);
  --surface-3: #1e3a5f;
  /* 浅色底上的杏色要加深，图标、开关和焦点框才看得清。 */
  --accent: #b4541a;
  position: relative;
  height: calc(100vh - 32px);
  height: calc(100dvh - 32px);
  padding: 20px 14px 12px;
  border: none;
  border-radius: 24px;
  background: #dfe8f3;
  color: var(--text-1);
  box-shadow: 0 18px 44px rgba(6, 10, 26, 0.3);
}
.sidebar > * {
  position: relative;
}
/* 插画随鼠标反向移动一点，文字和按钮不动。四边多留 10px，移动时不露边。 */
.sidebar-art,
.sidebar-art::before,
.sidebar-art::after {
  position: absolute;
  inset: 0;
  pointer-events: none;
}
.sidebar-art::before {
  inset: -10px;
  background: url('/cloud-600.webp') 50% 42% / cover no-repeat;
  content: '';
}
.sidebar[data-tilt] .sidebar-art::before {
  translate: calc(var(--tilt-x) * -16px) calc(var(--tilt-y) * -16px);
}
/* 左侧一层薄雾托住文字，右侧的插画保持完整。 */
.sidebar-art::after {
  background: linear-gradient(90deg, rgba(255, 255, 255, 0.7), rgba(255, 255, 255, 0.36) 44%, transparent 72%);
  content: '';
}
/* 收起后只剩图标，正好落在鸭子身上，雾要铺满。 */
.collapsed .sidebar-art::after {
  background: rgba(255, 255, 255, 0.5);
}
.nav-list {
  --row: 42px;
}
/* 当前项的玻璃片：换页时滑到新位置；右侧更透，鸭子仍然看得见。 */
.nav-pill {
  position: absolute;
  top: 2px;
  right: var(--sp-1);
  left: var(--sp-1);
  height: var(--row);
  border-color: rgba(255, 255, 255, 0.8);
  border-radius: var(--r-md);
  background: linear-gradient(
    100deg,
    rgba(255, 255, 255, 0.66),
    rgba(255, 255, 255, 0.34) 45%,
    rgba(255, 255, 255, 0.06) 75%
  );
  box-shadow:
    inset 0 1px 0 #fff,
    inset 0 -8px 14px -12px #fff,
    0 4px 14px rgba(20, 38, 63, 0.14);
  transform: translateY(calc(var(--active-index) * (var(--row) + 2px)));
  transition: transform var(--dur-3) var(--ease);
  --liquid-blur: 0.6px;
  --liquid-tone: brightness(1.05) saturate(1.2);
}
.nav-item {
  height: var(--row);
  font-size: 15px;
  text-shadow: 0 0 8px rgba(255, 255, 255, 0.95), 0 0 3px rgba(255, 255, 255, 0.8);
}
.nav-item.starts-group {
  margin-top: 0;
}
.nav-item .app-icon {
  transition: transform var(--dur-2) var(--ease);
}
.nav-item:hover {
  background: rgba(255, 255, 255, 0.36);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.55);
}
.nav-item:hover .app-icon {
  transform: translateX(2px);
}
.nav-item:active {
  background: rgba(255, 255, 255, 0.55);
}
.nav-item.active {
  background: none;
  box-shadow: none;
  font-weight: 600;
}
.now-playing {
  border-color: rgba(255, 255, 255, 0.6);
  background: rgba(255, 255, 255, 0.55);
}
.sidebar-foot {
  padding: 4px;
  border: 1px solid rgba(255, 255, 255, 0.6);
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.55);
  -webkit-backdrop-filter: blur(12px);
  backdrop-filter: blur(12px);
}
/* 侧栏是浅色底，主按钮反过来用深底白字。 */
.sidebar .btn-primary {
  background: #1e3a5f;
  color: #fff;
}
.sidebar .btn-primary:hover {
  background: #28507f;
}
.sidebar .btn-ghost:hover:not(:disabled) {
  background: rgba(20, 38, 63, 0.08);
}
.sidebar .icon-btn:hover:not(:disabled) {
  background: rgba(20, 38, 63, 0.08);
}
.account-link:hover {
  background: rgba(20, 38, 63, 0.06);
}
/* 按钮一半在云上、一半在夜空上，用浅色实底才两边都看得清。 */
.toggle {
  top: 24px;
  right: -14px;
  width: 28px;
  height: 28px;
  border-color: rgba(255, 255, 255, 0.9);
  background: rgba(240, 246, 253, 0.94);
  box-shadow: 0 4px 14px rgba(6, 10, 26, 0.32);
  color: #1d3554;
}
.toggle:hover {
  background: #fff;
  color: #14263f;
}
.account-link :deep(.initial-avatar) {
  color: #fff;
}
.motion-track {
  background: rgba(20, 38, 63, 0.3);
}
.collapsed {
  width: 76px;
}
@media (max-height: 760px) {
  .nav-list {
    --row: 36px;
  }
}
@media (max-width: 900px) {
  .sidebar-wrap {
    width: min(288px, 84vw);
    margin: 0;
  }
  .sidebar {
    height: 100vh;
    height: 100dvh;
    border-radius: 0 24px 24px 0;
  }
  .nav-list {
    --row: 44px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .nav-item:hover .app-icon {
    transform: none;
  }
}
</style>
