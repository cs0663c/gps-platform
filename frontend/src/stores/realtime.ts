import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { LocationUpdate } from '@/types'

export const useRealtimeStore = defineStore('realtime', () => {
  const latestLocations = ref<Map<string, LocationUpdate>>(new Map())

  function updateLocation(data: LocationUpdate) {
    latestLocations.value.set(data.imei, data)
    // Trigger reactivity by replacing the map
    latestLocations.value = new Map(latestLocations.value)
  }

  function getLocation(imei: string): LocationUpdate | undefined {
    return latestLocations.value.get(imei)
  }

  return { latestLocations, updateLocation, getLocation }
})
