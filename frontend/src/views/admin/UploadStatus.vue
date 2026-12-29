<template>
  <div v-if="message || failures.length" class="upload-status">
    <p v-if="message" class="upload-message" role="status">{{ message }}</p>
    <div v-if="failures.length" class="upload-failures" role="alert">
      <p>{{ failures.length }} 个文件没有上传：</p>
      <ul>
        <li v-for="(item, index) in failures" :key="index">
          <strong>{{ item.name }}</strong>：{{ item.reason }}
        </li>
      </ul>
      <button v-if="canRetry" type="button" :disabled="uploading" @click="emit('retry')">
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
  gap: 8px;
  margin-bottom: 14px;
  font-size: 13px;
  line-height: 1.7;
}
.upload-message,
.upload-failures {
  margin: 0;
  padding: 10px 14px;
  border: 1px solid #bbf7d0;
  border-radius: 10px;
  background: #f0fdf4;
  color: #15803d;
}
.upload-failures {
  max-height: 180px;
  overflow-y: auto;
  border-color: #fecaca;
  background: #fff1f2;
  color: #b91c1c;
}
.upload-failures p {
  margin: 0;
}
.upload-failures ul {
  margin: 4px 0 0;
  padding-left: 18px;
}
.upload-failures li {
  overflow-wrap: anywhere;
}
.upload-failures button {
  margin-top: 8px;
  padding: 6px 12px;
  border: 1px solid #fecaca;
  border-radius: 8px;
  background: #fff;
  color: #b91c1c;
  font-size: 12px;
  cursor: pointer;
}
.upload-failures button:disabled {
  opacity: 0.55;
  cursor: wait;
}
.upload-failures button:focus-visible {
  outline: 2px solid #b91c1c;
  outline-offset: 2px;
}
</style>
