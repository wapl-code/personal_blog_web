<template>
  <section class="settings-page">
    <div class="settings-inner">
      <header class="settings-head">
        <p class="settings-kicker">WAPL · ACCOUNT</p>
        <h1>设置</h1>
        <p class="settings-lead">管理你的头像、昵称、密码和留言。</p>
      </header>

      <div class="settings-grid">
        <ProfileSection v-reveal />
        <PasswordSection v-reveal="1" />
      </div>
      <OwnMessagesSection v-reveal="2" />
    </div>
  </section>
</template>

<script setup>
import OwnMessagesSection from '../../components/account/OwnMessagesSection.vue'
import PasswordSection from '../../components/account/PasswordSection.vue'
import ProfileSection from '../../components/account/ProfileSection.vue'
</script>

<style scoped>
.settings-page {
  height: 100%;
  overflow-y: auto;
  padding: 36px 48px;
}
.settings-inner {
  display: flex;
  flex-direction: column;
  gap: 20px;
  width: 100%;
  max-width: 1080px;
  margin: 0 auto;
}
.settings-head {
  color: #fff;
}
.settings-kicker {
  margin: 0 0 10px;
  color: rgba(255, 255, 255, 0.68);
  font-size: 11px;
  letter-spacing: 3px;
}
.settings-head h1 {
  margin: 0 0 10px;
  font-size: 34px;
}
.settings-lead {
  margin: 0;
  color: rgba(255, 255, 255, 0.82);
  font-size: 14px;
  line-height: 1.7;
}
.settings-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.12fr) minmax(0, 0.88fr);
  gap: 20px;
  align-items: stretch;
}
@media (max-width: 1050px) {
  .settings-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 900px) {
  .settings-page {
    padding: 20px;
  }
}
</style>
