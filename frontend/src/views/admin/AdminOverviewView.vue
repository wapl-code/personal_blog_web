<template>
  <div class="admin-overview">
    <section class="admin-card admin-card-hero">
      <p class="eyebrow">WAPL ADMIN</p>
      <h2>你好，{{ authStore.user?.display_name || '管理员' }}</h2>
      <p>
        你已经通过管理员权限校验。文章、项目、动态和留言的管理功能会在后续阶段接入。
      </p>
    </section>

    <section class="admin-card">
      <p class="eyebrow">权限状态</p>
      <p v-if="state === 'checking'" class="status">正在确认管理员接口……</p>
      <p v-else-if="state === 'ok'" class="status status-ok">{{ message }}</p>
      <p v-else class="status status-error">{{ message }}</p>
      <dl class="admin-meta">
        <div>
          <dt>账号</dt>
          <dd>{{ authStore.user?.email }}</dd>
        </div>
        <div>
          <dt>角色</dt>
          <dd>管理员</dd>
        </div>
      </dl>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getAdminOverview } from '../../api/admin.js'
import { useAuthStore } from '../../stores/auth.js'

const authStore = useAuthStore()
const state = ref('checking')
const message = ref('')

onMounted(async () => {
  try {
    const result = await getAdminOverview()
    state.value = 'ok'
    message.value = result?.message || '管理员权限验证通过'
  } catch (error) {
    state.value = 'error'
    message.value = error?.message || '管理员权限确认失败'
  }
})
</script>

<style scoped>
.admin-overview {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(260px, 0.9fr);
  gap: 18px;
}
.admin-card {
  padding: 26px;
  border: 1px solid #dbe5f1;
  border-radius: 18px;
  background: #fff;
  box-shadow: 0 10px 30px rgba(30, 58, 95, 0.07);
}
.admin-card-hero {
  background: linear-gradient(135deg, #153766, #0a1d3c);
  color: #fff;
}
.eyebrow {
  margin: 0 0 10px;
  color: #7a91b2;
  font-size: 11px;
  letter-spacing: 3px;
}
.admin-card-hero .eyebrow {
  color: #9bb6d8;
}
.admin-card h2 {
  margin: 0 0 12px;
  font-size: 26px;
}
.admin-card p {
  margin: 0;
  color: #53677e;
  font-size: 14px;
  line-height: 1.8;
}
.admin-card-hero p {
  color: #d3e2f5;
}
.status {
  margin-bottom: 18px;
  font-weight: 600;
}
.status-ok {
  color: #15803d;
}
.status-error {
  color: #b91c1c;
}
.admin-meta {
  display: grid;
  gap: 10px;
  margin: 0;
}
.admin-meta div {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-top: 10px;
  border-top: 1px solid #edf2f8;
}
.admin-meta dt {
  color: #7a91b2;
  font-size: 12px;
}
.admin-meta dd {
  margin: 0;
  overflow-wrap: anywhere;
  color: #1e3450;
  font-size: 13px;
  text-align: right;
}
@media (max-width: 860px) {
  .admin-overview {
    grid-template-columns: 1fr;
  }
}
</style>
