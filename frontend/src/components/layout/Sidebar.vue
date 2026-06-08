<template>
  <el-menu
    :default-active="route.path"
    background-color="#304156"
    text-color="#bfcbd9"
    active-text-color="#409EFF"
    router
    style="border-right: none"
  >
    <el-menu-item index="/">
      <el-icon><HomeFilled /></el-icon>
      <span>控制台</span>
    </el-menu-item>

    <el-menu-item index="/monitor">
      <el-icon><Location /></el-icon>
      <span>实时监控</span>
    </el-menu-item>

    <el-menu-item index="/tracks">
      <el-icon><Timer /></el-icon>
      <span>历史轨迹</span>
    </el-menu-item>

    <el-menu-item index="/devices">
      <el-icon><Monitor /></el-icon>
      <span>设备管理</span>
    </el-menu-item>

    <template v-if="auth.isAdmin">
      <el-sub-menu index="admin">
        <template #title>
          <el-icon><Setting /></el-icon>
          <span>系统管理</span>
        </template>
        <el-menu-item index="/admin/users">用户管理</el-menu-item>
        <el-menu-item index="/admin/config">系统配置</el-menu-item>
      </el-sub-menu>
    </template>
  </el-menu>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const auth = useAuthStore()
</script>
