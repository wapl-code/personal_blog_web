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
import Sidebar from '../components/Sidebar.vue'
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
  background: url('/home-bg.jpg') center / cover no-repeat;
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
