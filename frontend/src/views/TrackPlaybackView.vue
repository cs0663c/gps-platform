<template>
  <div class="track-container">
    <el-card style="margin-bottom: 12px">
      <div style="display: flex; gap: 12px; align-items: center; flex-wrap: wrap">
        <el-select
          v-model="selectedDeviceId"
          placeholder="选择设备"
          filterable
          style="width: 240px"
          @change="handleDeviceChange"
        >
          <el-option
            v-for="d in deviceStore.devices"
            :key="d.id"
            :label="`${d.name} (${d.imei})`"
            :value="d.id"
          />
        </el-select>
        <el-date-picker
          v-model="timeRange"
          type="datetimerange"
          range-separator="至"
          start-placeholder="开始时间"
          end-placeholder="结束时间"
          style="width: 360px"
        />
        <el-button type="primary" :loading="loading" @click="queryTrack">
          查询轨迹
        </el-button>
        <span v-if="trackData" style="color: #909399">
          共 {{ trackData.total_count }} 个轨迹点
        </span>
      </div>
    </el-card>

    <div class="track-content">
      <div class="track-map-wrapper">
        <div ref="mapContainer" class="track-map"></div>
        <div v-if="trackData && trackData.points.length > 0" class="playback-controls">
          <el-card shadow="always">
            <div style="display: flex; align-items: center; gap: 12px">
              <el-button-group>
                <el-button
                  :icon="isPlaying ? 'VideoPause' : 'VideoPlay'"
                  @click="togglePlay"
                >
                  {{ isPlaying ? '暂停' : '播放' }}
                </el-button>
                <el-button @click="stopPlayback">停止</el-button>
              </el-button-group>

              <el-select v-model="speed" style="width: 80px" @change="handleSpeedChange">
                <el-option label="1x" :value="1" />
                <el-option label="2x" :value="2" />
                <el-option label="4x" :value="4" />
                <el-option label="8x" :value="8" />
              </el-select>

              <el-slider
                v-model="currentIndex"
                :min="0"
                :max="trackData.points.length - 1"
                :step="1"
                style="flex: 1"
                @input="seekTo"
              />

              <span style="font-size: 12px; color: #909399; white-space: nowrap">
                {{ currentPoint?.timestamp ? new Date(currentPoint.timestamp).toLocaleTimeString() : '--:--:--' }}
                /
                {{ trackData.points.length > 0 ? new Date(trackData.points[trackData.points.length - 1].timestamp).toLocaleTimeString() : '--:--:--' }}
              </span>
            </div>
          </el-card>
        </div>
      </div>

      <div class="track-info-panel">
        <el-card v-if="currentPoint">
          <template #header><span>当前信息</span></template>
          <el-descriptions :column="1" size="small" border>
            <el-descriptions-item label="经度">
              {{ currentPoint.longitude.toFixed(6) }}
            </el-descriptions-item>
            <el-descriptions-item label="纬度">
              {{ currentPoint.latitude.toFixed(6) }}
            </el-descriptions-item>
            <el-descriptions-item label="速度">
              {{ currentPoint.speed.toFixed(1) }} km/h
            </el-descriptions-item>
            <el-descriptions-item label="方向">
              {{ currentPoint.direction }}&deg;
            </el-descriptions-item>
            <el-descriptions-item label="高程">
              {{ currentPoint.altitude.toFixed(1) }} m
            </el-descriptions-item>
            <el-descriptions-item label="ACC">
              <el-tag :type="currentPoint.acc_status ? 'success' : 'info'" size="small">
                {{ currentPoint.acc_status ? '开' : '关' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="电量">
              {{ currentPoint.battery_level }}%
            </el-descriptions-item>
            <el-descriptions-item label="时间">
              {{ new Date(currentPoint.timestamp).toLocaleString() }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
        <el-empty v-else description="查询轨迹后可查看详情" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useDeviceStore } from '@/stores/devices'
import { trackApi } from '@/api/tracks'
import { useMap } from '@/composables/useMap'
import { ElMessage } from 'element-plus'
import type { TrackResponse, TrackPoint } from '@/types'

const deviceStore = useDeviceStore()

const mapContainer = ref<HTMLElement | null>(null)
const selectedDeviceId = ref('')
const timeRange = ref<[Date, Date]>()
const trackData = ref<TrackResponse | null>(null)
const loading = ref(false)

const { initMap, drawPolyline, addMarker, setView, fitBounds, destroy } = useMap(mapContainer)

// Playback state
const isPlaying = ref(false)
const speed = ref(1)
const currentIndex = ref(0)
const carMarker = ref<any>(null)
let playTimer: ReturnType<typeof setInterval> | null = null

const currentPoint = computed<TrackPoint | null>(() => {
  if (!trackData.value) return null
  return trackData.value.points[currentIndex.value] || null
})

async function queryTrack() {
  if (!selectedDeviceId.value || !timeRange.value) {
    ElMessage.warning('请选择设备和时间范围')
    return
  }

  loading.value = true
  try {
    const res = await trackApi.query({
      device_id: selectedDeviceId.value,
      start_time: timeRange.value[0].toISOString(),
      end_time: timeRange.value[1].toISOString(),
      limit: 5000,
    })
    trackData.value = res.data
    currentIndex.value = 0

    if (res.data.points.length > 0) {
      drawTrack()
    } else {
      ElMessage.info('该时间段内没有轨迹数据')
    }
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || '查询失败')
  } finally {
    loading.value = false
  }
}

function drawTrack() {
  if (!trackData.value) return

  // Draw polyline
  const points: [number, number][] = trackData.value.points.map((p) => [
    p.latitude,
    p.longitude,
  ])
  drawPolyline(points)

  // Fit bounds
  fitBounds(points)

  // Add start/end markers
  const first = trackData.value.points[0]
  const last = trackData.value.points[trackData.value.points.length - 1]

  addMarker(first.latitude, first.longitude, { popup: '<b>起点</b>' })
  addMarker(last.latitude, last.longitude, { popup: '<b>终点</b>' })

  // Add car marker
  updateCarMarker()
}

function updateCarMarker() {
  if (!currentPoint.value) return

  if (carMarker.value) {
    carMarker.value.remove()
  }

  carMarker.value = addMarker(
    currentPoint.value.latitude,
    currentPoint.value.longitude,
    {
      rotation: currentPoint.value.direction,
      popup: `<b>当前</b><br/>速度: ${currentPoint.value.speed.toFixed(1)} km/h`,
    }
  )
}

function togglePlay() {
  isPlaying.value = !isPlaying.value
  if (isPlaying.value) {
    startPlayback()
  } else {
    stopPlayback()
  }
}

function startPlayback() {
  if (playTimer) clearInterval(playTimer)

  playTimer = setInterval(() => {
    if (!trackData.value) return

    if (currentIndex.value >= trackData.value.points.length - 1) {
      stopPlayback()
      return
    }

    currentIndex.value++
    updateCarMarker()
    setView(
      currentPoint.value!.latitude,
      currentPoint.value!.longitude,
      15
    )
  }, 1000 / speed.value)
}

function stopPlayback() {
  isPlaying.value = false
  if (playTimer) {
    clearInterval(playTimer)
    playTimer = null
  }
}

function seekTo(index: number) {
  currentIndex.value = index
  updateCarMarker()
  if (currentPoint.value) {
    setView(currentPoint.value.latitude, currentPoint.value.longitude, 15)
  }
}

function handleSpeedChange() {
  if (isPlaying.value) {
    stopPlayback()
    startPlayback()
  }
}

function handleDeviceChange() {
  trackData.value = null
  currentIndex.value = 0
  stopPlayback()
}

onMounted(async () => {
  await deviceStore.fetchDevices({ page_size: 100 })
  initMap()
})
</script>

<style scoped>
.track-container {
  height: calc(100vh - 120px);
  display: flex;
  flex-direction: column;
}

.track-content {
  flex: 1;
  display: flex;
  gap: 12px;
}

.track-map-wrapper {
  flex: 1;
  position: relative;
}

.track-map {
  width: 100%;
  height: 100%;
  border-radius: 4px;
}

.playback-controls {
  position: absolute;
  bottom: 16px;
  left: 16px;
  right: 16px;
  z-index: 1000;
}

.track-info-panel {
  width: 300px;
  flex-shrink: 0;
}
</style>
