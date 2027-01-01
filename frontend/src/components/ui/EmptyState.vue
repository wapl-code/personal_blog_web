<template>
  <div class="empty-state" :class="{ 'is-compact': compact }">
    <component :is="heading" class="empty-title">{{ title }}</component>
    <p v-if="text">{{ text }}</p>
    <div v-if="$slots.default" class="empty-actions"><slot /></div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  text: { type: String, default: '' },
  heading: { type: String, default: 'h2' },
  // 放在页面局部（例如首页某一栏）时使用较小的留白。
  compact: { type: Boolean, default: false }
})
</script>

<style scoped>
.empty-state {
  padding: var(--sp-8) var(--sp-5);
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--surface-1);
  -webkit-backdrop-filter: var(--glass-filter);
  backdrop-filter: var(--glass-filter);
  text-align: center;
}
.empty-state.is-compact {
  padding: var(--sp-6) var(--sp-5);
}
.empty-title {
  color: var(--text-1);
  font-size: var(--fs-md);
  font-weight: var(--fw-bold);
}
.empty-state p {
  max-width: 32em;
  margin: var(--sp-2) auto 0;
  color: var(--text-2);
  font-size: 14px;
}
.empty-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--sp-2);
  margin-top: var(--sp-5);
}
</style>
