<template>
  <div v-if="message" class="action-error" role="alert">
    <p>{{ message }}</p>
    <button type="button" aria-label="关闭提示" @click="emit('dismiss')">×</button>
  </div>
</template>

<script setup>
defineProps({ message: { type: String, default: '' } })
const emit = defineEmits(['dismiss'])
</script>

<style scoped>
/* 吸附在顶部：在长列表中间操作失败时也能看到原因。 */
.action-error {
  position: sticky;
  top: 0;
  z-index: 3;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin: 0 0 14px;
  padding: 12px 14px;
  border: 1px solid #fecaca;
  border-radius: 10px;
  background: #fff1f2;
  color: #b91c1c;
  font-size: 13px;
  line-height: 1.7;
}
.action-error p {
  margin: 0;
  overflow-wrap: anywhere;
}
.action-error button {
  flex: none;
  padding: 0 6px;
  border: none;
  background: transparent;
  color: inherit;
  font-size: 20px;
  line-height: 1.2;
  cursor: pointer;
}
</style>
