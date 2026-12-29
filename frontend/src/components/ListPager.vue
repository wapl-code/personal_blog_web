<template>
  <nav v-if="totalPages > 1" class="list-pager" :class="`tone-${tone}`" :aria-label="label">
    <button
      type="button"
      :disabled="disabled || page <= 1"
      @click="emit('change', page - 1)"
    >
      上一页
    </button>
    <span aria-live="polite">第 {{ page }} / {{ totalPages }} 页</span>
    <button
      type="button"
      :disabled="disabled || page >= totalPages"
      @click="emit('change', page + 1)"
    >
      下一页
    </button>
  </nav>
</template>

<script setup>
defineProps({
  page: { type: Number, required: true },
  totalPages: { type: Number, required: true },
  disabled: { type: Boolean, default: false },
  label: { type: String, default: '分页' },
  // site：深色背景上的玻璃按钮；admin：后台浅色背景。
  tone: { type: String, default: 'site' }
})
const emit = defineEmits(['change'])
</script>

<style scoped>
.list-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  padding: 4px 0 12px;
  font-size: 13px;
}
.list-pager button {
  min-height: 40px;
  padding: 8px 14px;
  border-radius: 10px;
  font: inherit;
  cursor: pointer;
}
.list-pager button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.list-pager button:focus-visible {
  outline: 2px solid #38bdf8;
  outline-offset: 2px;
}
.tone-site {
  color: rgba(255, 255, 255, 0.85);
}
.tone-site button {
  padding: 8px 20px;
  border: 1px solid rgba(255, 255, 255, 0.42);
  border-radius: 999px;
  background: rgba(10, 24, 48, 0.36);
  -webkit-backdrop-filter: blur(12px) saturate(1.6);
  backdrop-filter: blur(12px) saturate(1.6);
  color: #fff;
  transition:
    background 0.3s ease,
    border-color 0.3s ease,
    transform 0.4s var(--ease-spring);
}
.tone-site button:hover:not(:disabled) {
  border-color: rgba(255, 255, 255, 0.8);
  background: rgba(255, 255, 255, 0.24);
}
.tone-site button:first-child:hover:not(:disabled) {
  transform: translateX(-3px);
}
.tone-site button:last-child:hover:not(:disabled) {
  transform: translateX(3px);
}
.tone-site button:active:not(:disabled) {
  transform: scale(0.95);
}
@media (prefers-reduced-motion: reduce) {
  .tone-site button {
    transition: none;
  }
  .tone-site button:not(:disabled) {
    transform: none !important;
  }
}
.tone-admin {
  color: #53677e;
}
.tone-admin button {
  border: 1px solid #cfdcec;
  background: #fff;
  color: #1e3a5f;
}
.tone-admin button:hover:not(:disabled) {
  background: #f1f6fc;
}
</style>
