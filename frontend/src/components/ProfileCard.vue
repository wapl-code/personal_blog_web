<template>
  <section v-tilt="14" class="card liquid-glass profile-card">
    <div class="card-content">
      <div class="top">
        <div class="avatar-halo">
          <img
            class="avatar"
            :src="mediaUrl(avatar, 320)"
            :alt="displayName"
            width="96"
            height="96"
            decoding="async"
          />
        </div>
        <div class="intro">
          <h2>{{ displayName }}</h2>
          <p>{{ bio }}</p>
        </div>
      </div>

      <div class="bottom">
        <div class="stats">
          <RouterLink
            v-for="(stat, index) in stats"
            :key="stat.label"
            class="stat"
            :class="`tone-${stat.tone}`"
            :to="stat.to"
          >
            <strong>{{ shownValues[index] ?? '–' }}</strong>
            <span>{{ stat.label }}</span>
          </RouterLink>
        </div>

        <div class="platforms">
          <template
            v-for="(link, index) in socialLinks"
            :key="`${link.label}-${index}`"
          >
            <a
              v-if="safeHref(link.url)"
              class="platform-button"
              v-bind="linkAttrs(link.url)"
              :title="link.label"
              :aria-label="link.label"
            >
              <PlatformIcon :label="link.label" />
            </a>
            <button
              v-else
              type="button"
              class="platform-button"
              disabled
              :title="`${link.label} 链接待配置`"
              :aria-label="`${link.label} 链接待配置`"
            >
              <PlatformIcon :label="link.label" />
            </button>
          </template>
          <button
            type="button"
            class="platform-button"
            :title="shared ? '链接已复制' : '复制当前页面链接'"
            aria-label="复制当前页面链接"
            @click="sharePage"
          >
            <PlatformIcon :name="shared ? 'check' : 'share'" />
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onBeforeUnmount, ref } from 'vue'
import PlatformIcon from './PlatformIcon.vue'
import { useCountUp } from '../composables/useCountUp.js'
import { copyText } from '../utils/clipboard.js'
import { linkAttrs, safeHref } from '../utils/links.js'
import { mediaUrl } from '../utils/media.js'

const props = defineProps({
  avatar: { type: String, default: '/avatar.jpg' },
  displayName: { type: String, default: 'wapl' },
  bio: { type: String, default: '一个穷逼' },
  socialLinks: { type: Array, default: () => [] },
  // [{ label, value, to, tone }]，value 为空表示数量未知，显示「–」。
  stats: { type: Array, default: () => [] }
})

const shownValues = useCountUp(() => props.stats.map((stat) => stat.value))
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
.card {
  position: relative;
  overflow: hidden;
  border-radius: 28px;
  color: #12263f;
}
.card-content {
  position: relative;
  height: 100%;
  padding: 28px 30px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 20px;
}
.top {
  display: flex;
  align-items: center;
  gap: 22px;
}
/* 头像外圈：一圈慢慢转动的极光色，后面再叠一层同色的柔光。 */
.avatar-halo {
  position: relative;
  flex-shrink: 0;
  padding: 4px;
  border-radius: 50%;
  isolation: isolate;
}
.avatar-halo::before,
.avatar-halo::after {
  position: absolute;
  inset: 0;
  z-index: -1;
  border-radius: 50%;
  background: conic-gradient(
    #7dd3fc,
    #a78bfa 22%,
    #f9a8d4 42%,
    #fde68a 58%,
    #5eead4 78%,
    #7dd3fc
  );
  content: '';
  animation: halo-spin 14s linear infinite;
}
.avatar-halo::after {
  inset: -5px;
  z-index: -2;
  filter: blur(12px);
  opacity: 0.6;
}
@keyframes halo-spin {
  to {
    transform: rotate(360deg);
  }
}
.avatar {
  display: block;
  box-sizing: border-box;
  width: 96px;
  height: 96px;
  border: 3px solid #fff;
  border-radius: 50%;
  object-fit: cover;
  transition: transform 0.5s var(--ease-spring);
}
.avatar-halo:hover .avatar {
  transform: scale(1.05) rotate(-5deg);
}
.intro h2 {
  margin: 0 0 8px;
  font-size: 34px;
  line-height: 1.1;
}
.intro p {
  margin: 0;
  color: var(--glass-text);
  font-size: var(--body-font-size);
  line-height: var(--body-line-height);
}
.bottom {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
}
.stats {
  display: flex;
  gap: 34px;
}
.stat {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  border-radius: 8px;
  color: var(--glass-text);
  text-decoration: none;
  transition: transform var(--dur-base) var(--ease-spring);
}
.stat:hover {
  transform: translateY(-3px);
}
.stat:hover span {
  text-decoration: underline;
  text-underline-offset: 4px;
}
.stat:focus-visible,
.platform-button:focus-visible {
  outline: 2px solid var(--glass-link);
  outline-offset: 4px;
}
.stat strong {
  font-size: 30px;
  line-height: 1;
  color: #1d4ed8;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}
.stat.tone-projects strong { color: #7e22ce; }
.stat.tone-photos strong { color: #be123c; }
.stat span {
  margin-top: 6px;
  font-size: 13px;
  font-weight: var(--font-weight-ui);
  color: var(--glass-muted);
}
.platforms {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 10px;
}
.platform-button {
  display: grid;
  width: 44px;
  height: 44px;
  padding: 0;
  place-items: center;
  border: none;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.72);
  color: #12263f;
  font-size: 19px;
  text-decoration: none;
  cursor: pointer;
  box-shadow: 0 8px 20px rgba(18, 38, 63, 0.12);
  transition:
    transform 0.4s var(--ease-spring),
    background 0.2s ease,
    color 0.2s ease,
    box-shadow 0.3s ease;
}
.platform-button:hover:not(:disabled) {
  transform: translateY(-5px) scale(1.06);
  background: linear-gradient(135deg, #5b8cff, #8b5cf6);
  color: #fff;
  box-shadow: 0 14px 26px rgba(99, 102, 241, 0.4);
}
.platform-button:active:not(:disabled) {
  transform: translateY(-1px) scale(0.95);
  transition-duration: 0.1s;
}
.platform-button:disabled {
  opacity: 0.42;
  cursor: not-allowed;
}
/* 侧栏和播放器占去大半宽度时收紧间距，让统计和图标排在同一行。 */
@media (min-width: 701px) and (max-width: 1366px) {
  .bottom {
    gap: 12px;
  }
  .stats {
    gap: 20px;
  }
  .platforms {
    gap: 6px;
  }
  .platform-button {
    width: 38px;
    height: 38px;
    border-radius: 12px;
  }
}
@media (max-width: 700px) {
  .card-content {
    gap: 18px;
    padding: 18px;
  }
  .top {
    gap: 14px;
  }
  .avatar {
    width: 72px;
    height: 72px;
    border-width: 2px;
  }
  .intro h2 {
    margin-bottom: 5px;
    font-size: 28px;
  }
  .bottom {
    flex-direction: column;
    align-items: stretch;
    gap: 16px;
  }
  .stats {
    justify-content: space-between;
    gap: 12px;
  }
  .stat {
    flex: 1;
    align-items: center;
    min-width: 0;
  }
  .stat strong {
    font-size: 26px;
  }
  .stat span {
    white-space: nowrap;
  }
  .platforms {
    justify-content: flex-start;
    gap: 8px;
  }
  .platform-button {
    width: 40px;
    height: 40px;
    border-radius: 12px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .avatar-halo::before,
  .avatar-halo::after {
    animation: none;
  }
  .avatar,
  .stat,
  .platform-button {
    transition: none;
  }
  .avatar-halo:hover .avatar,
  .stat:hover,
  .platform-button:hover:not(:disabled) {
    transform: none;
  }
}
</style>
