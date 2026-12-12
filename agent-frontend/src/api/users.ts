import { request } from './http'
import type { UserCreate, UserPage, UserResponse, UserUpdate } from '@/types/user'

export function listUsers(page = 1, pageSize = 10): Promise<UserPage> {
  return request<UserPage>(`/users?page=${page}&page_size=${pageSize}`)
}

export function createUser(payload: UserCreate): Promise<UserResponse> {
  return request<UserResponse>('/users', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updateUser(userId: number, payload: UserUpdate): Promise<UserResponse> {
  return request<UserResponse>(`/users/${userId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
}

export function deleteUser(userId: number): Promise<void> {
  return request<void>(`/users/${userId}`, {
    method: 'DELETE',
  })
}