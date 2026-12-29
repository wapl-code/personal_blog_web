<template>
  <div class="article-skeleton" aria-hidden="true">
    <template v-if="header">
      <i class="shimmer" style="width: 22%; height: 12px"></i>
      <i class="shimmer" style="width: 72%; height: 34px"></i>
      <i class="shimmer" style="width: 38%; height: 16px"></i>
      <i class="shimmer article-skeleton-cover"></i>
    </template>
    <i
      v-for="(width, index) in LINES"
      :key="index"
      class="shimmer"
      :style="{ width: `${width}%`, height: index === 4 ? '26px' : '14px' }"
    ></i>
  </div>
</template>

<script setup>
const LINES = [96, 100, 88, 62, 34, 98, 92, 54]

defineProps({
  // 页头也还没有内容时，一并占位。
  header: { type: Boolean, default: false }
})
</script>

<style scoped>
.article-skeleton {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.article-skeleton i {
  display: block;
  border-radius: 8px;
  background: rgba(30, 58, 95, 0.09);
}
.article-skeleton .article-skeleton-cover {
  width: 100%;
  aspect-ratio: 2 / 1;
  margin: 12px 0;
  border-radius: 20px;
}
</style>
