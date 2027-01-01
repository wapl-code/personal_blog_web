<template>
  <div v-if="message || failures.length" class="upload-status">
    <p v-if="message" class="notice" :class="{ 'is-success': !uploading }" role="status">
      {{ message }}
    </p>
    <div v-if="failures.length" class="notice is-error" role="alert">
      <p>{{ failures.length }} 个文件没有上传：</p>
      <ul>
        <li v-for="(item, index) in failures" :key="index">
          <strong>{{ item.name }}</strong>
          <span>{{ item.reason }}</span>
        </li>
      </ul>
      <button
        v-if="canRetry"
        type="button"
        class="btn btn-secondary btn-sm"
        :disabled="uploading"
        @click="emit('retry')"
      >
        重试失败的文件
      </button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  message: { type: String, default: '' },
  failures: { type: Array, default: () => [] },
  canRetry: { type: Boolean, default: false },
  uploading: { type: Boolean, default: false }
})
const emit = defineEmits(['retry'])
</script>

<style scoped>
.upload-status {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}
.is-error {
  max-height: 220px;
  overflow-y: auto;
}
.is-error ul {
  margin: var(--sp-1) 0 0;
  padding: 0;
  list-style: none;
}
.is-error li {
  display: flex;
  flex-wrap: wrap;
  gap: 0 var(--sp-3);
  color: var(--text-2);
  font-size: var(--fs-sm);
  overflow-wrap: anywhere;
}
.is-error li strong {
  min-width: 0;
  color: var(--text-1);
  font-weight: var(--fw-medium);
}
.is-error .btn {
  margin-top: var(--sp-3);
}
</style>
