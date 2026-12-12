export interface UserCreate {
  username: string
  age: number
  email: string
  password: string
}

export interface UserUpdate {
  username?: string
  age?: number
  email?: string
  password?: string
}

export interface UserResponse {
  id: number
  username: string
  age: number
  email: string
}

export interface UserPage {
  total: number
  page: number
  page_size: number
  items: UserResponse[]
}