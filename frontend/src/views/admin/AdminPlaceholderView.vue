<template>
  <EmptyState
    :title="route.meta.title"
    :text="route.meta.description || '这个管理模块还没有接入。'"
  >
    <RouterLink class="btn btn-secondary" :to="{ name: 'admin-overview' }">回到概览</RouterLink>
  </EmptyState>
</template>

<script setup>
import { useRoute } from 'vue-router'
import EmptyState from '../../components/ui/EmptyState.vue'

const route = useRoute()
</script>
