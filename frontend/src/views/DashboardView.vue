<template>
  <div>
    <el-row :gutter="16">
      <el-col :span="6">
        <el-card shadow="hover">
          <el-statistic title="设备总数" :value="deviceStore.total" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <el-statistic title="在线设备" :value="onlineCount" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <el-statistic title="离线设备" :value="offlineCount" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <el-statistic title="今日轨迹点" :value="0" />
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top: 16px">
      <template #header>
        <span>设备概览</span>
        <el-button type="primary" size="small" style="float: right" @click="deviceStore.fetchDevices()">
          刷新
        </el-button>
      </template>
      <el-table :data="deviceStore.devices" stripe style="width: 100%">
        <el-table-column prop="name" label="设备名称" />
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
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useDeviceStore } from '@/stores/devices'

const deviceStore = useDeviceStore()

const onlineCount = computed(() =>
  deviceStore.devices.filter((d) => d.status === 'online').length
)
const offlineCount = computed(() =>
  deviceStore.devices.filter((d) => d.status === 'offline').length
)

onMounted(() => {
  deviceStore.fetchDevices({ page_size: 100 })
})
</script>
