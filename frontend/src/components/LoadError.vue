<template>
  <div class="load-error" role="alert">
    <AppIcon name="alert" />
    <p>{{ message }}</p>
    <button type="button" class="btn btn-secondary btn-sm" :disabled="busy" @click="emit('retry')">
      {{ busy ? '重试中…' : '重试' }}
    </button>
  </div>
</template>

<script setup>
import AppIcon from './ui/AppIcon.vue'

defineProps({
  message: { type: String, required: true },
  busy: { type: Boolean, default: false }
})
const emit = defineEmits(['retry'])
</script>

<style scoped>
.load-error {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-3) var(--sp-3) var(--sp-3) var(--sp-4);
  border: 1px solid rgba(240, 147, 138, 0.28);
  border-radius: var(--r-md);
  background: linear-gradient(var(--danger-soft), var(--danger-soft)), var(--surface-reading);
  color: var(--danger);
  font-size: 14px;
  line-height: 1.6;
}
.load-error p {
  flex: 1;
  min-width: 0;
  color: var(--text-1);
}
</style>
