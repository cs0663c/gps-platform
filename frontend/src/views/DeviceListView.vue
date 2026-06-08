<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center">
          <span>设备管理</span>
          <div style="display: flex; gap: 8px">
            <el-input
              v-model="search"
              placeholder="搜索IMEI或名称"
              clearable
              style="width: 200px"
              @input="handleSearch"
            />
            <el-select v-model="statusFilter" placeholder="状态" clearable style="width: 120px" @change="fetchData">
              <el-option label="在线" value="online" />
              <el-option label="离线" value="offline" />
            </el-select>
            <el-button type="primary" @click="showDialog = true">添加设备</el-button>
          </div>
        </div>
      </template>

      <el-table :data="deviceStore.devices" stripe v-loading="deviceStore.loading">
        <el-table-column prop="name" label="名称" />
        <el-table-column prop="imei" label="IMEI" />
        <el-table-column prop="protocol_type" label="协议" width="100" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'online' ? 'success' : 'info'" size="small">
              {{ row.status === 'online' ? '在线' : '离线' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_seen_at" label="最后上报" width="180">
          <template #default="{ row }">
            {{ row.last_seen_at ? new Date(row.last_seen_at).toLocaleString() : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="editDevice(row)">编辑</el-button>
            <el-popconfirm title="确定删除此设备?" @confirm="handleDelete(row.id)">
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="deviceStore.total"
        layout="total, prev, pager, next"
        style="margin-top: 16px; justify-content: flex-end"
        @change="fetchData"
      />
    </el-card>

    <!-- Add/Edit Dialog -->
    <el-dialog v-model="showDialog" :title="editing ? '编辑设备' : '添加设备'" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="IMEI/SN号" required>
          <el-input v-model="form.imei" placeholder="请输入设备IMEI号" :disabled="!!editing" />
        </el-form-item>
        <el-form-item label="设备名称">
          <el-input v-model="form.name" placeholder="可选，默认使用IMEI" />
        </el-form-item>
        <el-form-item label="协议类型" required>
          <el-select v-model="form.protocol_type" style="width: 100%">
            <el-option label="JT/T 808" value="JT808" />
            <el-option label="MQTT" value="MQTT" />
            <el-option label="TCP Custom" value="TCP" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="auth.isAdmin" label="所属用户" required>
          <el-select v-model="form.user_id" style="width: 100%" placeholder="请选择用户" filterable>
            <el-option
              v-for="user in users"
              :key="user.id"
              :label="user.username"
              :value="user.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">
          {{ editing ? '保存' : '添加' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useDeviceStore } from '@/stores/devices'
import { useAuthStore } from '@/stores/auth'
import { deviceApi } from '@/api/devices'
import { adminApi } from '@/api/auth'
import type { Device, UserInfo } from '@/types'

const deviceStore = useDeviceStore()
const auth = useAuthStore()

const search = ref('')
const statusFilter = ref('')
const page = ref(1)
const pageSize = ref(20)
const showDialog = ref(false)
const saving = ref(false)
const editing = ref<Device | null>(null)
const users = ref<UserInfo[]>([])

const form = reactive({
  imei: '',
  user_id: '',
  name: '',
  protocol_type: 'JT808',
})

async function fetchData() {
  await deviceStore.fetchDevices({
    page: page.value,
    page_size: pageSize.value,
    search: search.value || undefined,
    status: statusFilter.value || undefined,
  })
}

let searchTimer: ReturnType<typeof setTimeout>
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(fetchData, 300)
}

async function handleSave() {
  saving.value = true
  try {
    if (editing.value) {
      await deviceApi.update(editing.value.id, {
        name: form.name,
        protocol_type: form.protocol_type,
      })
      ElMessage.success('设备已更新')
    } else {
      await deviceApi.create({
        imei: form.imei,
        user_id: form.user_id || auth.user!.id,
        name: form.name,
        protocol_type: form.protocol_type,
      })
      ElMessage.success('设备已添加')
    }
    showDialog.value = false
    resetForm()
    await fetchData()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || '操作失败')
  } finally {
    saving.value = false
  }
}

function editDevice(device: Device) {
  editing.value = device
  form.imei = device.imei
  form.name = device.name
  form.protocol_type = device.protocol_type
  form.user_id = device.user_id
  showDialog.value = true
}

async function handleDelete(id: string) {
  try {
    await deviceApi.delete(id)
    ElMessage.success('设备已删除')
    await fetchData()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || '删除失败')
  }
}

function resetForm() {
  editing.value = null
  form.imei = ''
  form.name = ''
  form.protocol_type = 'JT808'
  form.user_id = ''
}

onMounted(async () => {
  await fetchData()
  if (auth.isAdmin) {
    try {
      const res = await adminApi.listUsers()
      users.value = res.data
    } catch {}
  }
})
</script>
