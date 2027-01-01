<template>
  <section class="page message-page">
    <div v-reveal class="card message" :class="{ 'has-badge': badge }">
      <div v-tilt class="message-art">
        <img v-if="badge" :src="badge" alt="" width="140" height="140" />
        <div v-else class="frame is-zoom message-picture">
          <img src="/cloud-600.webp" alt="" width="600" height="1050" decoding="async" />
        </div>
      </div>
      <div>
        <p v-if="label || route.meta.code" class="message-label">
          {{ label || route.meta.code }}
        </p>
        <h1>{{ title || route.meta.title }}</h1>
        <p class="message-description">{{ description || route.meta.description }}</p>
        <div class="message-actions">
          <RouterLink to="/" class="btn btn-primary">回到首页</RouterLink>
          <button v-if="canGoBack" type="button" class="btn btn-ghost" @click="router.back()">
            返回上一页
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'

// 默认显示路由 meta 里的文案，其他页面也可以传入自己的。
defineProps({
  label: { type: String, default: '' },
  title: { type: String, default: '' },
  description: { type: String, default: '' },
  // 用小图代替默认插画，按原尺寸显示。
  badge: { type: String, default: '' }
})

const route = useRoute()
const router = useRouter()
// 直接打开地址时没有站内的上一页，不显示返回按钮。
const canGoBack = Boolean(window.history.state?.back)
</script>

<style scoped>
.message-page {
  display: grid;
  padding-bottom: calc(var(--page-y) + var(--dock-space, 0px));
}
.message {
  display: grid;
  grid-template-columns: minmax(0, 320px) minmax(0, 300px);
  gap: var(--sp-7);
  align-items: center;
  margin: auto;
  padding: var(--sp-5) var(--sp-7) var(--sp-5) var(--sp-5);
}
.message-art {
  position: relative;
  border-radius: 12px;
}
.message-art[data-tilt] {
  box-shadow: 0 20px 40px rgba(4, 7, 20, calc(var(--tilt-light) * 0.5));
}
.message-picture {
  aspect-ratio: 4 / 5;
  border-radius: inherit;
}
.message.has-badge {
  padding: var(--sp-6);
  grid-template-columns: auto minmax(0, 300px);
  gap: var(--sp-7);
}
.has-badge .message-art {
  width: fit-content;
  border-radius: var(--r-lg);
}
.has-badge .message-art img {
  display: block;
  border-radius: inherit;
}
.message-label {
  margin-bottom: var(--sp-2);
  color: var(--text-3);
  font-size: var(--fs-md);
  font-weight: var(--fw-medium);
  font-variant-numeric: tabular-nums;
}
.message h1 {
  font-size: var(--fs-2xl);
}
.message-description {
  margin-top: var(--sp-3);
  color: var(--text-2);
  text-wrap: balance;
}
.message-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin-top: var(--sp-5);
}
@media (max-width: 900px) {
  .message {
    gap: var(--sp-6);
  }
}
@media (max-width: 700px) {
  .message,
  .message.has-badge {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-5);
    width: min(100%, 420px);
    padding: var(--sp-4) var(--sp-4) var(--sp-5);
  }
  .message-picture {
    aspect-ratio: 4 / 3;
  }
}
</style>
