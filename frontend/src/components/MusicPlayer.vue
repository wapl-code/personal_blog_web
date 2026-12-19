<template>
  <section class="card music-card">
    <div class="card-bg"></div>
    <div class="card-mask"></div>
    <div class="card-content">
      <div class="cover">♪</div>
      <h3>{{ title }}</h3>
      <p>{{ artist }}</p>
      <div class="progress"><span :style="{ width: progress + '%' }"></span></div>
      <div class="controls">
        <button>⏮</button>
        <button class="play" @click="playing = !playing">{{ playing ? '⏸' : '▶' }}</button>
        <button>⏭</button>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref } from 'vue'
defineProps({
  title: { type: String, default: '还没有选歌' },
  artist: { type: String, default: '把歌文件给我，我帮你接上真播放' }
})
const playing = ref(false)
const progress = ref(32)
</script>

<style scoped>
.card { position: relative; overflow: hidden; border-radius: 24px; border: 1px solid rgba(255,255,255,0.65); box-shadow: 0 18px 45px rgba(18,38,63,0.18); color: #12263f; }
.card-bg { position: absolute; inset: 0; background: linear-gradient(135deg, rgba(255,190,90,0.5), rgba(125,190,255,0.35)); }
.card-mask { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(255,255,255,0.16), rgba(255,255,255,0.46)); backdrop-filter: blur(14px); }
.card-content { position: relative; height: 100%; padding: 24px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; text-align: center; }
.cover { width: 72px; height: 72px; border-radius: 20px; background: rgba(255,255,255,0.55); display: flex; align-items: center; justify-content: center; font-size: 34px; }
h3 { margin: 4px 0 0; font-size: 22px; }
p { margin: 0; color: #35506e; font-size: 14px; }
.progress { width: 80%; height: 6px; border-radius: 6px; background: rgba(18,38,63,0.16); overflow: hidden; margin: 10px 0; }
.progress span { display: block; height: 100%; background: linear-gradient(90deg, #38bdf8, #facc15); }
.controls { display: flex; align-items: center; gap: 16px; }
.controls button { border: none; background: rgba(255,255,255,0.55); width: 44px; height: 44px; border-radius: 50%; cursor: pointer; font-size: 18px; }
.controls .play { width: 56px; height: 56px; font-size: 22px; background: #fff; }
</style>