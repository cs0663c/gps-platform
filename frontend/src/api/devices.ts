import client from './client'
import type { Device, DeviceCreate, DeviceUpdate, DeviceStatus, Paginated } from '@/types'

export const deviceApi = {
  list(params: { page?: number; page_size?: number; search?: string; status?: string }) {
    return client.get<Paginated<Device>>('/devices', { params })
  },
  create(data: DeviceCreate) {
    return client.post<Device>('/devices', data)
  },
  update(id: string, data: DeviceUpdate) {
    return client.put<Device>(`/devices/${id}`, data)
  },
  delete(id: string) {
    return client.delete(`/devices/${id}`)
  },
  getStatus(imei: string) {
    return client.get<DeviceStatus>(`/devices/${imei}/status`)
  },
}
