// Auth
export interface LoginRequest {
  username: string
  password: string
}

export interface UserInfo {
  id: string
  username: string
  role: 'admin' | 'user'
  phone: string | null
  is_active: boolean
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: UserInfo
}

// Device
export interface Device {
  id: string
  imei: string
  user_id: string
  name: string
  protocol_type: string
  status: 'online' | 'offline' | 'inactive'
  last_seen_at: string | null
  created_at: string
}

export interface DeviceCreate {
  imei: string
  user_id: string
  name: string
  protocol_type: string
}

export interface DeviceUpdate {
  name?: string
  protocol_type?: string
}

export interface DeviceStatus {
  imei: string
  status: string
  last_seen_at: string | null
  latitude: number | null
  longitude: number | null
  speed: number | null
  direction: number | null
  battery_level: number | null
  acc_status: boolean | null
}

// Track
export interface TrackPoint {
  latitude: number
  longitude: number
  speed: number
  direction: number
  altitude: number
  acc_status: boolean
  battery_level: number
  timestamp: string
}

export interface TrackResponse {
  device_id: string
  points: TrackPoint[]
  total_count: number
}

// User management (admin)
export interface UserCreate {
  username: string
  password: string
  role: 'admin' | 'user'
  phone?: string
}

export interface UserUpdate {
  username?: string
  password?: string
  phone?: string | null
  is_active?: boolean
}

// Pagination
export interface Paginated<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

// WebSocket real-time
export interface LocationUpdate {
  imei: string
  lat: number
  lng: number
  speed: number
  direction: number
  altitude: number
  acc: boolean
  battery: number
  signal: number
  mileage: number
  alarm: number
  timestamp: string
}

export interface WSMessage {
  type: 'location_update' | 'device_status' | 'alarm'
  data: LocationUpdate
}
