<template>
  <el-card>
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center">
        <span>用户管理</span>
        <el-button type="primary" @click="openCreateDialog">创建用户</el-button>
      </div>
    </template>

    <el-table :data="users" stripe v-loading="loading">
      <el-table-column prop="username" label="用户名" />
      <el-table-column prop="role" label="角色" width="100">
        <template #default="{ row }">
          <el-tag :type="row.role === 'admin' ? 'danger' : ''" size="small">
            {{ row.role === 'admin' ? '管理员' : '普通用户' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="phone" label="手机号" />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
            {{ row.is_active ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="180">
        <template #default="{ row }">
          {{ new Date(row.created_at).toLocaleString() }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEditDialog(row)">编辑</el-button>
          <el-button size="small" :type="row.is_active ? 'warning' : 'success'" @click="toggleActive(row)">
            {{ row.is_active ? '禁用' : '启用' }}
          </el-button>
          <el-popconfirm title="确定删除此用户?" @confirm="handleDelete(row.id)">
            <template #reference>
              <el-button size="small" type="danger">删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-dialog v-model="showDialog" :title="editing ? '编辑用户' : '创建用户'" width="450px">
    <el-form :model="form" label-width="80px">
      <el-form-item label="用户名" required>
        <el-input v-model="form.username" :disabled="!!editing" />
      </el-form-item>
      <el-form-item label="密码" :required="!editing">
        <el-input v-model="form.password" type="password" placeholder="留空则不修改" />
      </el-form-item>
      <el-form-item label="角色" required>
        <el-select v-model="form.role" style="width: 100%">
          <el-option label="普通用户" value="user" />
          <el-option label="管理员" value="admin" />
        </el-select>
      </el-form-item>
      <el-form-item label="手机号">
        <el-input v-model="form.phone" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="showDialog = false">取消</el-button>
      <el-button type="primary" :loading="saving" @click="handleSave">
        {{ editing ? '保存' : '创建' }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi } from '@/api/auth'
import type { UserInfo } from '@/types'

const users = ref<UserInfo[]>([])
const loading = ref(false)
const showDialog = ref(false)
const saving = ref(false)
const editing = ref<UserInfo | null>(null)

const form = reactive({
  username: '',
  password: '',
  role: 'user' as 'admin' | 'user',
  phone: '',
})

async function fetchUsers() {
  loading.value = true
  try {
    const res = await adminApi.listUsers()
    users.value = res.data
  } finally {
    loading.value = false
  }
}

function openCreateDialog() {
  editing.value = null
  form.username = ''
  form.password = ''
  form.role = 'user'
  form.phone = ''
  showDialog.value = true
}

function openEditDialog(user: UserInfo) {
  editing.value = user
  form.username = user.username
  form.password = ''
  form.role = user.role as 'admin' | 'user'
  form.phone = user.phone || ''
  showDialog.value = true
}

async function handleSave() {
  saving.value = true
  try {
    if (editing.value) {
      const data: any = { role: form.role, phone: form.phone }
      if (form.password) data.password = form.password
      await adminApi.updateUser(editing.value.id, data)
      ElMessage.success('用户已更新')
    } else {
      await adminApi.createUser({
        username: form.username,
        password: form.password,
        role: form.role,
        phone: form.phone || undefined,
      })
      ElMessage.success('用户已创建')
    }
    showDialog.value = false
    await fetchUsers()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || '操作失败')
  } finally {
    saving.value = false
  }
}

async function toggleActive(user: UserInfo) {
  try {
    await adminApi.updateUser(user.id, { is_active: !user.is_active })
    ElMessage.success(user.is_active ? '用户已禁用' : '用户已启用')
    await fetchUsers()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || '操作失败')
  }
}

async function handleDelete(id: string) {
  try {
    await adminApi.deleteUser(id)
    ElMessage.success('用户已删除')
    await fetchUsers()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || '删除失败')
  }
}

onMounted(fetchUsers)
</script>
