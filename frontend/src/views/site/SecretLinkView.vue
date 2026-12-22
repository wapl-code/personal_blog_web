<template>
  <section class="secret-page">
    <div class="secret-card">
      <p class="secret-kicker">WAPL · SECRET LINK</p>
      <span class="secret-platform">{{ platformLabel }}</span>
      <h1>暂时不透露这些</h1>
      <p class="secret-lead">
        这个链接暂时保密，等主人愿意公开的时候再说。
      </p>
      <img
        class="secret-image"
        src="/secret-link.png"
        alt="暂时不透露"
      />
      <RouterLink to="/" class="secret-back">← 回到首页</RouterLink>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const platformLabel = computed(() => {
  const platform = String(route.params.platform || '').toLowerCase()
  if (platform === 'github') return 'GitHub'
  if (platform === 'gitee') return 'Gitee'
  return '这个链接'
})
</script>

<style scoped>
.secret-page {
  display: grid;
  min-height: 100%;
  place-items: center;
  padding: 36px 48px;
  overflow-y: auto;
}
.secret-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: min(100%, 620px);
  padding: 42px 48px;
  border: 1px solid rgba(255, 255, 255, 0.65);
  border-radius: 28px;
  background: rgba(255, 255, 255, 0.62);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
  box-shadow: 0 18px 45px rgba(18, 38, 63, 0.18);
  color: #12263f;
  text-align: center;
}
.secret-kicker {
  margin: 0 0 12px;
  color: #5b7a9e;
  font-size: 11px;
  letter-spacing: 3px;
}
.secret-platform {
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(37, 99, 235, 0.1);
  color: #2563eb;
  font-size: 12px;
}
.secret-card h1 {
  margin: 16px 0 8px;
  font-size: 32px;
  line-height: 1.3;
}
.secret-lead {
  margin: 0;
  color: #4c627b;
  font-size: 14px;
  line-height: 1.8;
}
.secret-image {
  width: min(200px, 58vw);
  height: auto;
  margin: 26px 0 20px;
  border-radius: 24px;
  box-shadow: 0 12px 30px rgba(18, 38, 63, 0.16);
}
.secret-back {
  color: #2563eb;
  font-size: 13px;
  text-decoration: none;
}
.secret-back:hover {
  text-decoration: underline;
}
@media (max-width: 700px) {
  .secret-page {
    padding: 22px 18px;
  }
  .secret-card {
    padding: 30px 22px;
  }
  .secret-card h1 {
    font-size: 26px;
  }
}
</style>
