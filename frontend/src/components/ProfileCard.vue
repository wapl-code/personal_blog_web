<template>
  <section class="hero card" aria-label="站点介绍">
    <div class="hero-body">
      <div class="hero-main">
        <InitialAvatar
          class="hero-avatar"
          :name="displayName"
          :src="mediaUrl(avatar, 320) || ''"
        />
        <div class="hero-text">
          <h1>{{ displayName }}</h1>
          <p v-if="bio" class="hero-bio">{{ bio }}</p>
          <ul v-if="stats.length" class="hero-stats">
            <li v-for="stat in stats" :key="stat.label">
              <RouterLink :to="stat.to">
                <strong>{{ stat.value ?? '–' }}</strong> {{ stat.unit }}{{ stat.label }}
              </RouterLink>
            </li>
          </ul>
        </div>
      </div>

      <div class="hero-side">
        <div class="hero-links">
          <template v-for="(link, index) in socialLinks" :key="`${link.label}-${index}`">
            <a
              v-if="safeHref(link.url)"
              class="icon-btn"
              v-bind="linkAttrs(link.url)"
              :title="link.label"
              :aria-label="link.label"
            >
              <PlatformIcon :label="link.label" />
            </a>
            <button
              v-else
              type="button"
              class="icon-btn"
              disabled
              :title="`${link.label} 链接待配置`"
              :aria-label="`${link.label} 链接待配置`"
            >
              <PlatformIcon :label="link.label" />
            </button>
          </template>
          <button
            type="button"
            class="icon-btn"
            :title="shared ? '链接已复制' : '复制当前页面链接'"
            aria-label="复制当前页面链接"
            @click="sharePage"
          >
            <AppIcon :name="shared ? 'check' : 'share'" />
          </button>
          <span class="visually-hidden" role="status">{{ shared ? '链接已复制' : '' }}</span>
        </div>
        <RouterLink v-if="action" class="btn btn-primary" :to="action.to">
          {{ action.label }}
          <AppIcon name="arrow-right" :size="16" />
        </RouterLink>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onBeforeUnmount, ref } from 'vue'
import PlatformIcon from './PlatformIcon.vue'
import AppIcon from './ui/AppIcon.vue'
import InitialAvatar from './ui/InitialAvatar.vue'
import { copyText } from '../utils/clipboard.js'
import { linkAttrs, safeHref } from '../utils/links.js'
import { mediaUrl } from '../utils/media.js'

defineProps({
  avatar: { type: String, default: '' },
  // 站点设置里可能是空的，由父组件换成站点标题。
  displayName: { type: String, required: true },
  bio: { type: String, default: '' },
  socialLinks: { type: Array, default: () => [] },
  // [{ label, value, unit, to }]，value 为空表示数量未知，显示「–」。
  stats: { type: Array, default: () => [] },
  // 主按钮：{ label, to }
  action: { type: Object, default: null }
})

const shared = ref(false)
let shareTimer = null

async function sharePage() {
  const url = window.location.href
  if (!(await copyText(url))) {
    window.prompt('复制当前页面链接', url)
    return
  }
  shared.value = true
  if (shareTimer) window.clearTimeout(shareTimer)
  shareTimer = window.setTimeout(() => {
    shared.value = false
    shareTimer = null
  }, 1600)
}

onBeforeUnmount(() => {
  if (shareTimer) window.clearTimeout(shareTimer)
})
</script>

<style scoped>
.hero {
  display: flex;
  padding: var(--sp-6);
}
.hero-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  justify-content: space-between;
  gap: var(--sp-5);
  min-width: 0;
}
.hero-main {
  display: flex;
  align-items: center;
  gap: var(--sp-5);
  min-width: 0;
}
.hero-avatar {
  --avatar-size: 104px;
  border: 3px solid rgba(255, 255, 255, 0.9);
}
.hero-text {
  min-width: 0;
}
.hero h1 {
  font-size: var(--fs-2xl);
  line-height: 1.15;
  overflow-wrap: anywhere;
}
.hero-bio {
  margin-top: var(--sp-2);
  color: var(--text-2);
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.hero-stats {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1) var(--sp-5);
  margin: var(--sp-3) 0 0;
  padding: 0;
  list-style: none;
}
.hero-stats a {
  border-radius: 4px;
  color: var(--text-2);
  font-size: 14px;
  text-decoration: none;
}
.hero-stats a:hover {
  color: #fff;
}
.hero-stats strong {
  color: #fff;
  font-size: var(--fs-md);
  font-variant-numeric: tabular-nums;
}
.hero-side {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-3);
}
.hero-links {
  display: flex;
  margin-left: -11px;
}
.hero-links .icon-btn {
  color: var(--text-1);
}
@media (max-width: 600px) {
  .hero {
    padding: var(--sp-5);
  }
  .hero-main {
    gap: var(--sp-4);
  }
  .hero-avatar {
    --avatar-size: 76px;
  }
  .hero-side .btn {
    width: 100%;
    order: -1;
  }
}
/* 敞开式：资料直接放在夜空画上，不加卡片。 */
:global(:root[data-glass='clear'] .hero.card) {
  min-height: 420px;
  padding: var(--sp-5) var(--sp-3);
  border-color: transparent;
  background: none;
  box-shadow: none;
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
  text-shadow: 0 1px 14px rgba(6, 10, 26, 0.75), 0 0 3px rgba(6, 10, 26, 0.5);
}
:global(:root[data-glass='clear'] .hero.card .btn) {
  text-shadow: none;
}
:global(:root[data-glass='clear'] .hero.card .hero-side) {
  align-items: flex-start;
  flex-direction: column-reverse;
}
:global(:root[data-glass='clear'] .hero.card .hero-side .btn) {
  width: auto;
}
:global(:root[data-glass='clear'] .hero.card .hero-main) {
  align-items: flex-start;
}
</style>
