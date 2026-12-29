<template>
  <BootScreen
    v-if="!ready"
    :message="bootMessage"
    :busy="authStore.initializing"
    :action="authStore.initError ? '重试' : '刷新页面'"
    @retry="retryBoot"
  />
  <RouterView v-else />

  <div v-if="ready && pageFailure.message" class="page-failure" role="alert">
    <p>{{ pageFailure.message }}</p>
    <button type="button" class="btn btn-secondary btn-sm" @click="openFresh(pageFailure.href)">刷新页面</button>
    <button
      type="button"
      class="icon-btn"
      aria-label="关闭提示"
      @click="clearFailure"
    >
      <AppIcon name="close" />
    </button>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import BootScreen from './components/BootScreen.vue'
import AppIcon from './components/ui/AppIcon.vue'
import { clearFailure, openFresh, pageFailure } from './router/recovery.js'
import { useAuthStore } from './stores/auth.js'

const RETRY_INTERVAL = 15000

const route = useRoute()
const authStore = useAuthStore()
// 首次导航完成前没有匹配到的页面，显示启动页。
const ready = computed(() => route.matched.length > 0)
const bootMessage = computed(() => authStore.initError || pageFailure.message)
let retryTimer = null

function retryBoot() {
  if (authStore.initError) void authStore.ensureInitialized()
  else openFresh(pageFailure.href)
}

function retryWhenOnline() {
  if (authStore.initError) void authStore.ensureInitialized()
}

// 服务器重启通常很快结束，停在错误页时定期自动重试。
watch(
  () => Boolean(authStore.initError) && !authStore.initializing,
  (waiting) => {
    clearTimeout(retryTimer)
    if (waiting) retryTimer = setTimeout(retryWhenOnline, RETRY_INTERVAL)
  }
)

onMounted(() => window.addEventListener('online', retryWhenOnline))
onBeforeUnmount(() => {
  clearTimeout(retryTimer)
  window.removeEventListener('online', retryWhenOnline)
})
</script>

<style scoped>
.page-failure {
  position: fixed;
  top: var(--sp-4);
  left: 50%;
  z-index: 1000;
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  width: max-content;
  max-width: calc(100vw - 32px);
  padding: var(--sp-2) var(--sp-2) var(--sp-2) var(--sp-4);
  border: 1px solid rgba(240, 147, 138, 0.4);
  border-radius: var(--r-lg);
  background: var(--surface-solid);
  box-shadow: var(--shadow-pop);
  font-size: 14px;
  line-height: 1.6;
  transform: translateX(-50%);
}
</style>
