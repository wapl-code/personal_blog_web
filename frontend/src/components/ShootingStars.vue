<template>
  <div class="shooting-stars" aria-hidden="true">
    <i v-for="star in stars" :key="star.left" :style="star"></i>
  </div>
</template>

<script setup>
// 大部分时间没有任何变化，只偶尔划过一颗，避免玻璃卡片反复重算背景模糊。
const stars = [
  { left: '46%', top: '4%', animationDuration: '13s', animationDelay: '3s' },
  { left: '78%', top: '10%', animationDuration: '19s', animationDelay: '8s' },
  { left: '94%', top: '2%', animationDuration: '29s', animationDelay: '15s' }
]
</script>

<style scoped>
.shooting-stars {
  position: absolute;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}
i {
  position: absolute;
  width: 170px;
  height: 2px;
  border-radius: 2px;
  background: linear-gradient(90deg, #fff, rgba(186, 230, 253, 0.65) 22%, transparent);
  filter: drop-shadow(0 0 5px rgba(186, 230, 253, 0.9));
  opacity: 0;
  transform: rotate(-34deg);
  animation: shoot linear infinite;
}
@keyframes shoot {
  0% {
    opacity: 0;
    transform: rotate(-34deg) translateX(0) scaleX(0.3);
  }
  1% {
    opacity: 1;
  }
  6% {
    opacity: 0;
    transform: rotate(-34deg) translateX(-560px) scaleX(1);
  }
  100% {
    opacity: 0;
    transform: rotate(-34deg) translateX(-560px) scaleX(1);
  }
}
@media (prefers-reduced-motion: reduce) {
  .shooting-stars {
    display: none;
  }
}
</style>
