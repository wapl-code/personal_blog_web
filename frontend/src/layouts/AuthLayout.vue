<template>
  <div class="auth-shell">
    <div class="auth-art" aria-hidden="true">
      <picture>
        <source type="image/webp" srcset="/earth.webp" />
        <img src="/earth.jpg" alt="" decoding="async" fetchpriority="high" />
      </picture>
    </div>
    <main class="auth-side">
      <div class="auth-panel">
        <div class="fish-row">
          <button
            type="button"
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
.auth-shell {
  display: flex;
  min-height: 100vh;
  min-height: 100dvh;
  background: var(--canvas);
}
.auth-art {
  position: relative;
  overflow: hidden;
  flex: 1;
  min-width: 0;
}
.auth-art img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 50% 60%;
  /* 原图上下各有一道黑边，放大一点裁掉。 */
  transform: scale(1.08);
}
/* 压暗高光，让右侧面板成为焦点。 */
.auth-art::after {
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, rgba(10, 13, 19, 0.1) 40%, rgba(10, 13, 19, 0.55));
  content: '';
}
.auth-side {
  display: flex;
  flex: none;
  width: 460px;
  padding: var(--sp-7) var(--sp-8);
  border-left: 1px solid var(--line);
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
  flex: none;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: none;
}
.fish-btn img {
  border-radius: 50%;
}
.fish-btn.spin {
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
  color: var(--text-2);
  font-size: var(--fs-sm);
  line-height: 1.5;
}
@media (max-width: 900px) {
  .auth-shell {
    flex-direction: column;
  }
  .auth-art {
    flex: none;
    height: 28vh;
    min-height: 160px;
  }
  .auth-art img {
    object-position: 50% 18%;
  }
  .auth-art::after {
    background: linear-gradient(180deg, transparent 40%, var(--canvas));
  }
  .auth-side {
    flex: 1;
    width: 100%;
    max-width: 460px;
    margin: 0 auto;
    padding: var(--sp-5) var(--sp-5) var(--sp-7);
    border-left: none;
  }
  .auth-panel {
    margin: 0;
  }
  .fish-row {
    margin-bottom: var(--sp-5);
  }
}
@media (prefers-reduced-motion: reduce) {
  .fish-btn.spin {
    animation: none;
  }
}
</style>
