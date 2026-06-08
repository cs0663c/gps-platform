<template>
  <el-container style="height: 100vh">
    <el-aside width="220px" style="background: #304156">
      <Sidebar />
    </el-aside>
    <el-container>
      <el-header style="height: 50px; background: #fff; border-bottom: 1px solid #e6e6e6; display: flex; align-items: center; justify-content: space-between; padding: 0 20px">
        <span style="font-weight: 600; color: #303133">GPS 定位追踪平台</span>
        <div style="display: flex; align-items: center; gap: 12px">
          <el-tag v-if="auth.isAdmin" type="danger" size="small">管理员</el-tag>
          <el-dropdown>
            <span style="cursor: pointer; display: flex; align-items: center; gap: 6px">
              <el-avatar :size="28" icon="UserFilled" />
              {{ auth.user?.username }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="router.push('/')">首页</el-dropdown-item>
                <el-dropdown-item @click="auth.logout()">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main style="background: #f0f2f5; padding: 16px">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { useAuthStore } from '@/stores/auth'
import { useRouter } from 'vue-router'
import Sidebar from './Sidebar.vue'

const auth = useAuthStore()
const router = useRouter()
</script>
