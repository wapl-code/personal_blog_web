<template>
  <section class="admin-placeholder">
    <p class="eyebrow">COMING SOON</p>
    <h2>{{ route.meta.title }}</h2>
    <p>{{ route.meta.description || '这个管理模块还没有接入。' }}</p>
  </section>
</template>

<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<style scoped>
.admin-placeholder {
  padding: 30px;
  border: 1px dashed #c7d6e8;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.78);
}
.eyebrow {
  margin: 0 0 10px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 3px;
}
.admin-placeholder h2 {
  margin: 0 0 12px;
  font-size: 24px;
}
.admin-placeholder p:last-child {
  margin: 0;
  color: #53677e;
  font-size: 14px;
  line-height: 1.8;
}
</style>
