<template>
  <button
    class="btn"
    :class="`btn-${variant}`"
    :type="type"
    :disabled="busy"
  >
    <span v-if="busy || showDone || $slots.icon" class="action-icon" aria-hidden="true">
      <span v-if="busy" class="action-spinner"></span>
      <svg v-else-if="showDone" viewBox="0 0 24 24" class="action-check">
        <path d="M5 12.5l4.5 4.5L19 7.5" pathLength="1" />
      </svg>
      <slot v-else name="icon" />
    </span>
    {{ busy ? busyLabel : showDone ? doneLabel : label }}
  </button>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'

const DONE_TIME = 2200

const props = defineProps({
  type: { type: String, default: 'button' },
  label: { type: String, required: true },
  busyLabel: { type: String, required: true },
  doneLabel: { type: String, required: true },
  busy: { type: Boolean, default: false },
  // 对应 ui.css 里的 btn-*。
  variant: { type: String, default: 'primary' },
  // 成功提示文字；从空变为有内容时，按钮短暂显示对勾。
  success: { type: String, default: '' }
})

const recent = ref(false)
const showDone = computed(() => recent.value && Boolean(props.success))
let timer = null

watch(
  () => props.success,
  (value) => {
    clearTimeout(timer)
    recent.value = Boolean(value)
    if (value) {
      timer = setTimeout(() => {
        recent.value = false
      }, DONE_TIME)
    }
  }
)
onBeforeUnmount(() => clearTimeout(timer))
</script>

<style scoped>
.action-icon {
  display: grid;
  width: 16px;
  height: 16px;
  place-items: center;
}
.action-icon :deep(svg) {
  width: 16px;
  height: 16px;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.8;
}
.action-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid currentColor;
  border-right-color: transparent;
  border-radius: 50%;
  animation: action-spin 0.7s linear infinite;
}
@keyframes action-spin {
  to {
    transform: rotate(360deg);
  }
}
@media (prefers-reduced-motion: reduce) {
  .action-spinner {
    animation-duration: 2.4s;
  }
}
</style>
