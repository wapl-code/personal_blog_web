<template>
  <div v-if="message" class="action-error" role="alert">
    <div class="notice is-error">
      <p>{{ message }}</p>
      <button type="button" class="icon-btn" aria-label="关闭提示" @click="emit('dismiss')">
        <AppIcon name="close" :size="16" />
      </button>
    </div>
  </div>
</template>

<script setup>
import AppIcon from '../../components/ui/AppIcon.vue'

defineProps({ message: { type: String, default: '' } })
const emit = defineEmits(['dismiss'])
</script>

<style scoped>
/* 吸附在顶部：在长列表中间操作失败时也能看到原因。底色不透明，避免下面的文字透出来。 */
.action-error {
  position: sticky;
  top: 0;
  z-index: 3;
  border-radius: var(--r-md);
  background: var(--canvas);
}
.notice {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-3);
  padding-block: var(--sp-1);
  padding-right: var(--sp-1);
}
.notice p {
  min-width: 0;
  overflow-wrap: anywhere;
}
.notice .icon-btn {
  color: inherit;
}
</style>
