<template>
  <nav class="mobile-dock" aria-label="快捷导航" :style="{ '--count': links.length + 1 }">
    <span
      v-liquid="{ edge: 18, strength: 60 }"
      class="mobile-dock-glass liquid"
      aria-hidden="true"
    ></span>
    <div v-dock:x="'.dock-item'" class="dock-row">
      <span
        v-if="activeIndex >= 0"
        class="dock-pill"
        :style="{ '--active-index': activeIndex }"
        aria-hidden="true"
      ></span>
      <RouterLink
        v-for="item in links"
        :key="item.to"
        :to="item.to"
        class="dock-item"
        :class="{ active: isActive(item) }"
        :aria-current="isActive(item) ? 'page' : undefined"
      >
        <AppIcon :name="item.icon" :size="21" />
        <span class="dock-label">{{ item.label }}</span>
      </RouterLink>
      <button
        type="button"
        class="dock-item"
        :class="{ active: activeIndex === links.length }"
        aria-label="更多导航"
        aria-controls="site-sidebar"
        :aria-expanded="open"
        @click="emit('more')"
      >
        <AppIcon name="menu" :size="21" />
        <span class="dock-label">更多</span>
      </button>
    </div>
  </nav>
</template>

<script setup>
import { computed } from 'vue'
import { useNavItems } from '../composables/useNavItems.js'
import AppIcon from './ui/AppIcon.vue'

defineProps({
  // 完整导航是否已经打开。
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['more'])

const MAX_LINKS = 4
// 优先放这几项；未登录时看不到的由其余公开栏目补上。
const PREFERRED = ['/', '/posts', '/music', '/photos']

const { items, isActive } = useNavItems()

const links = computed(() => {
  const rank = (item) => {
    const index = PREFERRED.indexOf(item.to)
    return index < 0 ? PREFERRED.length : index
  }
  return [...items.value].sort((a, b) => rank(a) - rank(b)).slice(0, MAX_LINKS)
})

// 当前页不在底部栏里时，高亮停在“更多”。
const activeIndex = computed(() => {
  const index = links.value.findIndex(isActive)
  if (index >= 0) return index
  return items.value.some(isActive) ? links.value.length : -1
})
</script>

<style scoped>
.mobile-dock {
  position: absolute;
  right: 12px;
  bottom: calc(10px + env(safe-area-inset-bottom));
  left: 12px;
  z-index: 10;
  max-width: 440px;
  height: 62px;
  margin: 0 auto;
}
/* 内容会从下面滚过，玻璃要压得够暗，文字才始终清楚。 */
.mobile-dock-glass {
  --liquid-blur: 9px;
  --liquid-tone: brightness(0.36) saturate(1.5);
  position: absolute;
  inset: 0;
  border-radius: 22px;
  background:
    linear-gradient(
      150deg,
      rgba(255, 255, 255, 0.1),
      rgba(255, 255, 255, 0.02) 42%,
      rgba(255, 255, 255, 0.07)
    ),
    rgba(12, 18, 38, 0.42);
}
.dock-row {
  position: relative;
  display: grid;
  grid-template-columns: repeat(var(--count), minmax(0, 1fr));
  height: 100%;
  padding: 5px;
}
.dock-pill {
  position: absolute;
  top: 5px;
  bottom: 5px;
  left: 5px;
  width: calc((100% - 10px) / var(--count));
  border-radius: 17px;
  background: linear-gradient(160deg, rgba(255, 255, 255, 0.16), rgba(255, 255, 255, 0.06));
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.3);
  transform: translateX(calc(var(--active-index) * 100%));
  transition: transform 380ms var(--ease);
}
.dock-item {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  min-width: 0;
  padding: 0;
  border: none;
  border-radius: 17px;
  background: none;
  color: var(--text-1);
  font-size: var(--fs-xs);
  font-weight: var(--fw-medium);
  line-height: 1.2;
  text-decoration: none;
  -webkit-tap-highlight-color: transparent;
}
.dock-item:focus-visible {
  outline-offset: -3px;
}
.dock-item.active {
  color: var(--accent);
}
.dock-item .app-icon {
  transform: translateY(calc(var(--dock, 0) * -4px)) scale(calc(1 + var(--dock, 0) * 0.3));
  transition: scale var(--dur-2) var(--ease);
}
.dock-item.active .app-icon {
  scale: 1.1;
}
.dock-item:active .app-icon {
  scale: 0.86;
}
/* 横屏手机高度很小，只留图标。 */
@media (max-height: 480px) {
  .mobile-dock {
    height: 50px;
  }
  .dock-label {
    display: none;
  }
}
@media (prefers-reduced-motion: reduce) {
  .dock-pill,
  .dock-item .app-icon {
    transition: none;
  }
}
</style>
