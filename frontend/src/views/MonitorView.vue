<template>
  <div class="monitor-container">
    <div class="monitor-sidebar">
      <el-card>
        <template #header>
          <div style="display: flex; justify-content: space-between; align-items: center">
            <span>设备列表</span>
            <el-button size="small" @click="deviceStore.fetchDevices({ page_size: 100 })">
              刷新
            </el-button>
          </div>
        </template>
        <el-table
          :data="deviceStore.devices"
          height="calc(100vh - 200px)"
          highlight-current-row
          @row-click="handleRowClick"
        >
          <el-table-column prop="name" label="名称" />
          <el-table-column prop="imei" label="IMEI" width="120" />
          <el-table-column prop="status" label="状态" width="70">
            <template #default="{ row }">
              <el-tag :type="row.status === 'online' ? 'success' : 'info'" size="small">
                {{ row.status === 'online' ? '在线' : '离线' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <div class="monitor-map">
      <div style="position: absolute; top: 10px; right: 10px; z-index: 1000; display: flex; gap: 8px">
        <el-radio-group v-model="mapProvider" size="small" @change="handleProviderChange">
          <el-radio-button label="amap">高德地图</el-radio-button>
          <el-radio-button label="osm">OpenStreetMap</el-radio-button>
        </el-radio-group>
        <el-tag :type="wsConnected ? 'success' : 'danger'" size="small">
          {{ wsConnected ? '已连接' : '未连接' }}
        </el-tag>
      </div>
      <div ref="mapContainer" class="map-container"></div>

      <!-- Device Info Popup -->
      <div v-if="selectedDevice" class="device-info-card">
        <el-card shadow="always">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span>{{ selectedDevice.name || selectedDevice.imei }}</span>
              <el-button size="small" type="danger" circle @click="selectedDevice = null">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </template>
          <el-descriptions :column="1" size="small" border>
            <el-descriptions-item label="IMEI">{{ selectedDevice.imei }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="selectedDevice.status === 'online' ? 'success' : 'info'" size="small">
                {{ selectedDevice.status === 'online' ? '在线' : '离线' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="速度">
              {{ deviceLocation?.speed?.toFixed(1) || '-' }} km/h
            </el-descriptions-item>
            <el-descriptions-item label="方向">
              {{ deviceLocation?.direction || '-' }}&deg;
            </el-descriptions-item>
            <el-descriptions-item label="电量">
              {{ deviceLocation?.battery ? deviceLocation.battery + '%' : '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="ACC">
              <el-tag :type="deviceLocation?.acc ? 'success' : 'info'" size="small">
                {{ deviceLocation?.acc ? '开' : '关' }}
              </el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useDeviceStore } from '@/stores/devices'
import { useRealtimeStore } from '@/stores/realtime'
import { useWebSocket } from '@/composables/useWebSocket'
import { useMap } from '@/composables/useMap'
import type { Device, LocationUpdate } from '@/types'

const deviceStore = useDeviceStore()
const realtime = useRealtimeStore()
const { connected: wsConnected } = useWebSocket()

const mapContainer = ref<HTMLElement | null>(null)
const selectedDevice = ref<Device | null>(null)
const mapProvider = ref<'amap' | 'osm'>('amap')

const { initMap, switchProvider, addMarker, setView, fitBounds, mapInstance, destroy } =
  useMap(mapContainer)

const deviceLocation = computed<LocationUpdate | null>(() => {
  if (!selectedDevice.value) return null
  return realtime.getLocation(selectedDevice.value.imei) || null
})

// Store markers for cleanup
const markers = new Map<string, any>()

function handleRowClick(device: Device) {
  selectedDevice.value = device
  const loc = realtime.getLocation(device.imei)
  if (loc) {
    setView(loc.lat, loc.lng, 15)
  }
}

function handleProviderChange() {
  switchProvider(mapProvider.value)
}

function updateMarkers() {
  // Clear removed devices
  for (const [imei] of markers) {
    if (!deviceStore.devices.find((d) => d.imei === imei)) {
      const marker = markers.get(imei)
      marker?.remove()
      markers.delete(imei)
    }
  }

  // Add/update markers
  for (const device of deviceStore.devices) {
    const loc = realtime.getLocation(device.imei)
    let marker = markers.get(device.imei)

    if (loc) {
      if (marker) {
        marker.setLatLng([loc.lat, loc.lng])
      } else {
        marker = addMarker(loc.lat, loc.lng, {
          id: device.imei,
          popup: `<b>${device.name || device.imei}</b><br/>速度: ${loc.speed.toFixed(1)} km/h`,
          rotation: loc.direction,
        })
        marker.on('click', () => {
          selectedDevice.value = device
        })
        markers.set(device.imei, marker)
      }
    }
  }

  // Auto-fit if no device selected
  if (!selectedDevice.value && markers.size > 0) {
    const allPoints: [number, number][] = []
    markers.forEach((m) => {
      const ll = m.getLatLng()
      allPoints.push([ll.lat, ll.lng])
    })
    if (allPoints.length > 0) {
      fitBounds(allPoints)
    }
  }
}

// Watch for location updates
watch(
  () => realtime.latestLocations,
  () => {
    updateMarkers()
  },
  { deep: true }
)

// Watch for device list changes
watch(
  () => deviceStore.devices,
  () => {
    updateMarkers()
  },
  { deep: true }
)

onMounted(async () => {
  await deviceStore.fetchDevices({ page_size: 100 })
  await nextTick()
  initMap()
})

onUnmounted(() => {
  destroy()
  markers.clear()
})
</script>

<style scoped>
.monitor-container {
  display: flex;
  gap: 12px;
  height: calc(100vh - 120px);
}

.monitor-sidebar {
  width: 320px;
  flex-shrink: 0;
}

.monitor-map {
  flex: 1;
  position: relative;
}

.map-container {
  width: 100%;
  height: 100%;
  border-radius: 4px;
}

.device-info-card {
  position: absolute;
  bottom: 16px;
  right: 16px;
  width: 320px;
  z-index: 1000;
}
</style>
