<template>
  <!-- 布局样式在 index.html 中，与脚本加载前的静态启动页共用。 -->
  <div class="boot" :style="{ animationDelay }">
    <img class="boot-mark" src="/dafeiyu-160.webp" alt="" width="56" height="56" />
    <template v-if="message">
      <h1 class="boot-title">暂时打不开小站</h1>
      <p role="alert">{{ message }}</p>
      <button type="button" class="btn btn-secondary" :disabled="busy" @click="emit('retry')">
        {{ busy ? '正在重试……' : action }}
      </button>
    </template>
    <template v-else>
      <span class="boot-line" aria-hidden="true"></span>
      <p role="status">正在打开小站……</p>
    </template>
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
  font-size: var(--fs-lg);
}
</style>
