import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Device } from '@/types'
import { deviceApi } from '@/api/devices'

export const useDeviceStore = defineStore('devices', () => {
  const devices = ref<Device[]>([])
  const total = ref(0)
  const loading = ref(false)

  async function fetchDevices(params: {
    page?: number
    page_size?: number
    search?: string
    status?: string
  } = {}) {
    loading.value = true
    try {
      const res = await deviceApi.list(params)
      devices.value = res.data.items
      total.value = res.data.total
    } finally {
      loading.value = false
    }
  }

  return { devices, total, loading, fetchDevices }
})
