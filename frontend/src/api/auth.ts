import client from './client'
import type { LoginRequest, TokenResponse, UserInfo, UserCreate, UserUpdate } from '@/types'

export const authApi = {
  login(data: LoginRequest) {
    return client.post<TokenResponse>('/auth/login', data)
  },
  logout() {
    return client.post('/auth/logout')
  },
  getMe() {
    return client.get<UserInfo>('/auth/me')
  },
  updateMe(data: { phone?: string; old_password?: string; new_password?: string }) {
    return client.put<UserInfo>('/auth/me', data)
  },
}

export const adminApi = {
  listUsers() {
    return client.get<UserInfo[]>('/admin/users')
  },
  createUser(data: UserCreate) {
    return client.post<UserInfo>('/admin/users', data)
  },
  updateUser(id: string, data: UserUpdate) {
    return client.put<UserInfo>(`/admin/users/${id}`, data)
  },
  deleteUser(id: string) {
    return client.delete(`/admin/users/${id}`)
  },
}
