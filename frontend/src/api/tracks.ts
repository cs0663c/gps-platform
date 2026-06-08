import client from './client'
import type { TrackResponse } from '@/types'

export const trackApi = {
  query(params: { device_id: string; start_time: string; end_time: string; limit?: number }) {
    return client.get<TrackResponse>('/tracks', { params })
  },
}
