<template>
  <section class="site-page">
    <div class="site-card">
      <p class="site-kicker">WAPL · ORBIT LOG</p>
      <h1>{{ route.meta.title || '站内页面' }}</h1>
      <p>{{ route.meta.description || '这一页暂时还没有内容，后续会在这里展开。' }}</p>
      <RouterLink v-if="route.meta.backHome" to="/" class="site-link">
        回到首页
      </RouterLink>
    </div>
  </section>
</template>

<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<style scoped>
.site-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.site-card {
  max-width: 1280px;
  margin: 0 auto;
  padding: 48px;
  border: 1px solid rgba(255, 255, 255, 0.65);
  border-radius: 28px;
  background: linear-gradient(135deg, rgba(125, 190, 255, 0.3), rgba(255, 255, 255, 0.18));
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
  color: #12263f;
  box-shadow: 0 18px 45px rgba(18, 38, 63, 0.18);
}
.site-kicker {
  margin: 0 0 12px;
  color: #5b7a9e;
  font-size: 11px;
  letter-spacing: 3px;
}
.site-card h1 {
  margin: 0 0 14px;
  font-size: 34px;
}
.site-card p {
  max-width: 620px;
  margin: 0;
  color: #35506e;
  font-size: 15px;
  line-height: 1.8;
}
.site-link {
  display: inline-block;
  margin-top: 24px;
  color: #2563eb;
  font-size: 14px;
  text-decoration: none;
}
.site-link:hover {
  text-decoration: underline;
}
@media (max-width: 900px) {
  .site-page {
    padding: 20px;
  }
  .site-card {
    padding: 28px;
  }
  .site-card h1 {
    font-size: 28px;
  }
}
</style>
