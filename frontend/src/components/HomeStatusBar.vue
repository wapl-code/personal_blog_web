<template>
  <footer class="status" aria-label="站点状态">
    <p>
      <span class="status-clock" aria-hidden="true">{{ clock }}</span>
      <span>已稳定运行 {{ uptime }}</span>
    </p>
    <ul v-if="footerLinks.length" class="status-list">
      <li v-for="link in footerLinks" :key="`${link.label}-${link.url}`">
        <a class="text-link" v-bind="linkAttrs(link.url)">{{ link.label }}</a>
      </li>
    </ul>
    <ul v-else-if="statusBadges.length" class="status-list">
      <li v-for="badge in statusBadges" :key="badge.label">{{ badge.label }}</li>
    </ul>
  </footer>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useSiteStore } from '../stores/site.js'
import { linkAttrs, safeHref } from '../utils/links.js'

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
    (link) => link.label && safeHref(link.url)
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
  return `${days} 天 ${hours} 小时 ${minutes} 分`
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
.status {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-2) var(--sp-5);
  padding-top: var(--sp-5);
  border-top: 1px solid var(--line);
  color: var(--text-3);
  font-size: var(--fs-sm);
  font-variant-numeric: tabular-nums;
}
.status p,
.status-list {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1) var(--sp-4);
}
.status-clock {
  color: var(--text-2);
  font-family: var(--font-mono);
}
.status-list {
  margin: 0;
  padding: 0;
  list-style: none;
}
.status-list .text-link {
  color: inherit;
  font-size: inherit;
}
.status-list .text-link:hover {
  color: var(--text-1);
}
</style>
