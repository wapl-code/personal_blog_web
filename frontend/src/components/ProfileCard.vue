<template>
  <section class="hero" aria-label="站点介绍">
    <img
      class="hero-art"
      src="/home-bg-together.jpg"
      alt=""
      width="1215"
      height="648"
      decoding="async"
      fetchpriority="high"
    />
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
  position: relative;
  display: flex;
  align-items: flex-end;
  min-height: 380px;
  overflow: hidden;
  border-radius: var(--r-lg);
  background: var(--surface-1);
  isolation: isolate;
}
.hero-art {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 50% 22%;
}
/* 只压暗文字所在的下半部分，天空保持原样。 */
.hero::before {
  position: absolute;
  inset: 0;
  z-index: 1;
  background: linear-gradient(
    180deg,
    rgba(10, 13, 19, 0) 30%,
    rgba(10, 13, 19, 0.62) 68%,
    rgba(10, 13, 19, 0.9) 100%
  );
  content: '';
}
.hero::after {
  position: absolute;
  inset: 0;
  z-index: 1;
  border-radius: inherit;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.09);
  content: '';
  pointer-events: none;
}
.hero-body {
  position: relative;
  z-index: 2;
  display: flex;
  flex: 1;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--sp-5);
  min-width: 0;
  padding: var(--sp-6);
}
.hero-main {
  display: flex;
  align-items: flex-end;
  gap: var(--sp-5);
  min-width: 0;
}
.hero-avatar {
  --avatar-size: 84px;
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.22);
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
  max-width: 34em;
  margin-top: var(--sp-2);
  color: rgba(236, 238, 242, 0.86);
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
  color: rgba(236, 238, 242, 0.74);
  font-size: 14px;
  text-decoration: none;
  transition: color var(--dur-1) ease;
}
.hero-stats strong {
  color: var(--text-1);
  font-variant-numeric: tabular-nums;
}
.hero-stats a:hover {
  color: var(--text-1);
}
.hero-side {
  display: flex;
  flex: none;
  align-items: center;
  gap: var(--sp-4);
}
.hero-links {
  display: flex;
}
.hero-links .icon-btn {
  color: rgba(236, 238, 242, 0.8);
}
@media (max-width: 1100px) {
  .hero-body {
    align-items: stretch;
    flex-direction: column;
  }
  .hero-side {
    justify-content: space-between;
  }
}
@media (max-width: 600px) {
  .hero {
    min-height: 420px;
  }
  .hero-art {
    object-position: 46% 0;
  }
  .hero-body {
    gap: var(--sp-4);
    padding: var(--sp-4);
  }
  .hero-main {
    align-items: flex-start;
    flex-direction: column;
    gap: var(--sp-3);
  }
  .hero-avatar {
    --avatar-size: 64px;
  }
  .hero-side {
    align-items: stretch;
    flex-direction: column-reverse;
    gap: var(--sp-2);
  }
  .hero-links {
    margin-left: calc(-1 * var(--sp-3));
  }
}
@media (prefers-reduced-motion: reduce) {
  .hero-stats a {
    transition: none;
  }
}
</style>
