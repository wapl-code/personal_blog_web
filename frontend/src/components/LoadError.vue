<template>
  <div class="load-error" role="alert">
    <p>{{ message }}</p>
    <button type="button" :disabled="busy" @click="emit('retry')">
      {{ busy ? '重试中…' : '重试' }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  message: { type: String, required: true },
  busy: { type: Boolean, default: false }
})
const emit = defineEmits(['retry'])
</script>

<style scoped>
.load-error {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px 20px;
  padding: 18px 22px;
  border: 1px solid rgba(248, 113, 113, 0.55);
  border-radius: 20px;
  background: rgba(254, 226, 226, 0.92);
  color: #991b1b;
  font-size: 14px;
  line-height: 1.7;
}
.load-error p {
  margin: 0;
}
.load-error button {
  min-height: 40px;
  padding: 8px 18px;
  border: 1px solid rgba(153, 27, 27, 0.35);
  border-radius: 10px;
  background: #fff;
  color: #991b1b;
  font: inherit;
  cursor: pointer;
}
.load-error button:disabled {
  opacity: 0.6;
  cursor: wait;
}
.load-error button:focus-visible {
  outline: 2px solid #991b1b;
  outline-offset: 2px;
}
</style>
