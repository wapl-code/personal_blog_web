<template>
  <div class="home-panel">
    <div class="home-inner">
      <div class="top-row">
        <ProfileCard :article-count="0" :project-count="0" :photo-count="0" />
        <MusicPlayer />
      </div>

      <LyricsDisplay class="lyrics" />

      <div class="article-grid">
        <article
          v-for="(a, i) in articles"
          :key="a.title"
          class="article-card"
          :class="'card-' + i"
        >
          <div class="article-cover"></div>
          <div class="article-mask"></div>
          <div class="article-content">
            <h3>{{ a.title }}</h3>
            <p>{{ a.summary }}</p>
            <span>{{ a.date }}</span>
          </div>
        </article>
      </div>
    </div>
  </div>
</template>

<script setup>
import ProfileCard from './ProfileCard.vue'
import MusicPlayer from './MusicPlayer.vue'
import LyricsDisplay from './LyricsDisplay.vue'

const articles = [
  { title: '第一篇文章', summary: '左边竖图大卡，封面图以后换真的。', date: '2026-12-13' },
  { title: '第二篇文章', summary: '右边横图大卡，标题简介压在图下面。', date: '2026-12-13' },
  { title: '第三篇文章', summary: '小卡片', date: '2026-12-13' },
  { title: '第四篇文章', summary: '小卡片', date: '2026-12-13' }
]
</script>

<style scoped>
.home-panel {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.home-inner {
  max-width: 1280px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.top-row {
  height: 260px;
  flex-shrink: 0;
  display: grid;
  grid-template-columns: 1.45fr 1fr;
  gap: 20px;
}
.lyrics {
  height: 110px;
  flex-shrink: 0;
}
.article-grid {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  grid-template-rows: 260px 170px;
  grid-auto-rows: 170px;
  gap: 16px;
}
.article-card {
  position: relative;
  overflow: hidden;
  border-radius: 24px;
  border: 1px solid rgba(255, 255, 255, 0.65);
  box-shadow: 0 16px 40px rgba(18, 38, 63, 0.15);
  color: #fff;
  cursor: pointer;
}

.card-0 {
  grid-row: span 2;
}
.card-1 {
  grid-column: span 2;
}
.article-cover {
  position: absolute;
  inset: 0;
  background: linear-gradient(160deg, rgba(56, 189, 248, 0.85), rgba(37, 99, 235, 0.55) 55%, rgba(250, 204, 21, 0.5));
  /* 以后每篇封面图不一样，就给每篇加 cover 字段换这里 */
}
.card-1 .article-cover {
  background: linear-gradient(120deg, rgba(147, 51, 234, 0.55), rgba(56, 189, 248, 0.65));
}
.card-2 .article-cover {
  background: linear-gradient(135deg, rgba(225, 29, 72, 0.5), rgba(250, 204, 21, 0.55));
}
.card-3 .article-cover {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.55), rgba(56, 189, 248, 0.6));
}
.article-mask {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, transparent 35%, rgba(10, 25, 47, 0.72));
}
.article-content {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  padding: 20px 24px;
}
.article-content h3 {
  margin: 0 0 8px;
  font-size: 23px;
  text-shadow: 0 2px 12px rgba(0, 0, 0, 0.45);
}
.card-2 h3,
.card-3 h3 {
  font-size: 18px;
}
.article-content p {
  margin: 0 0 8px;
  font-size: 14px;
  opacity: 0.92;
}
.article-content span {
  font-size: 13px;
  opacity: 0.85;
}
@media (max-width: 900px) {
  .home-panel { padding: 20px; }
  .top-row { grid-template-columns: 1fr; height: auto; }
  .article-grid { grid-template-columns: 1fr; grid-template-rows: none; }
  .card-0, .card-1 { grid-row: auto; grid-column: auto; height: 240px; }
  .card-2, .card-3 { height: 170px; }
}
</style>