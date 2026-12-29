<template>
  <nav v-if="totalPages > 1" class="list-pager" :aria-label="label">
    <button
      type="button"
      class="btn btn-secondary"
      :disabled="disabled || page <= 1"
      @click="emit('change', page - 1)"
    >
      <AppIcon name="arrow-left" :size="16" />
      上一页
    </button>
    <span aria-live="polite">第 {{ page }} / {{ totalPages }} 页</span>
    <button
      type="button"
      class="btn btn-secondary"
      :disabled="disabled || page >= totalPages"
      @click="emit('change', page + 1)"
    >
      下一页
      <AppIcon name="arrow-right" :size="16" />
    </button>
  </nav>
</template>

<script setup>
import AppIcon from './ui/AppIcon.vue'

defineProps({
  page: { type: Number, required: true },
  totalPages: { type: Number, required: true },
  disabled: { type: Boolean, default: false },
  label: { type: String, default: '分页' }
})
const emit = defineEmits(['change'])
</script>

<style scoped>
.list-pager {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-4);
  margin-top: var(--sp-6);
  padding-top: var(--sp-5);
  border-top: 1px solid var(--line);
  color: var(--text-1);
  text-shadow: var(--sky-shadow);
  font-size: var(--fs-sm);
  font-variant-numeric: tabular-nums;
}
.list-pager .btn {
  background: var(--overlay);
  text-shadow: none;
}
</style>
