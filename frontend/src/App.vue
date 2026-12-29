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
    <button type="button" @click="openFresh(pageFailure.href)">刷新页面</button>
    <button
      type="button"
      class="page-failure-close"
      aria-label="关闭提示"
      @click="clearFailure"
    >
      ×
    </button>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import BootScreen from './components/BootScreen.vue'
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
  top: 18px;
  left: 50%;
  z-index: 1000;
  display: flex;
  align-items: center;
  gap: 10px;
  box-sizing: border-box;
  width: max-content;
  max-width: calc(100vw - 32px);
  padding: 10px 10px 10px 18px;
  border: 1px solid rgba(248, 113, 113, 0.55);
  border-radius: 16px;
  background: rgba(255, 241, 241, 0.97);
  box-shadow: 0 16px 40px rgba(4, 12, 28, 0.3);
  color: #7f1d1d;
  font-size: 14px;
  line-height: 1.6;
  transform: translateX(-50%);
}
.page-failure p {
  margin: 0;
}
.page-failure button {
  flex: none;
  min-height: 40px;
  padding: 6px 14px;
  border: 1px solid rgba(153, 27, 27, 0.35);
  border-radius: 10px;
  background: #fff;
  color: #991b1b;
  font-size: 13px;
  cursor: pointer;
}
.page-failure .page-failure-close {
  width: 40px;
  padding: 0;
  border-color: transparent;
  background: transparent;
  font-size: 20px;
  line-height: 1;
}
.page-failure button:focus-visible {
  outline: 2px solid #991b1b;
  outline-offset: 2px;
}
</style>
