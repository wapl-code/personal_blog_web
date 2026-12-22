<template>
  <footer v-tilt="8" class="home-status-bar liquid-glass" aria-label="站点状态">
    <div class="status-clock" aria-hidden="true">{{ clock }}</div>

    <div class="status-main">
      <span class="status-dot" aria-hidden="true"></span>
      <span>系统已稳定运行：<strong>{{ uptime }}</strong></span>
    </div>

    <div v-if="footerLinks.length" class="status-badges">
      <a
        v-for="link in footerLinks"
        :key="`${link.label}-${link.url}`"
        class="status-link"
        :href="link.url"
        target="_blank"
        rel="noopener noreferrer"
      >
        {{ link.label }}
      </a>
    </div>
    <div v-else class="status-badges">
      <span
        v-for="badge in statusBadges"
        :key="badge.label"
        class="status-badge"
        :class="`tone-${badge.tone}`"
      >
        {{ badge.label }}
      </span>
    </div>
  </footer>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useSiteStore } from '../stores/site.js'

const siteStore = useSiteStore()
const clock = ref('--:--:--')
const now = ref(Date.now())
const startedAt = computed(() => {
  const value = new Date(siteStore.settings.started_at).getTime()
  return Number.isFinite(value) ? value : Date.now()
})
const uptime = computed(() => formatUptime(now.value, startedAt.value))
const footerLinks = computed(() =>
  (siteStore.settings.footer_links || []).filter(
    (link) => link.label && link.url
  )
)
const statusBadges = computed(() => siteStore.settings.status_badges || [])
let timer = null

function pad(value) {
  return String(value).padStart(2, '0')
}

function formatUptime(current, start) {
  const totalSeconds = Math.max(0, Math.floor((current - start) / 1000))
  const days = Math.floor(totalSeconds / 86400)
  const hours = Math.floor((totalSeconds % 86400) / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60
  return `${days}天 ${hours}时${minutes}分${seconds}秒`
}

function updateClock() {
  const current = new Date()
  clock.value = `${pad(current.getHours())}:${pad(current.getMinutes())}:${pad(current.getSeconds())}`
  now.value = current.getTime()
}

onMounted(() => {
  updateClock()
  timer = setInterval(updateClock, 1000)
})

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.home-status-bar {
  display: flex;
  align-items: stretch;
  width: 100%;
  height: 64px;
  flex-shrink: 0;
  overflow: hidden;
  border-radius: 24px;
  color: #33465d;
  font-size: 13px;
}
.status-clock {
  position: relative;
  z-index: 1;
  display: grid;
  flex: 0 0 200px;
  place-items: center;
  padding: 0 20px;
  overflow: hidden;
  background: linear-gradient(180deg, #0e223e, #081629);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.1);
  color: #fff;
  font-family: var(--font-mono);
  font-size: 26px;
  font-weight: 600;
  letter-spacing: 0.08em;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.status-clock::after {
  position: absolute;
  top: 50%;
  right: 0;
  left: 0;
  height: 1px;
  background: rgba(0, 0, 0, 0.45);
  content: '';
  pointer-events: none;
}
.status-main {
  display: flex;
  flex: 1;
  align-items: center;
  min-width: 0;
  gap: 8px;
  padding: 0 22px;
  overflow: hidden;
  white-space: nowrap;
}
.status-dot {
  width: 8px;
  height: 8px;
  flex: none;
  border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 0 4px rgba(34, 197, 94, 0.14);
  animation: status-pulse 2s ease-in-out infinite;
}
.status-main strong {
  color: #4f46e5;
  font-weight: 600;
}
.status-badges {
  display: flex;
  flex: none;
  align-items: center;
  gap: 14px;
  padding: 0 22px;
  font-size: 11px;
  font-weight: 500;
  white-space: nowrap;
}
.status-badge.tone-vue {
  color: #16a34a;
}
.status-badge.tone-api {
  color: #0d9488;
}
.status-badge.tone-db {
  color: #2563eb;
}
.status-link {
  color: #3d5a7a;
  text-decoration: none;
  border-bottom: 1px dashed rgba(91, 122, 158, 0.55);
}
.status-link:hover {
  color: #2563eb;
}
@keyframes status-pulse {
  0%,
  100% {
    opacity: 0.75;
    transform: scale(1);
  }
  50% {
    opacity: 1;
    transform: scale(1.12);
  }
}
@media (max-width: 900px) {
  .home-status-bar {
    height: auto;
    flex-wrap: wrap;
  }
  .status-clock {
    flex: 1 0 100%;
    height: 58px;
  }
  .status-main {
    width: 100%;
    padding: 14px 18px;
    white-space: normal;
  }
  .status-badges {
    width: 100%;
    flex-wrap: wrap;
    padding: 0 18px 14px;
  }
}
</style>
