<template>
  <el-card>
    <template #header><span>系统配置</span></template>

    <el-form label-width="140px" style="max-width: 600px">
      <el-divider content-position="left">地图配置</el-divider>
      <el-form-item label="地图类型">
        <el-radio-group v-model="config.mapType">
          <el-radio label="amap">高德地图</el-radio>
          <el-radio label="osm">OpenStreetMap</el-radio>
        </el-radio-group>
      </el-form-item>
      <el-form-item v-if="config.mapType === 'amap'" label="高德 JS API Key">
        <el-input v-model="config.amapKey" placeholder="请输入高德地图 Key" />
      </el-form-item>
      <el-form-item v-if="config.mapType === 'amap'" label="高德 Web服务 Key">
        <el-input v-model="config.amapWebKey" placeholder="用于地址逆解析" />
      </el-form-item>

      <el-divider content-position="left">通信配置</el-divider>
      <el-form-item label="TCP 端口">
        <el-input-number v-model="config.tcpPort" :min="1" :max="65535" />
      </el-form-item>
      <el-form-item label="MQTT Broker Host">
        <el-input v-model="config.mqttHost" placeholder="MQTT服务器地址" />
      </el-form-item>
      <el-form-item label="MQTT Broker Port">
        <el-input-number v-model="config.mqttPort" :min="1" :max="65535" />
      </el-form-item>

      <el-divider content-position="left">报警配置 (预留)</el-divider>
      <el-form-item label="超速阈值 (km/h)">
        <el-input-number v-model="config.speedLimit" :min="0" :max="300" />
      </el-form-item>
      <el-form-item label="静止报警 (分钟)">
        <el-input-number v-model="config.idleMinutes" :min="0" :max="1440" />
      </el-form-item>

      <el-form-item>
        <el-button type="primary" :loading="saving" @click="handleSave">
          保存配置
        </el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'

const saving = ref(false)

const config = reactive({
  mapType: localStorage.getItem('mapType') || 'amap',
  amapKey: localStorage.getItem('amapKey') || '',
  amapWebKey: localStorage.getItem('amapWebKey') || '',
  tcpPort: 8800,
  mqttHost: 'localhost',
  mqttPort: 1883,
  speedLimit: 120,
  idleMinutes: 30,
})

function handleSave() {
  saving.value = true
  try {
    localStorage.setItem('mapType', config.mapType)
    localStorage.setItem('amapKey', config.amapKey)
    localStorage.setItem('amapWebKey', config.amapWebKey)
    ElMessage.success('配置已保存')
  } finally {
    saving.value = false
  }
}
</script>
