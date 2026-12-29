<template>
  <section class="message-page">
    <div v-reveal v-tilt="10" class="message-card liquid-glass">
      <img
        class="message-mark"
        src="/dafeiyu-160.webp"
        alt=""
        width="72"
        height="72"
        decoding="async"
      />
      <p v-if="route.meta.code" class="message-code" aria-hidden="true">
        {{ route.meta.code }}
      </p>
      <h1>{{ route.meta.title }}</h1>
      <p class="message-text">{{ route.meta.description }}</p>
      <div class="message-actions">
        <RouterLink to="/" class="message-button primary">回到首页</RouterLink>
        <button v-if="canGoBack" type="button" class="message-button" @click="router.back()">
          返回上一页
        </button>
      </div>
    </div>
  </section>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
// 直接打开地址时没有站内的上一页，不显示返回按钮。
const canGoBack = Boolean(window.history.state?.back)
</script>

<style scoped>
.message-page {
  display: grid;
  box-sizing: border-box;
  height: 100%;
  padding: 36px 48px;
  overflow-y: auto;
  place-items: center;
}
.message-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  box-sizing: border-box;
  width: min(100%, 520px);
  padding: 44px 40px 40px;
  border-radius: 28px;
  color: #12263f;
  text-align: center;
}
.message-mark {
  border-radius: 20px;
  box-shadow: 0 10px 26px rgba(18, 38, 63, 0.2);
  animation: mark-float 5s ease-in-out infinite;
}
@keyframes mark-float {
  50% {
    transform: translateY(-8px) rotate(-3deg);
  }
}
.message-code {
  margin: 20px 0 0;
  background: linear-gradient(100deg, #0369a1, #6d28d9 60%, #be185d);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  font-family: var(--font-mono);
  font-size: 64px;
  font-weight: 600;
  letter-spacing: 4px;
  line-height: 1.1;
  text-indent: 4px;
}
.message-card h1 {
  margin: 6px 0 10px;
  font-size: 30px;
  line-height: 1.3;
}
.message-text {
  max-width: 24em;
  margin: 0;
  color: var(--glass-muted);
  font-size: 15px;
  line-height: 1.8;
}
.message-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
  margin-top: 26px;
}
.message-button {
  box-sizing: border-box;
  min-height: 44px;
  padding: 9px 22px;
  border: 1px solid rgba(30, 58, 95, 0.25);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.7);
  color: #1e3a5f;
  font-size: 14px;
  line-height: 24px;
  text-decoration: none;
  cursor: pointer;
  transition: background 0.18s ease, transform 0.35s var(--ease-spring);
}
.message-button:hover {
  background: #fff;
  transform: translateY(-2px);
}
.message-button.primary {
  border-color: transparent;
  background: #1e3a5f;
  color: #fff;
}
.message-button.primary:hover {
  background: #28507f;
}
.message-button:focus-visible {
  outline: 2px solid #0369a1;
  outline-offset: 3px;
}
@media (max-width: 900px) {
  .message-page {
    padding: 20px;
  }
  .message-card {
    padding: 32px 22px 28px;
  }
  .message-card h1 {
    font-size: 25px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .message-mark {
    animation: none;
  }
  .message-button {
    transition: none;
  }
}
</style>
