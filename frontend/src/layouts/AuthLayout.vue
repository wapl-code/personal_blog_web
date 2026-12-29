<template>
  <div class="auth-shell">
    <div class="bg-earth" aria-hidden="true">
      <picture>
        <source media="(max-width: 820px)" type="image/webp" srcset="/earth-wide.webp" />
        <source type="image/webp" srcset="/earth.webp" />
        <source media="(max-width: 820px)" srcset="/earth-wide.jpg" />
        <img src="/earth.jpg" alt="" decoding="async" fetchpriority="high" />
      </picture>
      <ShootingStars />
    </div>
    <div class="auth-page">
      <div class="auth-panel">
        <div class="fish-row">
          <button
            type="button"
            class="fish-btn"
            :class="{ spin: spinning }"
            aria-label="戳一下大肥鱼"
            @click="onFishClick"
          >
            <img
              class="fish-icon"
              src="/dafeiyu-160.webp"
              alt=""
              width="52"
              height="52"
              decoding="async"
            />
          </button>
          <p class="bubble" aria-live="polite">{{ say }}</p>
        </div>
        <RouterView />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import ShootingStars from '../components/ShootingStars.vue'
import { useSiteStore } from '../stores/site.js'

const route = useRoute()
const routeSay = computed(() => route.meta.say || '来了？先报个名字。')
const say = ref(routeSay.value)
const spinning = ref(false)
let spinTimer = null
let lastQuip = -1

const quips = [
  '别戳了，头晕。',
  '今晚星星挺多的。',
  '我是鱼，不是按钮。',
  '日志还没翻页呢。',
  '再戳我就游走了。'
]

watch(
  () => route.fullPath,
  () => {
    say.value = routeSay.value
  }
)

function onFishClick() {
  spinning.value = true
  clearTimeout(spinTimer)
  spinTimer = setTimeout(() => {
    spinning.value = false
  }, 600)
  let index
  do {
    index = Math.floor(Math.random() * quips.length)
  } while (index === lastQuip)
  lastQuip = index
  say.value = quips[index]
}

// 标题和介绍加载完再替换默认文字，不阻塞登录表单。
onMounted(() => {
  void useSiteStore().ensurePublicLoaded()
})

onBeforeUnmount(() => {
  clearTimeout(spinTimer)
})
</script>

<style scoped>
.auth-shell {
  position: relative;
  z-index: 0;
  min-height: 100vh;
}
.auth-page {
  z-index: 1;
}
/* 地球缓慢靠近一次后停住。 */
.bg-earth img {
  animation: earth-near 14s var(--ease-out) both;
}
@keyframes earth-near {
  from {
    scale: 1.07;
  }
}
@media (prefers-reduced-motion: reduce) {
  .bg-earth img {
    animation: none;
  }
}
</style>
