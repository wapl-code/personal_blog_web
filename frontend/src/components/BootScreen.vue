<template>
  <!-- 布局样式在 index.html 中，与脚本加载前的静态启动页共用。 -->
  <div class="boot" :style="{ animationDelay }">
    <img class="boot-mark" src="/dafeiyu-160.webp" alt="" width="64" height="64" />
    <template v-if="message">
      <h1 class="boot-title">暂时打不开小站</h1>
      <p role="alert">{{ message }}</p>
      <button type="button" class="boot-retry" :disabled="busy" @click="emit('retry')">
        {{ busy ? '正在重试……' : action }}
      </button>
    </template>
    <p v-else role="status">正在打开小站……</p>
  </div>
</template>

<script setup>
defineProps({
  message: { type: String, default: '' },
  busy: { type: Boolean, default: false },
  action: { type: String, default: '重试' }
})
const emit = defineEmits(['retry'])

// 静态启动页在 350ms 后淡入，这里接着它的进度，避免替换时闪一下。
const animationDelay = `${Math.round(350 - performance.now())}ms`
</script>

<style scoped>
.boot-title {
  margin: 0;
  color: #fff;
  font-size: 22px;
}
.boot-retry {
  min-width: 128px;
  min-height: 44px;
  padding: 8px 22px;
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.12);
  color: #fff;
  font-size: 14px;
  cursor: pointer;
}
.boot-retry:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.24);
}
.boot-retry:disabled {
  opacity: 0.65;
  cursor: wait;
}
.boot-retry:focus-visible {
  outline: 2px solid #a6dfff;
  outline-offset: 3px;
}
</style>
