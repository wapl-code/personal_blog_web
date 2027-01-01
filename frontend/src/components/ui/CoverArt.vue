<template>
  <span class="cover-art" :style="style" aria-hidden="true"></span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  // 同一个标题总是得到同一片夜空。
  seed: { type: String, default: '' }
})

const style = computed(() => {
  let hash = 7
  for (const char of props.seed) hash = (hash * 31 + char.codePointAt(0)) >>> 0
  return {
    '--hue': 205 + (hash % 80),
    '--glow': 250 + ((hash >>> 7) % 110),
    '--comet-x': `${20 + ((hash >>> 11) % 45)}%`,
    '--comet-y': `${34 + ((hash >>> 17) % 24)}%`,
    '--stars-x': `${hash % 170}px`,
    '--stars-y': `${(hash >>> 9) % 110}px`
  }
})
</script>

<style scoped>
/* 没有封面时画一小片夜空：星星、一颗彗星和地平线上的余光。 */
.cover-art {
  position: relative;
  display: block;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background:
    radial-gradient(1.2px 1.2px at 22px 30px, #fff, transparent),
    radial-gradient(1px 1px at 96px 74px, rgba(255, 255, 255, 0.85), transparent),
    radial-gradient(1.5px 1.5px at 140px 22px, rgba(255, 255, 255, 0.9), transparent),
    radial-gradient(1px 1px at 58px 96px, rgba(255, 255, 255, 0.6), transparent),
    radial-gradient(ellipse 90% 70% at 50% 112%, hsl(var(--glow) 62% 62% / 0.72), transparent),
    linear-gradient(180deg, hsl(var(--hue) 54% 13%), hsl(var(--hue) 46% 30%));
  background-position:
    var(--stars-x) var(--stars-y),
    var(--stars-x) var(--stars-y),
    var(--stars-x) var(--stars-y),
    var(--stars-x) var(--stars-y),
    0 0,
    0 0;
  background-size:
    170px 110px,
    170px 110px,
    170px 110px,
    170px 110px,
    auto,
    auto;
}
.cover-art::before {
  position: absolute;
  top: var(--comet-y);
  left: var(--comet-x);
  width: 46%;
  height: 2px;
  border-radius: 2px;
  background: linear-gradient(90deg, #fff, hsl(var(--glow) 80% 82% / 0.55) 22%, transparent);
  box-shadow: 0 0 12px hsl(var(--glow) 80% 80% / 0.35);
  content: '';
  transform: rotate(-28deg);
  transform-origin: left center;
}
</style>
