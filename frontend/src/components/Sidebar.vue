<template>
  <div
    class="sidebar-wrap"
    :class="{
      collapsed: isCollapsed,
      'mobile-open': props.mobileOpen,
      'is-night': route.path !== '/'
    }"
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
          v-if="!props.narrow"
          type="button"
          class="icon-btn search-open"
          title="搜索（Ctrl + K）"
          aria-label="搜索"
          aria-haspopup="dialog"
          aria-keyshortcuts="Control+K Meta+K"
          @click="emit('search')"
        >
          <AppIcon name="search" />
        </button>
        <button
          type="button"
          class="icon-btn mobile-close"
          aria-label="关闭导航"
          @click="emit('close')"
        >
          <AppIcon name="close" />
        </button>
      </div>

      <div class="dock">
        <span v-liquid="{ edge: 18, strength: 60 }" class="dock-glass liquid" aria-hidden="true"></span>
        <div
          v-dock="'.nav-item'"
          v-fluid="'.nav-item:not(.active)'"
          class="nav-list has-fluid"
          :style="{ '--active-index': activeIndex }"
          @pointerover="showTip"
          @pointerleave="tip = null"
          @focusin="showTip"
          @focusout="tip = null"
          @scroll="tip = null"
        >
          <span v-if="activeIndex >= 0" ref="pill" class="nav-pill" aria-hidden="true"></span>
          <RouterLink
            v-for="item in items"
            :key="item.to"
            :to="item.to"
            class="nav-item"
            :class="{ active: isActive(item) }"
            :data-label="item.label"
            :aria-label="isCollapsed ? item.label : undefined"
            :aria-current="isActive(item) ? 'page' : undefined"
            @click="emit('navigate')"
          >
            <span class="nav-icon"><AppIcon :name="item.icon" :size="18" /></span>
            <span class="label">{{ item.label }}</span>
          </RouterLink>
        </div>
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

    <!-- 收起后只剩图标，名称显示在停靠栏旁边。 -->
    <Transition name="tip">
      <span v-if="isCollapsed && tip" class="dock-tip" :style="{ top: `${tip.top}px` }" aria-hidden="true">
        {{ tip.label }}
      </span>
    </Transition>

    <button
      type="button"
      class="toggle"
      data-magnetic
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
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDialogFocus } from '../composables/useDialogFocus.js'
import { useNavItems } from '../composables/useNavItems.js'
import { useAuthStore } from '../stores/auth.js'
import { useMusicStore } from '../stores/music.js'
import { useSiteStore } from '../stores/site.js'
import { motionChoice, motionReduced, prefersReducedMotion, setMotion } from '../utils/motion.js'
import AppIcon from './ui/AppIcon.vue'
import InitialAvatar from './ui/InitialAvatar.vue'

const props = defineProps({
  mobileOpen: { type: Boolean, default: false },
  // 窄屏时侧栏是抽屉：关闭后不可聚焦，也不使用收起状态。
  narrow: { type: Boolean, default: false }
})
// close 只关闭抽屉；navigate 表示点了链接，关闭后焦点应移到正文；
// search 打开全站搜索。
const emit = defineEmits(['close', 'navigate', 'search'])

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const siteStore = useSiteStore()
const music = useMusicStore()

const { items, isActive } = useNavItems()

const COLLAPSED_KEY = 'wapl:sidebar'

// 隐私模式下 localStorage 会抛错，此时只在本次访问内有效。
function readCollapsed() {
  try {
    return window.localStorage.getItem(COLLAPSED_KEY) === 'collapsed'
  } catch {
    return false
  }
}

function saveCollapsed(value) {
  try {
    window.localStorage.setItem(COLLAPSED_KEY, value ? 'collapsed' : 'open')
  } catch {
    // 存不下时不影响使用。
  }
}

const panel = ref(null)
const collapsed = ref(readCollapsed())
watch(collapsed, saveCollapsed)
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

const activeIndex = computed(() => items.value.findIndex(isActive))

// 换页时玻璃片像水滴一样拉长、滑过去、再收回；最终位置由样式决定。
const pill = ref(null)
watch(
  activeIndex,
  (index, previous) => {
    if (index < 0 || previous < 0 || !pill.value || prefersReducedMotion()) return
    const step = pill.value.offsetHeight + 2
    const stretch = Math.min(2.2, 1 + Math.abs(index - previous) * 0.4)
    const at = (position, scale) => ({ transform: `translateY(${position * step}px) scale(${scale})` })
    pill.value.animate?.(
      [at(previous, '1, 1'), at((index + previous) / 2, `0.95, ${stretch}`), at(index, '1.02, 0.9'), at(index, '1, 1')],
      { duration: 460, easing: 'cubic-bezier(0.3, 0.7, 0.3, 1)' }
    )
  },
  { flush: 'post' }
)

const tip = ref(null)

function showTip(event) {
  const item = event.target.closest('.nav-item')
  if (!item || !isCollapsed.value) {
    tip.value = null
    return
  }
  const { top, height } = item.getBoundingClientRect()
  const wrap = item.closest('.sidebar-wrap').getBoundingClientRect()
  tip.value = { label: item.dataset.label, top: top - wrap.top + height / 2 }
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
  font-weight: var(--fw-medium);
  text-decoration: none;
  white-space: nowrap;
  transition: background var(--dur-1) ease, color var(--dur-1) ease;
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
  font-weight: var(--fw-medium);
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
  font-weight: var(--fw-medium);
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
.collapsed .sidebar-head {
  flex-direction: column;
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
  /* 由 tools/build_sidebar_art.py 生成，鸭子坐在菜单下面。 */
  background: url('/sidebar-sky.webp') 50% 0 / cover no-repeat;
  content: '';
  transition: filter var(--dur-3) ease;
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
/* 玻璃停靠栏：浮在插画上的一整块玻璃，高度跟着菜单走，下面露出鸭子。 */
.dock {
  position: relative;
  display: flex;
  flex: 0 1 auto;
  flex-direction: column;
  min-height: 0;
  margin: 0 -2px auto;
}
.dock-glass {
  /* 几乎不模糊，隔着玻璃仍看得清鸭子；左侧稍白，托住文字。 */
  --liquid-blur: 0.6px;
  --liquid-tone: brightness(1.04) saturate(1.2);
  position: absolute;
  inset: 0;
  border-color: rgba(255, 255, 255, 0.75);
  border-radius: 22px;
  background: linear-gradient(
    100deg,
    rgba(255, 255, 255, 0.46),
    rgba(255, 255, 255, 0.2) 50%,
    rgba(255, 255, 255, 0.06) 78%
  );
  box-shadow:
    inset 0 1px 0 #fff,
    inset 0 -12px 20px -16px #fff,
    0 12px 28px rgba(20, 38, 63, 0.2);
  pointer-events: none;
}
.nav-list {
  --row: 42px;
  --fluid-radius: 14px;
  --fluid-tone: linear-gradient(110deg, rgba(255, 255, 255, 0.6), rgba(255, 255, 255, 0.2));
  flex: 0 1 auto;
  margin: 0;
  padding: 8px 6px;
  scrollbar-width: none;
}
/* 当前项的玻璃片：换页时滑到新位置；右侧更透，鸭子仍然看得见。 */
.nav-pill {
  position: absolute;
  top: 8px;
  right: 6px;
  left: 6px;
  z-index: -1;
  height: var(--row);
  border: 1px solid;
  border-color: rgba(255, 255, 255, 0.8);
  border-radius: 14px;
  background: linear-gradient(
    100deg,
    rgba(255, 255, 255, 0.86),
    rgba(255, 255, 255, 0.5) 55%,
    rgba(255, 255, 255, 0.3)
  );
  box-shadow:
    inset 0 1px 0 #fff,
    inset 0 -8px 14px -12px #fff,
    0 4px 14px rgba(20, 38, 63, 0.14);
  transform: translateY(calc(var(--active-index) * (var(--row) + 2px)));
}
.nav-item {
  gap: 10px;
  height: var(--row);
  padding: 0 6px;
  border-radius: 14px;
  font-size: 15px;
  text-shadow: 0 0 8px rgba(255, 255, 255, 0.95), 0 0 3px rgba(255, 255, 255, 0.8);
}
/* 图标坐在小玻璃块上；鼠标经过时放大，上下相邻的让开一点。 */
.nav-icon {
  display: grid;
  flex: none;
  width: 30px;
  height: 30px;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, 0.75);
  border-radius: 10px;
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.72), rgba(255, 255, 255, 0.28));
  box-shadow:
    0 calc(2px + var(--dock, 0) * 6px) calc(6px + var(--dock, 0) * 12px)
      rgba(20, 38, 63, calc(0.12 + var(--dock, 0) * 0.16));
  transform: translateY(calc(var(--dock-push, 0) * 7px)) scale(calc(1 + var(--dock, 0) * 0.36));
}
.nav-item .label {
  transform: translate(calc(var(--dock, 0) * 9px), calc(var(--dock-push, 0) * 7px))
    scale(calc(1 + var(--dock, 0) * 0.08));
  transform-origin: left center;
}
.nav-item:hover {
  background: none;
}
.nav-item:active .nav-icon {
  background: #fff;
}
.nav-item.active {
  background: none;
  font-weight: var(--fw-bold);
}
.nav-item.active .nav-icon {
  background: linear-gradient(150deg, #fff, rgba(255, 255, 255, 0.7));
}
.collapsed .nav-icon {
  width: 34px;
  height: 34px;
}
.dock-tip {
  position: absolute;
  left: calc(100% + 14px);
  z-index: 6;
  padding: 5px 12px;
  border: 1px solid rgba(255, 255, 255, 0.9);
  border-radius: 10px;
  background: rgba(240, 246, 253, 0.96);
  box-shadow: 0 8px 22px rgba(6, 10, 26, 0.34);
  color: #14263f;
  font-size: var(--fs-sm);
  font-weight: var(--fw-medium);
  pointer-events: none;
  transform: translateY(-50%);
  white-space: nowrap;
}
.tip-enter-active,
.tip-leave-active {
  transition: opacity var(--dur-1) ease, translate var(--dur-2) var(--ease);
}
.tip-enter-from,
.tip-leave-to {
  opacity: 0;
  translate: -8px 0;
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
/* ---------- 入夜：首页以外云层变暗、文字反白，视线留给正文 ---------- */
.is-night .sidebar {
  --text-1: #f5f7fc;
  --text-2: rgba(238, 242, 252, 0.9);
  --text-3: rgba(232, 238, 252, 0.78);
  --line: rgba(255, 255, 255, 0.16);
  --accent: #ffc58f;
  background: #141d38;
}
.is-night .sidebar-art::before {
  filter: brightness(0.56) saturate(0.9);
}
.is-night .sidebar-art::after {
  background: linear-gradient(
    90deg,
    rgba(16, 26, 66, 0.72),
    rgba(20, 32, 80, 0.56) 50%,
    rgba(24, 38, 92, 0.4)
  );
}
.is-night .dock-glass {
  --liquid-tone: brightness(0.86) saturate(1.2);
  border-color: rgba(255, 255, 255, 0.2);
  background: linear-gradient(
    100deg,
    rgba(255, 255, 255, 0.08),
    rgba(255, 255, 255, 0.03) 60%,
    rgba(255, 255, 255, 0.06)
  );
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.24),
    0 12px 28px rgba(6, 10, 26, 0.3);
}
.is-night .nav-list {
  --fluid-tone: rgba(255, 255, 255, 0.1);
}
.is-night .nav-pill {
  border-color: rgba(255, 255, 255, 0.24);
  background: linear-gradient(100deg, rgba(255, 255, 255, 0.22), rgba(255, 255, 255, 0.08));
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.3),
    0 4px 14px rgba(6, 10, 26, 0.26);
}
.is-night .nav-item {
  text-shadow: 0 0 8px rgba(8, 13, 32, 0.9), 0 0 3px rgba(8, 13, 32, 0.7);
}
.is-night .nav-icon,
.is-night .nav-item.active .nav-icon {
  border-color: rgba(255, 255, 255, 0.2);
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.2), rgba(255, 255, 255, 0.07));
}
.is-night .nav-item:active .nav-icon {
  background: rgba(255, 255, 255, 0.3);
}
.is-night :is(.now-playing, .sidebar-foot) {
  border-color: rgba(255, 255, 255, 0.16);
  background: rgba(12, 18, 38, 0.56);
}
.is-night .sidebar .btn-primary {
  background: #f5f7fc;
  color: #0f131a;
}
.is-night .sidebar .btn-primary:hover {
  background: #fff;
}
.is-night .sidebar :is(.btn-ghost, .icon-btn):hover:not(:disabled),
.is-night .account-link:hover {
  background: rgba(255, 255, 255, 0.1);
}
.is-night .motion-track {
  background: rgba(255, 255, 255, 0.26);
}
.is-night .motion-switch[aria-checked='true'] .motion-track {
  background: var(--accent);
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
  .sidebar-art::before,
  .tip-enter-active,
  .tip-leave-active {
    transition: none;
  }
}
</style>
