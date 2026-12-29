<template>
  <div class="site-shell">
    <div class="site-sky" aria-hidden="true"></div>
    <div class="site-frame">
      <header class="mobile-topbar" :inert="drawerOpen">
        <button
          type="button"
          class="icon-btn"
          aria-label="打开导航"
          aria-controls="site-sidebar"
          :aria-expanded="drawerOpen"
          @click="drawerOpen = true"
        >
          <AppIcon name="menu" :size="20" />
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
import Sidebar from '../components/Sidebar.vue'
import AppIcon from '../components/ui/AppIcon.vue'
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
}
/* 静态星点，只在画布顶部，越往下越淡。 */
.site-sky {
  position: absolute;
  inset: 0 0 auto;
  height: 420px;
  background:
    radial-gradient(1px 1px at 12% 22%, rgba(255, 255, 255, 0.5), transparent),
    radial-gradient(1px 1px at 27% 58%, rgba(255, 255, 255, 0.28), transparent),
    radial-gradient(1.4px 1.4px at 41% 14%, rgba(255, 255, 255, 0.42), transparent),
    radial-gradient(1px 1px at 58% 40%, rgba(255, 255, 255, 0.3), transparent),
    radial-gradient(1px 1px at 66% 9%, rgba(255, 255, 255, 0.5), transparent),
    radial-gradient(1.4px 1.4px at 79% 30%, rgba(255, 255, 255, 0.34), transparent),
    radial-gradient(1px 1px at 91% 16%, rgba(255, 255, 255, 0.46), transparent),
    linear-gradient(180deg, #0f1520, transparent);
  mask-image: linear-gradient(#000 30%, transparent);
  pointer-events: none;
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
    gap: var(--sp-1);
    height: 56px;
    padding: 0 var(--sp-4) 0 var(--sp-2);
    border-bottom: 1px solid var(--line);
    background: var(--canvas);
  }
  .mobile-title {
    min-width: 0;
    overflow: hidden;
    font-weight: 600;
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
  }
}
@media (prefers-reduced-motion: reduce) {
  .backdrop-enter-active,
  .backdrop-leave-active {
    transition: none;
  }
}
</style>
