<template>
  <section v-tilt="14" class="card liquid-glass profile-card">
    <div class="card-content">
      <div class="top">
        <img
          class="avatar"
          :src="mediaUrl(avatar, 320)"
          :alt="displayName"
          width="96"
          height="96"
          decoding="async"
        />
        <div class="intro">
          <h2>{{ displayName }}</h2>
          <p>{{ bio }}</p>
        </div>
      </div>

      <div class="bottom">
        <div class="stats">
          <div class="stat">
            <strong>{{ articleCount }}</strong>
            <span>文章</span>
          </div>
          <div class="stat">
            <strong>{{ projectCount }}</strong>
            <span>项目</span>
          </div>
          <div class="stat">
            <strong>{{ photoCount }}</strong>
            <span>照片</span>
          </div>
        </div>

        <div class="platforms">
          <template
            v-for="(link, index) in socialLinks"
            :key="`${link.label}-${index}`"
          >
            <a
              v-if="link.url"
              class="platform-button"
              :href="link.url"
              :target="externalTarget(link.url)"
              :rel="externalRel(link.url)"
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
import { mediaUrl } from '../utils/media.js'

defineProps({
  avatar: { type: String, default: '/avatar.jpg' },
  displayName: { type: String, default: 'wapl' },
  bio: { type: String, default: '一个穷逼' },
  socialLinks: { type: Array, default: () => [] },
  articleCount: { type: Number, default: 0 },
  projectCount: { type: Number, default: 0 },
  photoCount: { type: Number, default: 0 }
})

const shared = ref(false)
let shareTimer = null

function isExternal(url) {
  return /^https?:\/\//i.test(String(url || ''))
}

function externalTarget(url) {
  return isExternal(url) ? '_blank' : undefined
}

function externalRel(url) {
  return isExternal(url) ? 'noopener noreferrer' : undefined
}

async function sharePage() {
  const url = window.location.href
  try {
    if (!navigator.clipboard?.writeText) throw new Error('clipboard unavailable')
    await navigator.clipboard.writeText(url)
    shared.value = true
    if (shareTimer) window.clearTimeout(shareTimer)
    shareTimer = window.setTimeout(() => {
      shared.value = false
      shareTimer = null
    }, 1600)
  } catch {
    window.prompt('复制当前页面链接', url)
  }
}

onBeforeUnmount(() => {
  if (shareTimer) window.clearTimeout(shareTimer)
})
</script>

<style scoped>
.card {
  position: relative;
  overflow: hidden;
  border-radius: 24px;
  color: #12263f;
}
.card-content {
  position: relative;
  height: 100%;
  padding: 28px 30px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.top {
  display: flex;
  align-items: center;
  gap: 22px;
}
.avatar {
  width: 96px;
  height: 96px;
  border-radius: 50%;
  object-fit: cover;
  border: 3px solid rgba(255, 255, 255, 0.9);
  box-shadow: 0 10px 28px rgba(80, 170, 255, 0.35);
  flex-shrink: 0;
}
.intro h2 {
  margin: 0 0 8px;
  font-size: 34px;
  line-height: 1.1;
}
.intro p {
  margin: 0;
  color: var(--text-body);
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
}
.stat strong {
  font-size: 30px;
  line-height: 1;
  color: #2563eb;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}
.stat:nth-child(2) strong { color: #9333ea; }
.stat:nth-child(3) strong { color: #e11d48; }
.stat span {
  margin-top: 6px;
  font-size: 13px;
  font-weight: var(--font-weight-ui);
  color: #35506e;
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
  transition: transform 0.15s ease, background 0.2s ease;
}
.platform-button:hover:not(:disabled) {
  transform: translateY(-2px);
  background: #fff;
}
.platform-button:disabled {
  opacity: 0.42;
  cursor: not-allowed;
}
</style>
