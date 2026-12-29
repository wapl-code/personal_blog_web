<template>
  <button
    class="action-button"
    :class="{ 'is-done': showDone }"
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
.action-button {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  flex: none;
  box-sizing: border-box;
  min-height: 42px;
  padding: 0 20px;
  overflow: hidden;
  border: none;
  border-radius: 999px;
  background: linear-gradient(120deg, #2563eb, #6d28d9);
  box-shadow:
    0 10px 24px rgba(67, 56, 202, 0.32),
    inset 0 1px 0 rgba(255, 255, 255, 0.35);
  color: #fff;
  font-size: 13px;
  white-space: nowrap;
  cursor: pointer;
  transition:
    translate 0.3s var(--ease-out),
    scale 0.3s var(--ease-spring),
    box-shadow 0.3s ease;
}
/* 悬停时扫过一道光。 */
.action-button::before {
  position: absolute;
  inset: 0;
  background: linear-gradient(
    100deg,
    transparent 30%,
    rgba(255, 255, 255, 0.38) 50%,
    transparent 70%
  );
  content: '';
  pointer-events: none;
  transform: translateX(-110%);
}
.action-button:hover:not(:disabled) {
  box-shadow:
    0 14px 30px rgba(67, 56, 202, 0.44),
    inset 0 1px 0 rgba(255, 255, 255, 0.35);
  translate: 0 -2px;
}
.action-button:hover:not(:disabled)::before {
  transform: translateX(110%);
  transition: transform 0.7s var(--ease-out);
}
.action-button:active:not(:disabled) {
  scale: 0.96;
}
.action-button:focus-visible {
  outline: 2px solid #1d4ed8;
  outline-offset: 3px;
}
.action-button:disabled {
  cursor: wait;
  opacity: 0.8;
}
.action-button.is-done {
  background: linear-gradient(120deg, #047857, #0f766e);
}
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
  transition: transform 0.35s var(--ease-out);
}
.action-check path {
  stroke-dasharray: 1;
  stroke-width: 2.6;
  animation: check-draw 0.4s var(--ease-out) both;
}
@keyframes check-draw {
  from {
    stroke-dashoffset: 1;
  }
}
.action-spinner {
  width: 14px;
  height: 14px;
  box-sizing: border-box;
  border: 2px solid rgba(255, 255, 255, 0.4);
  border-top-color: #fff;
  border-radius: 50%;
  animation: action-spin 0.7s linear infinite;
}
@keyframes action-spin {
  to {
    transform: rotate(360deg);
  }
}
@media (max-width: 900px) {
  .action-button {
    min-height: 44px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .action-button {
    transition: none;
  }
  .action-button:hover:not(:disabled) {
    translate: none;
  }
  .action-button:hover:not(:disabled)::before {
    transform: translateX(-110%);
    transition: none;
  }
  .action-check path {
    animation: none;
  }
}
</style>
