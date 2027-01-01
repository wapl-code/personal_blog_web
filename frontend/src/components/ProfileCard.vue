<template>
  <section class="hero" aria-label="站点介绍">
    <div class="hero-body">
      <div class="hero-main">
        <span v-tilt class="hero-avatar">
          <InitialAvatar :name="displayName" :src="mediaUrl(avatar, 320) || ''" />
        </span>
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
        <div v-liquid class="hero-links liquid">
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
/* 资料直接写在夜空画上，不加卡片，让画面露出来。 */
.hero {
  position: relative;
  display: flex;
  min-height: 420px;
  padding: var(--sp-5) var(--sp-3);
  text-shadow: var(--sky-shadow);
}
/* 左上角一片柔和的暗影，保证文字压在彗星上也清楚。 */
.hero::before {
  position: absolute;
  inset: -60px 0 30% -60px;
  background: radial-gradient(ellipse at 28% 34%, rgba(8, 13, 32, 0.72), rgba(8, 13, 32, 0.4) 45%, transparent 72%);
  content: '';
  pointer-events: none;
}
.hero-body {
  position: relative;
  display: flex;
  flex: 1;
  flex-direction: column;
  justify-content: space-between;
  gap: var(--sp-5);
  min-width: 0;
}
.hero-main {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-5);
  min-width: 0;
}
.hero-avatar {
  --avatar-size: 98px;
  position: relative;
  flex: none;
  overflow: hidden;
  border: 3px solid rgba(255, 255, 255, 0.9);
  border-radius: 50%;
  box-shadow: 0 10px 28px rgba(6, 10, 26, 0.4);
}
/* 头像在圆框里反向移动，像隔着窗户看。 */
.hero-avatar[data-tilt='on'] > * {
  scale: calc(1 + var(--tilt-light) * 0.08);
  translate: calc(var(--tilt-x) * -7px) calc(var(--tilt-y) * -7px);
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
  max-width: 24em;
  margin-top: var(--sp-2);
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
  color: var(--text-1);
  font-size: 14px;
  text-decoration: none;
  text-underline-offset: 5px;
}
.hero-stats a:hover {
  text-decoration: underline;
}
.hero-stats strong {
  font-size: var(--fs-md);
  font-variant-numeric: tabular-nums;
}
.hero-side {
  display: flex;
  align-items: flex-start;
  flex-direction: column-reverse;
  gap: var(--sp-3);
}
.hero-side .btn {
  text-shadow: none;
}
/* 图标可能落在画面的任何位置，合用一块玻璃底。 */
.hero-links {
  /* 晚霞那一段很亮，要多压暗一些。 */
  --liquid-tone: brightness(0.42) saturate(1.45);
  display: flex;
  border-radius: var(--r-full);
}
.hero-links .icon-btn {
  border-radius: 50%;
  color: var(--text-1);
}
.hero-links .icon-btn:disabled {
  opacity: 0.55;
}
@media (max-width: 600px) {
  .hero {
    min-height: 440px;
    padding: var(--sp-3) var(--sp-1);
  }
  .hero::before {
    inset: -40px -14px 40%;
    background: linear-gradient(180deg, rgba(8, 13, 32, 0.66) 55%, transparent);
  }
  .hero-main {
    gap: var(--sp-4);
  }
  /* 按钮紧跟资料，下面整片留给画面里的人物。 */
  .hero-body {
    justify-content: flex-start;
    gap: var(--sp-4);
  }
  .hero-side {
    flex-flow: row-reverse wrap;
    align-items: center;
    justify-content: flex-end;
  }
  .hero-avatar {
    --avatar-size: 70px;
  }
  .hero-stats {
    gap: var(--sp-1) var(--sp-4);
  }
}
</style>
