<template>
  <div class="site-shell">
    <div class="home-bg"></div>
    <div class="site-frame">
      <Sidebar />
      <main class="site-main">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import Sidebar from '../components/Sidebar.vue'
import { useMusicStore } from '../stores/music.js'
import { useSiteStore } from '../stores/site.js'

const musicStore = useMusicStore()
const siteStore = useSiteStore()

onMounted(() => {
  void musicStore.initialize()
  void siteStore.ensureLoaded()
})
</script>

<style scoped>
.site-shell {
  position: relative;
  height: 100vh;
  overflow: hidden;
  color: #fff;
}
.home-bg {
  position: fixed;
  inset: 0;
  z-index: 0;
  overflow: hidden;
  background: url('/home-bg-together.jpg') center / cover no-repeat;
  pointer-events: none;
}
.site-frame {
  position: relative;
  z-index: 1;
  display: flex;
  height: 100vh;
  overflow: hidden;
}
.site-main {
  flex: 1;
  min-width: 0;
  height: 100vh;
  overflow: hidden;
  padding: 0;
}
</style>
