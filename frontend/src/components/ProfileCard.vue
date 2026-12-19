<template>
  <section class="card profile-card">
    <div class="card-bg"></div>
    <div class="card-mask"></div>
    <div class="card-content">
      <div class="top">
        <img class="avatar" :src="avatar" alt="wapl" />
        <div class="intro">
          <h2>wapl</h2>
          <p>一个穷逼</p>
        </div>
      </div>

      <div class="bottom">
        <div class="stats">
          <div class="stat">
            <strong>{{ articleCount }}</strong>
            <span>文章</span>
          </div>
          <div class="stat">
            <strong>{{ projectCount }}</strong>
            <span>项目</span>
          </div>
          <div class="stat">
            <strong>{{ photoCount }}</strong>
            <span>照片</span>
          </div>
        </div>

        <div class="platforms">
          <button title="GitHub，后续接后端再跳转">◉</button>
          <button title="Gitee，后续接后端再跳转">G</button>
          <button title="邮箱，后续接后端再跳转">✉</button>
          <button title="QQ，后续接后端再跳转">◍</button>
          <button title="分享，后续接后端再跳转">⠿</button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
defineProps({
  avatar: { type: String, default: '/avatar.jpg' },
  articleCount: { type: Number, default: 0 },
  projectCount: { type: Number, default: 0 },
  photoCount: { type: Number, default: 0 }
})
</script>

<style scoped>
.card {
  position: relative;
  overflow: hidden;
  border-radius: 24px;
  border: 1px solid rgba(255, 255, 255, 0.65);
  box-shadow: 0 18px 45px rgba(18, 38, 63, 0.18);
  color: #12263f;
}
.card-bg {
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, rgba(125, 190, 255, 0.55), rgba(255, 255, 255, 0.25));
}
.card-mask {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(255,255,255,0.18), rgba(255,255,255,0.48));
  backdrop-filter: blur(14px);
}
.card-content {
  position: relative;
  height: 100%;
  padding: 28px 30px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.top {
  display: flex;
  align-items: center;
  gap: 22px;
}
.avatar {
  width: 96px;
  height: 96px;
  border-radius: 50%;
  object-fit: cover;
  border: 3px solid rgba(255, 255, 255, 0.9);
  box-shadow: 0 10px 28px rgba(80, 170, 255, 0.35);
  flex-shrink: 0;
}
.intro h2 {
  margin: 0 0 8px;
  font-size: 34px;
  line-height: 1.1;
}
.intro p {
  margin: 0;
  color: #35506e;
  font-size: 16px;
}
.bottom {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
}
.stats {
  display: flex;
  gap: 34px;
}
.stat {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}
.stat strong {
  font-size: 30px;
  line-height: 1;
  color: #2563eb;
}
.stat:nth-child(2) strong { color: #9333ea; }
.stat:nth-child(3) strong { color: #e11d48; }
.stat span {
  margin-top: 6px;
  font-size: 13px;
  color: #35506e;
}
.platforms {
  display: flex;
  gap: 10px;
}
.platforms button {
  width: 44px;
  height: 44px;
  border: none;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.72);
  color: #12263f;
  font-size: 19px;
  cursor: pointer;
  box-shadow: 0 8px 20px rgba(18, 38, 63, 0.12);
  transition: transform 0.15s ease, background 0.2s ease;
}
.platforms button:hover {
  transform: translateY(-2px);
  background: #fff;
}
</style>