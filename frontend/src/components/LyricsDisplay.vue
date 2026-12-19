<template>
  <section class="card lyrics-card">
    <div class="card-bg"></div>
    <div class="card-mask"></div>
    <div class="card-content">
      <p v-for="(line, i) in lines" :key="i" :class="{ active: i === current }">{{ line }}</p>
    </div>
  </section>
</template>

<script setup>
defineProps({
  lines: { type: Array, default: () => ['歌词会显示在这里', '选好歌以后，我把歌词接进来', '唱到哪一句，哪一句就亮起来'] },
  current: { type: Number, default: 1 }
})
</script>

<style scoped>
.card { position: relative; overflow: hidden; border-radius: 24px; border: 1px solid rgba(255,255,255,0.65); box-shadow: 0 18px 45px rgba(18,38,63,0.16); color: #35506e; }
.card-bg { position: absolute; inset: 0; background: linear-gradient(90deg, rgba(125,190,255,0.35), rgba(255,255,255,0.2), rgba(255,190,90,0.3)); }
.card-mask { position: absolute; inset: 0; background: rgba(255,255,255,0.34); backdrop-filter: blur(14px); }
.card-content { position: relative; height: 100%; padding: 20px 28px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; text-align: center; }
p { margin: 0; font-size: 16px; opacity: 0.72; transition: all 0.3s ease; }
p.active { font-size: 21px; font-weight: 700; color: #12263f; opacity: 1; }
</style>