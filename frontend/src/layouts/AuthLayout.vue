<template>
  <div class="auth-shell">
    <div class="auth-art" aria-hidden="true">
      <picture>
        <source type="image/webp" srcset="/earth.webp" />
        <img src="/earth.jpg" alt="" decoding="async" fetchpriority="high" />
      </picture>
    </div>
    <main v-tilt="0" class="auth-side">
      <div class="auth-panel">
        <div class="fish-row">
          <button
            type="button"
            v-tilt="14"
            class="fish-btn"
            :class="{ spin: spinning }"
            aria-label="戳一下大肥鱼"
            @click="onFishClick"
          >
            <img src="/dafeiyu-160.webp" alt="" width="44" height="44" decoding="async" />
          </button>
          <p class="bubble" aria-live="polite">{{ say }}</p>
        </div>
        <RouterView />
      </div>
    </main>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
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
/* 地球图铺满整屏，表单是浮在上面的一块纱雾玻璃。 */
.auth-shell {
  position: relative;
  display: flex;
  min-height: 100vh;
  min-height: 100dvh;
  padding: var(--sp-5);
  background: var(--canvas);
}
.auth-art {
  position: fixed;
  inset: 0;
  overflow: hidden;
}
.auth-art img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 62% 60%;
  /* 原图上下各有一道黑边，放大一点裁掉。 */
  transform: scale(1.08);
}
.auth-side {
  position: relative;
  display: flex;
  width: 448px;
  margin-left: auto;
  padding: var(--sp-7);
  border: 1px solid var(--line);
  border-radius: 28px;
  background:
    linear-gradient(155deg, rgba(255, 255, 255, 0.12), transparent 40%),
    rgba(13, 19, 40, 0.66);
  box-shadow: var(--highlight);
  -webkit-backdrop-filter: blur(26px) saturate(1.35);
  backdrop-filter: blur(26px) saturate(1.35);
}
.auth-panel {
  width: 100%;
  margin: auto 0;
}
.fish-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin-bottom: var(--sp-6);
}
.fish-btn {
  position: relative;
  flex: none;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: none;
}
.fish-btn img {
  border-radius: 50%;
}
.fish-btn.spin img {
  animation: fish-spin 0.6s var(--ease);
}
@keyframes fish-spin {
  to {
    transform: rotate(360deg);
  }
}
.bubble {
  padding: 7px var(--sp-3);
  border-radius: 4px var(--r-md) var(--r-md) var(--r-md);
  background: var(--surface-2);
  color: var(--text-1);
  font-size: var(--fs-sm);
  line-height: 1.5;
}
@media (max-width: 900px) {
  .auth-shell {
    padding: 22vh var(--sp-4) var(--sp-4);
  }
  .auth-art img {
    object-position: 50% 18%;
  }
  .auth-side {
    width: 100%;
    max-width: 460px;
    margin: 0 auto;
    padding: var(--sp-5);
  }
  .auth-panel {
    margin: 0;
  }
  .fish-row {
    margin-bottom: var(--sp-5);
  }
}
@media (prefers-reduced-motion: reduce) {
  .fish-btn.spin img {
    animation: none;
  }
}
</style>
