<template>
  <section class="page">
    <div class="page-inner settings">
      <PageHeader title="设置" />
      <ProfileSection v-reveal v-tilt="0" />
      <PasswordSection v-reveal="1" v-tilt="0" />
      <OwnMessagesSection id="messages" v-reveal="2" v-tilt="0" />
    </div>
  </section>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRoute } from 'vue-router'
import OwnMessagesSection from '../../components/account/OwnMessagesSection.vue'
import PasswordSection from '../../components/account/PasswordSection.vue'
import ProfileSection from '../../components/account/ProfileSection.vue'
import PageHeader from '../../components/ui/PageHeader.vue'

// 页面在自己的容器里滚动，路由不会处理锚点；留言板会链接到 #messages。
const route = useRoute()
onMounted(() => {
  if (route.hash === '#messages') document.getElementById('messages')?.scrollIntoView()
})
</script>

<style scoped>
.settings {
  max-width: 820px;
}
</style>
