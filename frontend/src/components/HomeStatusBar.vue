<template>
  <footer v-tilt="8" class="home-status-bar liquid-glass" aria-label="站点状态">
    <div class="status-clock" aria-hidden="true">
      <span v-for="(char, index) in clock" :key="index" class="clock-cell">
        <Transition name="tick">
          <span :key="char" class="clock-char">{{ char }}</span>
        </Transition>
      </span>
    </div>

    <div class="status-main">
      <span class="status-dot" aria-hidden="true"></span>
      <span>系统已稳定运行：<strong>{{ uptime }}</strong></span>
    </div>

    <div v-if="footerLinks.length" class="status-badges">
      <a
        v-for="link in footerLinks"
        :key="`${link.label}-${link.url}`"
        class="status-link"
        v-bind="linkAttrs(link.url)"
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
  border-radius: 28px;
  color: var(--glass-muted);
  font-size: 13px;
}
.status-clock {
  position: relative;
  z-index: 1;
  display: flex;
  flex: 0 0 200px;
  align-items: center;
  justify-content: center;
  padding: 0 20px;
  overflow: hidden;
  background:
    radial-gradient(90% 160% at 0% 0%, rgba(99, 102, 241, 0.55), transparent 60%),
    radial-gradient(80% 160% at 100% 100%, rgba(56, 189, 248, 0.32), transparent 62%),
    #0a1830;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14);
  color: #fff;
  font-family: var(--font-mono);
  font-size: 26px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
/* 每一位单独翻动：新数字从下方滑入，旧数字向上滑出。 */
.clock-cell {
  position: relative;
  display: inline-block;
  width: 0.68em;
  height: 1.3em;
  overflow: hidden;
  line-height: 1.3;
  text-align: center;
  -webkit-mask-image: linear-gradient(transparent, #000 22%, #000 78%, transparent);
  mask-image: linear-gradient(transparent, #000 22%, #000 78%, transparent);
}
.clock-char {
  position: absolute;
  inset: 0;
}
.tick-enter-active,
.tick-leave-active {
  transition: transform 0.45s var(--ease-out), opacity 0.3s ease;
}
.tick-enter-from {
  opacity: 0;
  transform: translateY(80%);
}
.tick-leave-to {
  opacity: 0;
  transform: translateY(-80%);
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
  position: relative;
  width: 9px;
  height: 9px;
  flex: none;
  margin-right: 4px;
  border-radius: 50%;
  background: #16a34a;
}
.status-dot::after {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: #22c55e;
  content: '';
  animation: status-pulse 2.6s var(--ease-out) infinite;
}
.status-main strong {
  color: var(--glass-accent);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.status-badges {
  display: flex;
  flex: none;
  align-items: center;
  gap: 8px;
  padding: 0 22px;
  font-size: 11px;
  font-weight: 500;
  white-space: nowrap;
}
.status-badge,
.status-link {
  padding: 4px 11px;
  border: 1px solid rgba(255, 255, 255, 0.6);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.42);
}
.status-badge.tone-vue {
  color: #14532d;
}
.status-badge.tone-api {
  color: #134e4a;
}
.status-badge.tone-db {
  color: #1e40af;
}
.status-link {
  color: var(--glass-muted);
  text-decoration: none;
  transition: background 0.2s ease, transform 0.35s var(--ease-spring);
}
.status-link:hover {
  background: #fff;
  color: var(--glass-link);
  transform: translateY(-2px);
}
.status-link:focus-visible {
  outline: 2px solid var(--glass-link);
  outline-offset: 3px;
}
@media (prefers-reduced-motion: reduce) {
  .status-dot::after {
    animation: none;
  }
  .tick-enter-active,
  .tick-leave-active,
  .status-link {
    transition: none;
  }
}
@keyframes status-pulse {
  from {
    opacity: 0.65;
    transform: scale(1);
  }
  to {
    opacity: 0;
    transform: scale(2.9);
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
