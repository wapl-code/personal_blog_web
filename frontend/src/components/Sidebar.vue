<template>
  <div class="sidebar-wrap" :class="{ collapsed }">
    <nav class="sidebar">
      <div class="brand">
        <img src="/dafeiyu.webp" alt="wapl" />
        <div class="brand-text">
          <strong>{{ site.title }}</strong>
          <span>{{ site.subtitle }}</span>
        </div>
      </div>
      <button
        v-for="(item, i) in items"
        :key="item"
        :class="{ active: item === current }"
        :style="{ '--i': i }"
        @click="$emit('select', item)"
      >
        <span class="num">0{{ i + 1 }}</span>
        <span class="name">{{ item }}</span>
      </button>
    </nav>
    <button class="toggle" @click="collapsed = !collapsed">
      {{ collapsed ? '›' : '‹' }}
    </button>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getSite } from '../api/site.js'

defineProps({
  current: { type: String, default: '首页' }
})

const items = ['首页', '文章', '实验室', '航行日志', '关于', '留言墙']
const collapsed = ref(false)
const site = ref({ title: 'wapl 的小站', subtitle: 'WAPL · ORBIT LOG' })

onMounted(async () => {
  try {
    site.value = await getSite()
  } catch {
    // 后端离线时沿用本地文案，前端仍可独立预览。
    console.warn('未能加载站点信息，已使用默认标题。')
  }
})
</script>

<style scoped>
.sidebar-wrap {
  position: relative;
  flex-shrink: 0;
  width: 300px;
  margin: 16px 0 16px 16px;
  transition: width 0.3s ease;
}
.sidebar {
  width: 100%;
  height: calc(100vh - 32px);
  padding: 28px 22px;
  border-radius: 28px;
  overflow: hidden;
  background: url("/cloud.jpg") center 30% / cover no-repeat;
  color: #1e3a5f;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.25);
  transition: padding 0.3s ease;
}
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 36px;
  animation: brand-in 0.5s ease;
}
@keyframes brand-in {
  from { opacity: 0; transform: translateY(-10px); }
  to { opacity: 1; transform: translateY(0); }
}
.brand img {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  object-fit: cover;
  transition: transform 0.3s ease;
  flex-shrink: 0;
}
.brand img:hover {
  transform: rotate(-8deg) scale(1.1);
}
.brand strong {
  display: block;
  font-size: 20px;
  color: #12263f;
  white-space: nowrap;
}
.brand span {
  font-size: 11px;
  letter-spacing: 2px;
  color: #5b7a9e;
  white-space: nowrap;
}
.sidebar button {
  position: relative;
  display: flex;
  align-items: baseline;
  gap: 14px;
  width: 100%;
  padding: 14px 10px 12px;
  text-align: left;
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  transition: background 0.2s ease, transform 0.2s ease;
  animation: item-in 0.4s ease both;
  animation-delay: calc(var(--i) * 0.07s);
}
@keyframes item-in {
  from { opacity: 0; transform: translateX(-16px); }
  to { opacity: 1; transform: translateX(0); }
}
.sidebar button:hover {
  background: rgba(255, 255, 255, 0.35);
  transform: translateX(6px);
}
.sidebar button:hover .num {
  color: #0ea5e9;
}
.sidebar button:active {
  transform: scale(0.97);
}
.sidebar button .num {
  font-size: 13px;
  color: #6b8aa8;
  transition: color 0.2s ease;
}
.sidebar button .name {
  font-size: 19px;
  color: #1e3a5f;
  font-weight: 600;
  white-space: nowrap;
}
.sidebar button.active {
  background: rgba(255, 255, 255, 0.25);
}
.sidebar button.active::after {
  content: "";
  position: absolute;
  left: 10px;
  right: 10px;
  bottom: 0;
  height: 2px;
  background: linear-gradient(90deg, #38bdf8, #facc15, #38bdf8);
  background-size: 200% 100%;
  animation: line-flow 2s linear infinite;
}
@keyframes line-flow {
  from { background-position: 0% 0; }
  to { background-position: 200% 0; }
}
.sidebar button.active .num,
.sidebar button.active .name {
  color: #0ea5e9;
}
.toggle {
  position: absolute;
  top: 50%;
  right: -16px;
  transform: translateY(-50%);
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 50%;
  background: #fff;
  color: #1e3a5f;
  font-size: 20px;
  line-height: 1;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22);
  cursor: pointer;
  z-index: 5;
  transition: transform 0.2s ease, background 0.2s ease;
}
.toggle:hover {
  background: #fff;
  transform: translateY(-50%) scale(1.1);
}
.sidebar-wrap.collapsed {
  width: 84px;
}
.sidebar-wrap.collapsed .sidebar {
  padding: 28px 12px;
}
.sidebar-wrap.collapsed .brand {
  justify-content: center;
}
.sidebar-wrap.collapsed .brand-text,
.sidebar-wrap.collapsed .name {
  display: none;
}
.sidebar-wrap.collapsed .sidebar button {
  justify-content: center;
  padding: 14px 0 12px;
}
.sidebar-wrap.collapsed .sidebar button:hover {
  transform: none;
}
</style>
