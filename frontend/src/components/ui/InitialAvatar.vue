<template>
  <img
    v-if="src && src !== brokenSrc"
    class="initial-avatar"
    :src="src"
    :alt="alt"
    decoding="async"
    @error="brokenSrc = src"
  />
  <span
    v-else
    class="initial-avatar"
    :aria-hidden="alt ? undefined : 'true'"
    :role="alt ? 'img' : undefined"
    :aria-label="alt || undefined"
  >
    {{ initial }}
  </span>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  name: { type: String, default: '' },
  src: { type: String, default: '' },
  alt: { type: String, default: '' }
})

const brokenSrc = ref('')
const characters = computed(() => [...String(props.name || '').trim()])
const initial = computed(() => characters.value[0]?.toUpperCase() || '?')
</script>

<style scoped>
.initial-avatar {
  display: grid;
  width: var(--avatar-size, 40px);
  height: var(--avatar-size, 40px);
  flex: none;
  place-items: center;
  border-radius: 50%;
  background: var(--surface-3);
  color: var(--text-1);
  font-size: calc(var(--avatar-size, 40px) * 0.4);
  font-weight: var(--fw-bold);
  line-height: 1;
  object-fit: cover;
}
</style>
