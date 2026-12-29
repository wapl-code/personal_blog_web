<template>
  <div class="site-shell">
    <div class="home-bg"><ShootingStars /></div>
    <div class="site-frame">
      <header class="mobile-topbar" :inert="drawerOpen">
        <button
          type="button"
          class="mobile-menu"
          aria-label="打开导航"
          aria-controls="site-sidebar"
          :aria-expanded="drawerOpen"
          @click="drawerOpen = true"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 7h16M4 12h16M4 17h16" />
          </svg>
        </button>
        <span class="mobile-title">
          {{ siteStore.siteTitle }}
        </span>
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
      />
      <main ref="main" class="site-main" tabindex="-1" :inert="drawerOpen">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import ShootingStars from '../components/ShootingStars.vue'
import Sidebar from '../components/Sidebar.vue'
import { useAuthStore } from '../stores/auth.js'
import { useMusicStore } from '../stores/music.js'
import { useSiteStore } from '../stores/site.js'

const route = useRoute()
const authStore = useAuthStore()
const musicStore = useMusicStore()
const siteStore = useSiteStore()
const main = ref(null)
const drawerOpen = ref(false)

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

narrowQuery.addEventListener('change', updateNarrow)
onBeforeUnmount(() => narrowQuery.removeEventListener('change', updateNarrow))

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
  color: #fff;
}
.mobile-topbar {
  display: none;
}
.mobile-backdrop {
  display: none;
}
.home-bg {
  position: fixed;
  inset: 0;
  z-index: 0;
  overflow: hidden;
  background: url('/home-bg-together.jpg') center / cover no-repeat;
  pointer-events: none;
}
.site-frame {
  position: relative;
  z-index: 1;
  display: flex;
  height: 100vh;
  height: 100dvh;
  overflow: hidden;
}
.site-main {
  flex: 1;
  min-width: 0;
  height: 100vh;
  overflow: hidden;
  padding: 0;
  outline: none;
}
@media (max-width: 900px) {
  .site-frame {
    flex-direction: column;
  }
  .mobile-topbar {
    display: flex;
    align-items: center;
    flex-shrink: 0;
    gap: 12px;
    height: 58px;
    padding: 0 14px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.28);
    background: rgba(4, 12, 28, 0.42);
    -webkit-backdrop-filter: blur(18px) saturate(1.3);
    backdrop-filter: blur(18px) saturate(1.3);
    color: #fff;
  }
  .mobile-menu {
    display: grid;
    width: 44px;
    height: 44px;
    flex: none;
    padding: 0;
    place-items: center;
    border: 1px solid rgba(255, 255, 255, 0.4);
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.16);
    color: #fff;
    cursor: pointer;
  }
  .mobile-menu:focus-visible {
    outline: 2px solid #a6dfff;
    outline-offset: 2px;
  }
  .mobile-menu svg {
    width: 21px;
    height: 21px;
    fill: none;
    stroke: currentColor;
    stroke-linecap: round;
    stroke-width: 1.8;
  }
  .mobile-title {
    min-width: 0;
    overflow: hidden;
    font-family: var(--font-body);
    font-size: 17px;
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .mobile-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 40;
    background: rgba(2, 6, 23, 0.45);
    -webkit-backdrop-filter: blur(3px);
    backdrop-filter: blur(3px);
  }
  .backdrop-enter-active,
  .backdrop-leave-active {
    transition: opacity 0.28s ease;
  }
  .backdrop-enter-from,
  .backdrop-leave-to {
    opacity: 0;
  }
  .site-main {
    flex: 1;
    width: 100%;
    height: auto;
    min-height: 0;
  }
}
</style>
