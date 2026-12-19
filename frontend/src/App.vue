<template>
  <div class="app">
    <LoginCard v-if="!user" @login="onLogin" />
    <div v-else class="after-login">
      <div v-if="user" class="home-bg"></div>
      <Sidebar :current="current" @select="onSelect" />
    <div class="main">
  <HomePanel v-if="current === '首页'" />
  <div v-else class="placeholder">
    <h1>{{ current }}</h1>
    <p>这一页暂时还没有内容，后续添加的内容会显示在这里。</p>
  </div>
</div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import LoginCard from './components/LoginCard.vue'
import Sidebar from './components/Sidebar.vue'
import HomePanel from './components/HomePanel.vue'

const count = ref(0)
const user = ref('')
const current = ref('首页')

function onLogin(name) {
  user.value = name
}

function onSelect(item) {
  current.value = item
}
</script>

<style scoped>
.home-bg {
  position: fixed;
  inset: 0;
  background: url('/home-bg.jpg') center / cover no-repeat;
  z-index: 0;
}
.app {
  height: 100vh;
  overflow: hidden;
  color: #fff;
}
.after-login {
  position: relative;
  z-index: 1;
  display: flex;
  height: 100vh;
  overflow: hidden;
}
.main {
  flex: 1;
  min-width: 0;
  height: 100vh;
  overflow: hidden;
  padding: 0;
}
.main button {
  padding: 10px 20px;
  border-radius: 10px;
  cursor: pointer;
}
</style>