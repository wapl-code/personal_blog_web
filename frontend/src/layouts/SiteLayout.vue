<template>
  <div class="site-shell">
    <div class="site-sky" :class="{ 'is-dim': route.path !== '/' }" aria-hidden="true"></div>
    <div class="site-frame">
      <header class="mobile-topbar" :inert="drawerOpen">
        <RouterLink class="mobile-brand" to="/" title="回到首页">
          <img src="/dafeiyu-160.webp" alt="" width="32" height="32" decoding="async" />
          <strong>{{ siteStore.siteTitle }}</strong>
        </RouterLink>
        <button
          type="button"
          class="icon-btn"
          aria-label="搜索"
          aria-haspopup="dialog"
          @click="searchOpen = true"
        >
          <AppIcon name="search" :size="20" />
        </button>
      </header>
      <Transition name="backdrop">
        <div
          v-if="drawerOpen"
          class="mobile-backdrop"
          aria-hidden="true"
          @click="drawerOpen = false"
        ></div>
      </Transition>
      <Sidebar
        id="site-sidebar"
        :mobile-open="drawerOpen"
        :narrow="narrow"
        @close="drawerOpen = false"
        @navigate="closeAfterNavigation"
        @search="searchOpen = true"
      />
      <main ref="main" class="site-main" tabindex="-1" :inert="drawerOpen">
        <RouterView />
      </main>
      <MobileDock v-if="narrow" :open="drawerOpen" :inert="drawerOpen" @more="drawerOpen = true" />
    </div>
    <TrackVideo v-if="musicStore.videoTrack" />
    <SearchPalette v-if="searchOpen" @close="searchOpen = false" />
  </div>
</template>

<script setup>
import { defineAsyncComponent, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import MobileDock from '../components/MobileDock.vue'
import Sidebar from '../components/Sidebar.vue'
import AppIcon from '../components/ui/AppIcon.vue'
import { useAuthStore } from '../stores/auth.js'
import { useMusicStore } from '../stores/music.js'
import { useSiteStore } from '../stores/site.js'

const SearchPalette = defineAsyncComponent(() => import('../components/SearchPalette.vue'))
const TrackVideo = defineAsyncComponent(() => import('../components/TrackVideo.vue'))

const route = useRoute()
const authStore = useAuthStore()
const musicStore = useMusicStore()
const siteStore = useSiteStore()
const main = ref(null)
const drawerOpen = ref(false)
const searchOpen = ref(false)

// 与样式中的 900px 断点一致：窄屏时侧栏是抽屉，关闭后不能再获得焦点。
const narrowQuery = window.matchMedia('(max-width: 900px)')
const narrow = ref(narrowQuery.matches)

function updateNarrow(event) {
  narrow.value = event.matches
  drawerOpen.value = false
}

async function closeAfterNavigation() {
  if (!drawerOpen.value) return
  drawerOpen.value = false
  await nextTick()
  main.value?.focus({ preventScroll: true })
}

// Ctrl+K（Mac 为 ⌘K）打开或关闭搜索；其他弹窗打开时不抢。
function onKeydown(event) {
  if (!(event.ctrlKey || event.metaKey) || event.altKey || event.shiftKey) return
  if (event.key.toLowerCase() !== 'k') return
  event.preventDefault()
  if (event.repeat) return
  if (searchOpen.value) {
    searchOpen.value = false
  } else if (!document.querySelector('[aria-modal="true"]')) {
    drawerOpen.value = false
    searchOpen.value = true
  }
}

narrowQuery.addEventListener('change', updateNarrow)
window.addEventListener('keydown', onKeydown)
onBeforeUnmount(() => {
  narrowQuery.removeEventListener('change', updateNarrow)
  window.removeEventListener('keydown', onKeydown)
})

watch(() => route.fullPath, closeAfterNavigation)

// 音乐需要登录；访客在公开页面登录后也会从这里开始加载。
watch(
  () => authStore.isAuthenticated,
  (authenticated) => {
    if (authenticated) void musicStore.initialize()
  },
  { immediate: true }
)
</script>

<style scoped>
.site-shell {
  position: relative;
  height: 100vh;
  height: 100dvh;
  overflow: hidden;
}
.site-sky {
  position: absolute;
  inset: 0;
  /* 换图请用 tools/set_background.py，会同时生成电脑版和手机版。 */
  background:
    linear-gradient(180deg, rgba(10, 16, 36, 0.1), rgba(10, 16, 36, 0.34)),
    var(--sky-image, url('/home-bg.webp')) center / cover no-repeat;
  pointer-events: none;
}
/* 竖屏只看得到画面中间，用裁好的小图；条件与 index.html 的预加载一致。 */
@media (max-aspect-ratio: 3/4) {
  .site-sky {
    --sky-image: url('/home-bg-phone.webp');
  }
}
/* 首页展示画面；其他页面以内容为主，背景退后。 */
.site-sky::after {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(10, 16, 36, 0.46), rgba(10, 16, 36, 0.6));
  content: '';
  opacity: 0;
  transition: opacity var(--dur-3) ease;
}
.site-sky.is-dim::after {
  opacity: 1;
}
.site-frame {
  position: relative;
  display: flex;
  height: 100%;
}
.site-main {
  position: relative;
  flex: 1;
  min-width: 0;
  overflow: hidden;
  outline: none;
}
.mobile-topbar,
.mobile-backdrop {
  display: none;
}
@media (max-width: 900px) {
  .site-frame {
    flex-direction: column;
  }
  .mobile-topbar {
    display: flex;
    flex: none;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    height: 56px;
    padding: 0 var(--sp-4);
    border-bottom: 1px solid var(--line);
    background: rgba(12, 18, 36, 0.62);
    -webkit-backdrop-filter: blur(18px);
    backdrop-filter: blur(18px);
  }
  .mobile-brand {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    min-width: 0;
    min-height: 44px;
    color: var(--text-1);
    text-decoration: none;
  }
  .mobile-brand img {
    flex: none;
    border-radius: var(--r-md);
  }
  .mobile-brand strong {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .mobile-backdrop {
    position: fixed;
    inset: 0;
    z-index: 40;
    display: block;
    background: var(--scrim);
  }
  .backdrop-enter-active,
  .backdrop-leave-active {
    transition: opacity var(--dur-3) ease;
  }
  .backdrop-enter-from,
  .backdrop-leave-to {
    opacity: 0;
  }
  .site-main {
    min-height: 0;
    /* 底部停靠栏盖住的高度，页面底部要多留这么多。 */
    --dock-space: calc(76px + env(safe-area-inset-bottom));
  }
}
@media (prefers-reduced-motion: reduce) {
  .site-sky::after,
  .backdrop-enter-active,
  .backdrop-leave-active {
    transition: none;
  }
}
</style>
