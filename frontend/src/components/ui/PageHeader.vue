<template>
  <header class="page-header">
    <div class="page-header-text">
      <h1>{{ title }}</h1>
      <p v-if="lead">{{ lead }}</p>
    </div>
    <div v-if="$slots.default" class="page-header-actions"><slot /></div>
  </header>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  lead: { type: String, default: '' }
})
</script>

<style scoped>
.page-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--sp-4) var(--sp-5);
  margin-bottom: var(--sp-6);
}
.page-header-text {
  min-width: 0;
  text-shadow: var(--sky-shadow);
}
.page-header h1 {
  font-size: var(--fs-2xl);
}
.page-header p {
  margin-top: var(--sp-2);
  color: var(--text-2);
}
/* 按钮直接放在画上，需要一层深色底。 */
.page-header-actions :slotted(.btn-secondary) {
  background: var(--overlay);
}
.page-header-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
}
@media (max-width: 600px) {
  .page-header {
    margin-bottom: var(--sp-5);
  }
}
</style>
